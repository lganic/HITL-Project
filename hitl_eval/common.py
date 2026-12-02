"""Shared helpers for the HITL evaluation harness.

Layout on disk:
    hitl_eval/tasks/<task>/            task definition (see README.md)
    hitl_eval/results/<task>/<condition>/run-<n>/
        source/        the code a condition produced (what gets scored)
        meta.json      timings, tokens, model, project id, ...
        score.json     hidden-test results (written by score.py)
        quiz.json      comprehension-probe answers and grade (quiz.py)
        modified/      participant's manual change (modify.py)
        modify.json    change-request timing and score (modify.py)
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
TASKS = ROOT / "tasks"
RESULTS = ROOT / "results"

# Keep engine step timings for experiment runs out of the repository's own CSV.
os.environ.setdefault("HITL_TIMING_CSV", str(RESULTS / "engine_step_timings.csv"))

from hitl_se.config import load_config  # noqa: E402  (env var must be set first)
from hitl_se.providers import HTTPProvider  # noqa: E402
from hitl_se.runner import DockerRunner  # noqa: E402
from hitl_se.util import uid, validate_files  # noqa: E402

CONDITIONS = {
    "A": "one-shot LLM, short prompt only",
    "A_spec": "one-shot LLM, short prompt + full intent sheet (ceiling for spec-writing)",
    "B": "HITL pipeline, every gate auto-approved (no human)",
    "C": "HITL pipeline, real human acting as stakeholder",
}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_iso(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# ---------------------------------------------------------------- tasks

def task_ids():
    return sorted(p.name for p in TASKS.iterdir() if (p / "task.json").exists())


def load_task(task_id):
    folder = TASKS / task_id
    if not (folder / "task.json").exists():
        raise SystemExit(f"Unknown task {task_id!r}. Known: {', '.join(task_ids())}")
    task = json.loads((folder / "task.json").read_text(encoding="utf-8"))
    task["id"] = task_id
    task["dir"] = folder
    intent = folder / "intent.md"
    task["intent"] = intent.read_text(encoding="utf-8") if intent.exists() else ""
    return task


def test_files(folder):
    """Map tests/<name>.py -> content for every test_*.py in a task test folder."""
    folder = Path(folder)
    if not folder.exists():
        return {}
    return {f"tests/{p.name}": p.read_text(encoding="utf-8") for p in sorted(folder.glob("test_*.py"))}


def expected_tests(files):
    """Every test method name defined in the given test files (to detect tests that never ran)."""
    names = []
    for content in files.values():
        for node in ast.walk(ast.parse(content)):
            if isinstance(node, ast.ClassDef):
                names += [n.name for n in node.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")]
    return names


# ---------------------------------------------------------------- run folders

def condition_dir(task_id, condition):
    return RESULTS / task_id / condition


def new_run_dir(task_id, condition):
    base = condition_dir(task_id, condition)
    base.mkdir(parents=True, exist_ok=True)
    taken = [int(m.group(1)) for p in base.iterdir() if (m := re.fullmatch(r"run-(\d+)", p.name))]
    run = base / f"run-{max(taken, default=0) + 1}"
    run.mkdir()
    return run


def run_dir(task_id, condition, run):
    path = condition_dir(task_id, condition) / f"run-{run}"
    if not path.exists():
        raise SystemExit(f"No such run folder: {path}")
    return path


def all_runs():
    """Yield (task, condition, run_dir) for every run that has a source/ folder."""
    if not RESULTS.exists():
        return
    for task in sorted(p for p in RESULTS.iterdir() if p.is_dir()):
        for cond in sorted(p for p in task.iterdir() if p.is_dir()):
            for run in sorted((p for p in cond.iterdir() if p.is_dir() and p.name.startswith("run-")),
                              key=lambda p: int(p.name.split("-")[1])):
                yield task.name, cond.name, run


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_source(folder, files):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def read_source(folder, include_tests=True):
    folder = Path(folder)
    files = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        name = path.relative_to(folder).as_posix()
        if not include_tests and name.startswith("tests/"):
            continue
        try:
            files[name] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    return files


# ---------------------------------------------------------------- model + sandbox

def live_config(path=None):
    """The same provider/model/sandbox config the GUI's live mode uses."""
    path = Path(path) if path else REPO / ".hitl" / "config.json"
    if not path.exists():
        raise SystemExit(f"No config at {path}. Configure live mode in the GUI first, or pass --config.")
    return load_config(path)


INFRASTRUCTURE_ERRORS = ("Provider HTTP 401", "Provider HTTP 403", "Provider HTTP 404", "Provider HTTP 429",
                         "Provider HTTP 5", "Provider connection failed", "Set the configured API key",
                         "Configure a model", "Remote providers require HTTPS")


def is_infrastructure_error(message):
    """Failures of our setup (key, quota, network), not of the model's work: never record these as data."""
    return any(marker in (message or "") for marker in INFRASTRUCTURE_ERRORS)


class InfrastructureFailure(SystemExit):
    pass


def make_provider(config):
    key_env = config["provider"].get("api_key_env", "")
    if key_env and not os.environ.get(key_env):
        raise SystemExit(f"Set the {key_env} environment variable to your API key before running this.")
    return HTTPProvider(config)


class SandboxUnavailable(SystemExit):
    pass


def make_runner(config):
    """The Docker sandbox, after checking that the daemon answers.

    Without this check a stopped Docker Desktop looks like failing code: scores
    drop to 0 and autopilot runs burn their retry rounds on 'failed' evidence.
    """
    try:
        probe = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"],
                               capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        probe = None
    # `docker info --format` can exit 0 with an empty version when the daemon is down.
    if probe is None or probe.returncode != 0 or not probe.stdout.strip():
        raise SandboxUnavailable("Docker is not reachable. Start Docker Desktop and try again "
                                 "(nothing was scored or run).")
    return DockerRunner(config["runner"])


def check_sandbox_ran(raw):
    """Stop if a sandbox run failed because of Docker itself rather than the code under test."""
    stderr = raw.get("stderr") or ""
    if raw.get("exit_code") == 125 or stderr.startswith("docker:") or "error during connect" in stderr:
        raise SandboxUnavailable("Docker failed to start a container:\n" + stderr.strip()[:500]
                                 + "\nNothing further was scored; fix Docker and rerun.")


UNITTEST_LINE = re.compile(r"^(test\w*) \((?:[^)]*)\)(?:\n[^\n]*?)? \.\.\. (ok|FAIL|ERROR|skipped|expected failure|unexpected success)", re.M)


def run_tests_in_sandbox(runner, source_files, tests):
    """Run `tests` (tests/... -> content) against the candidate's non-test source in the Docker sandbox.

    The candidate's own tests are dropped so only the supplied tests are counted.
    Returns {"by_test": {name: status}, "passed": int, "total": int, "raw": {...}}.
    """
    files = {k: v for k, v in source_files.items() if not k.startswith("tests/")}
    files.update(tests)
    validate_files(files)
    started = time.monotonic()
    raw = runner.run(files, "python_tests", uid("exec"))
    check_sandbox_ran(raw)
    outcomes = {name: status for name, status in UNITTEST_LINE.findall(raw.get("stderr", ""))}
    by_test = {}
    for name in expected_tests(tests):
        status = outcomes.get(name, "missing")  # missing = import error, crash, timeout or truncated output
        by_test[name] = "pass" if status in ("ok", "expected failure") else status.lower()
    passed = sum(1 for s in by_test.values() if s == "pass")
    return {"by_test": by_test, "passed": passed, "total": len(by_test),
            "seconds": round(time.monotonic() - started, 2),
            "raw": {k: raw.get(k) for k in ("exit_code", "stopped", "stdout", "stderr")}}


def by_intent(by_test):
    """Group test results by the intent ID in the test name: test_I3_ties -> I3; test_C1_x -> C1."""
    groups = {}
    for name, status in by_test.items():
        m = re.match(r"test_([A-Z]\d+)_", name)
        key = m.group(1) if m else "other"
        groups.setdefault(key, []).append(status == "pass")
    return {k: {"passed": sum(v), "total": len(v), "met": all(v)} for k, v in sorted(groups.items())}


def usage_totals(usages):
    total = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "llm_calls": 0}
    for usage in usages:
        total["llm_calls"] += 1
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            total[key] += int((usage or {}).get(key) or 0)
    return total


def audit_usage(audit):
    """Token usage recorded on every agent artifact in an engine audit export.

    Note: only the final attempt of an agent call records usage, so schema-correction
    retries are slightly under-counted.
    """
    usages = [a["payload"]["_invocation"].get("usage", {}) for a in audit["artifacts"]
              if isinstance(a.get("payload"), dict) and isinstance(a["payload"].get("_invocation"), dict)]
    return usage_totals(usages)
