"""Condition A / A_spec: hand the task prompt to the same model in one shot.

    python -m hitl_eval.run_baseline --task all --runs 3
    python -m hitl_eval.run_baseline --task slugify --with-intent     # condition A_spec

Uses the provider/model from .hitl/config.json so every condition runs on the
same model. Generated code is only written to disk here; it is executed later,
inside the Docker sandbox, by score.py.
"""
from __future__ import annotations

import argparse
import re
import shutil
import time
import traceback

from .common import (InfrastructureFailure, is_infrastructure_error, load_task, live_config, make_provider,
                     new_run_dir, now_iso, task_ids, usage_totals, write_json, write_source)
from hitl_se.util import WorkflowError, validate_files

SYSTEM = (
    "You are an expert Python developer. Implement the user's request completely in a single response. "
    "Use only the Python standard library. You may include unittest tests under tests/. "
    'Return ONLY a JSON object of the form {"files": {"<relative path>": "<full file content>"}, '
    '"notes": "<brief notes on the decisions you made>"}.'
)


def intent_bullets(intent_text):
    """The requirement bullets from intent.md, without the stakeholder instructions."""
    return "\n".join(line for line in intent_text.splitlines() if re.match(r"\s*-\s", line) or line.startswith("  "))


def build_prompt(task, with_intent):
    prompt = task["prompt"]
    if with_intent:
        prompt += "\n\nDetailed requirements:\n" + intent_bullets(task["intent"])
    return prompt


def run_once(task, provider, model, with_intent):
    condition = "A_spec" if with_intent else "A"
    folder = new_run_dir(task["id"], condition)
    prompt = build_prompt(task, with_intent)
    meta = {"task": task["id"], "condition": condition, "model": model, "prompt": prompt,
            "started_utc": now_iso(), "human_active_seconds": 0.0, "ok": False}
    started = time.monotonic()
    usages = []
    try:
        result, metadata = provider.complete("baseline", [{"role": "system", "content": SYSTEM},
                                                          {"role": "user", "content": prompt}], None)
        usages.append(metadata.get("usage", {}))
        write_json(folder / "response.json", result)  # raw model output, for auditing
        files = result.get("files")
        if not isinstance(files, dict):
            files = {}
        # Be as forgiving as the pipeline's schema correction about where things are in the JSON:
        # keep file paths the model put at the top level, and move non-file keys (e.g. "notes") out of files.
        looks_like_file = lambda k: bool(re.search(r"\.\w+$", k))  # noqa: E731
        misplaced = {k: files.pop(k) for k in list(files) if not looks_like_file(k)}
        if misplaced:
            meta["ignored_non_file_keys"] = sorted(misplaced)
            if "notes" in misplaced and isinstance(misplaced["notes"], str) and not result.get("notes"):
                result["notes"] = misplaced["notes"]
        stray = {k: v for k, v in result.items() if k not in ("files", "notes") and looks_like_file(k) and isinstance(v, str)}
        files.update(stray)
        if stray:
            meta["recovered_top_level_files"] = sorted(stray)
        validate_files(files)
        if not files:
            raise WorkflowError("Model returned no files")
        write_source(folder / "source", files)
        meta.update(ok=True, notes=result.get("notes", ""), files=sorted(files))
    except Exception as exc:  # a failure of the model's work is a data point, not a reason to stop
        if isinstance(exc, WorkflowError) and is_infrastructure_error(str(exc)):
            shutil.rmtree(folder)  # our setup failed (key, quota, network): leave no fake data point behind
            raise InfrastructureFailure(f"Stopped: {exc}\nNo run was recorded for {task['id']} {condition}. "
                                        "Fix the API key/provider and rerun.") from None
        (folder / "source").mkdir(exist_ok=True)
        meta["error"] = str(exc) if isinstance(exc, WorkflowError) else traceback.format_exc(limit=3)
    meta.update(finished_utc=now_iso(), wall_seconds=round(time.monotonic() - started, 2),
                usage=usage_totals(usages))
    write_json(folder / "meta.json", meta)
    status = "ok" if meta["ok"] else "FAILED: " + meta["error"].splitlines()[-1]
    print(f"{task['id']:>16} {condition:<7} {folder.name:<7} {meta['wall_seconds']:>7.1f}s  {status}")
    return folder


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--task", default="all", help="task id, or 'all'")
    parser.add_argument("--runs", type=int, default=1, help="repetitions per task (LLM output varies; 3+ recommended)")
    parser.add_argument("--with-intent", action="store_true", help="append the intent sheet to the prompt (condition A_spec)")
    parser.add_argument("--config", help="config.json to use (default: .hitl/config.json)")
    args = parser.parse_args(argv)
    config = live_config(args.config)
    provider = make_provider(config)
    tasks = task_ids() if args.task == "all" else [args.task]
    for task_id in tasks:
        task = load_task(task_id)
        for _ in range(args.runs):
            run_once(task, provider, config["provider"]["model"], args.with_intent)


if __name__ == "__main__":
    main()
