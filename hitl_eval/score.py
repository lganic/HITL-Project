"""Score every produced implementation against the task's hidden tests, inside the Docker sandbox.

    python -m hitl_eval.score                     # score runs that have no score.json yet
    python -m hitl_eval.score --rescore           # score everything again
    python -m hitl_eval.score --check-references  # sanity-check the task definitions first

Each condition's own tests are discarded; only tasks/<task>/hidden_tests/ count.
Test names carry the intent ID they check (test_I3_ties -> I3), so results are
reported per stakeholder decision as well as per test.

Any folder results/<task>/<condition>/run-<n>/source/ is scored, so you can add
extra conditions by hand (for example code from an interactive chat session).
"""
from __future__ import annotations

import argparse

from .common import (TASKS, all_runs, by_intent, expected_tests, live_config, load_task, make_runner, now_iso, read_source,
                     run_tests_in_sandbox, task_ids, test_files, write_json)


def score_source(runner, files, tests):
    if not any(name.endswith(".py") and not name.startswith("tests/") for name in files):
        by_test = {name: "missing" for name in expected_tests(tests)}
        return {"by_test": by_test, "passed": 0, "total": len(by_test), "raw": {"note": "no source produced"}}
    return run_tests_in_sandbox(runner, files, tests)


def summary(result):
    result["intent"] = by_intent(result["by_test"])
    items = {k: v for k, v in result["intent"].items() if k not in ("I0", "other")}  # I0 = basic interface checks
    met = sum(1 for v in items.values() if v["met"])
    return f"{result['passed']:>2}/{result['total']:<2} tests, {met}/{len(items)} intent items met"


def check_references(runner):
    ok = True
    for task_id in task_ids():
        task = load_task(task_id)
        checks = [("reference", "hidden_tests"), ("reference_change", "change_tests"), ("reference_change", "hidden_tests")]
        for source, tests in checks:
            if not (task["dir"] / source).exists() or not (task["dir"] / tests).exists():
                continue
            result = score_source(runner, read_source(task["dir"] / source), test_files(task["dir"] / tests))
            good = result["passed"] == result["total"] > 0
            ok &= good
            print(f"{task_id:>16}  {source:<17} vs {tests:<13} {summary(result)}  {'OK' if good else 'BROKEN'}")
            if not good:
                print({k: v for k, v in result["by_test"].items() if v != "pass"})
                print(result["raw"].get("stderr", "")[-2000:])
    print("All task definitions are consistent." if ok else "Fix the tasks marked BROKEN before running the study.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rescore", action="store_true")
    parser.add_argument("--task", help="only this task")
    parser.add_argument("--check-references", action="store_true")
    parser.add_argument("--config", help="config.json with the Docker runner (default: .hitl/config.json)")
    args = parser.parse_args(argv)
    runner = make_runner(live_config(args.config))
    if args.check_references:
        return check_references(runner)
    for task_id, condition, folder in all_runs():
        if (args.task and task_id != args.task) or not (TASKS / task_id).exists():
            continue
        if not (folder / "source").exists() or ((folder / "score.json").exists() and not args.rescore):
            continue
        tests = test_files(TASKS / task_id / "hidden_tests")
        result = score_source(runner, read_source(folder / "source"), tests)
        line = summary(result)
        write_json(folder / "score.json", {"scored_utc": now_iso(), **result})
        print(f"{task_id:>16} {condition:<7} {folder.name:<7} {line}")


if __name__ == "__main__":
    main()
