"""Comprehension probes: can the participant predict what the produced code actually does?

    python -m hitl_eval.quiz take  --task slugify --cond C --run 1 --participant p1
    python -m hitl_eval.quiz grade                 # grades every taken quiz in the sandbox
    python -m hitl_eval.quiz mark                  # hand-score the open structure questions

Part 1, behaviour probes ("call" entries in quiz.json), is graded automatically.
Part 2, structure questions ("question" entries, such as "which module writes the
file?"), is scored by hand: 0, 0.5 or 1 against the actual code and the rubric.
Ideally someone other than the participant marks them, without knowing the condition.

`take` shows only the task prompt (never the code) and asks, for each probe call in
tasks/<task>/quiz.json, what the implementation returns. Answers are:
    a Python literal        e.g.  [('apple', 2)]   or   'hello-world'   or   5400
    !ExceptionName          the call raises, e.g. !ValueError
    ?                       don't know (scored as wrong)

`grade` runs every probe against that run's source/ in the Docker sandbox and
compares. The answer key is the code's real behaviour, not the intent sheet, so
this measures how well you know what was built, whatever was built.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import textwrap
import time

from .common import (all_runs, check_sandbox_ran, live_config, load_task, make_runner, now_iso, read_json, read_source, run_dir,
                     write_json)
from hitl_se.util import uid, validate_files


def take(args):
    task = load_task(args.task)
    folder = run_dir(args.task, args.cond, args.run)
    out = folder / "quiz.json"
    if out.exists() and not args.force:
        raise SystemExit(f"{out} exists; pass --force to retake.")
    quiz = read_json(task["dir"] / "quiz.json")
    print(f"Task: {task['prompt']}\n")
    print("Part 1: for each call, predict what THIS implementation returns, without looking at the code.")
    print("Answer with a Python literal, !ExceptionName if it raises, or ? if you don't know.\n")
    started = time.monotonic()
    answers = {}
    for probe in call_probes(quiz):
        while True:
            answer = input(f"{probe['id']}: {probe.get('ask', probe['call'])}\n   -> ").strip()
            if answer == "?" or re.fullmatch(r"!\w+", answer):
                break
            try:
                ast.literal_eval(answer)
                break
            except (ValueError, SyntaxError):
                print("   Not a Python literal. Quote strings, e.g. 'abc'. Use !Error or ? otherwise.")
        answers[probe["id"]] = answer
    questions = open_questions(quiz)
    if questions:
        print("\nPart 2: answer in a sentence or two, from memory. Type ? if you don't know.\n")
    for question in questions:
        answers[question["id"]] = input(f"{question['id']}: {question['question']}\n   -> ").strip() or "?"
    write_json(out, {"task": task["id"], "condition": args.cond, "participant": args.participant,
                     "taken_utc": now_iso(), "seconds": round(time.monotonic() - started, 1),
                     "answers": answers})
    print(f"\nSaved {out}. Grade later with: python -m hitl_eval.quiz grade")


def call_probes(quiz):
    return [p for p in quiz["probes"] if "call" in p]


def open_questions(quiz):
    return [p for p in quiz["probes"] if "question" in p]


def probe_test(quiz):
    setup = textwrap.indent(quiz.get("setup", ""), "    ")
    lines = ["import json", "import unittest", "", "try:", setup, "    _SETUP_ERROR = None",
             "except BaseException as _exc:", "    _SETUP_ERROR = type(_exc).__name__", "",
             "def _probe(thunk):", "    if _SETUP_ERROR:", "        return {'setup_error': _SETUP_ERROR}",
             "    try:", "        return {'value': repr(thunk())}", "    except BaseException as exc:",
             "        return {'raise': type(exc).__name__}", "", "class Probe(unittest.TestCase):",
             "    def test_probe(self):", "        out = {}"]
    for probe in call_probes(quiz):
        lines.append(f"        out[{probe['id']!r}] = _probe(lambda: ({probe['call']}))")
    lines.append("        print('PROBE_RESULT=' + json.dumps(out), flush=True)")
    return "\n".join(lines) + "\n"


def normalize(value):
    if isinstance(value, (list, tuple)):
        return [normalize(v) for v in value]
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    return value


def correct(answer, actual):
    if "raise" in actual:
        return answer.startswith("!") and answer[1:].lower() == actual["raise"].lower()
    if "value" not in actual or answer == "?" or answer.startswith("!"):
        return False
    try:
        return normalize(ast.literal_eval(answer)) == normalize(ast.literal_eval(actual["value"]))
    except (ValueError, SyntaxError):
        return answer.strip() == actual["value"].strip()


def run_probes(runner, source, quiz):
    files = {k: v for k, v in source.items() if not k.startswith("tests/")}
    files["tests/test_probe.py"] = probe_test(quiz)
    validate_files(files)
    raw = runner.run(files, "python_tests", uid("exec"))
    check_sandbox_ran(raw)
    for line in raw.get("stdout", "").splitlines():
        if line.startswith("PROBE_RESULT="):
            return json.loads(line[len("PROBE_RESULT="):])
    return {p["id"]: {"setup_error": "no probe output (crash or timeout)"} for p in call_probes(quiz)}


def grade(args):
    runner = make_runner(live_config(args.config))
    for task_id, condition, folder in all_runs():
        taken = read_json(folder / "quiz.json")
        if not taken or ("graded_utc" in taken and not args.regrade):
            continue
        quiz = read_json(load_task(task_id)["dir"] / "quiz.json")
        calls = {p["id"] for p in call_probes(quiz)}
        actual = run_probes(runner, read_source(folder / "source"), quiz)
        detail = {pid: {"answer": ans, "actual": actual.get(pid, {}), "correct": correct(ans, actual.get(pid, {}))}
                  for pid, ans in taken["answers"].items() if pid in calls}
        score = sum(d["correct"] for d in detail.values())
        taken.update(graded_utc=now_iso(), detail=detail, correct=score, total=len(detail))
        write_json(folder / "quiz.json", taken)
        pending = sum(1 for q in open_questions(quiz) if q["id"] not in taken.get("marks", {}))
        print(f"{task_id:>16} {condition:<7} {folder.name:<7} quiz {score}/{len(detail)}"
              + (f"  ({pending} open answers to mark)" if pending else ""))


def mark(args):
    """Score open structure answers by hand (0, 0.5 or 1), checking each against the actual code."""
    for task_id, condition, folder in all_runs():
        taken = read_json(folder / "quiz.json")
        if not taken:
            continue
        quiz = read_json(load_task(task_id)["dir"] / "quiz.json")
        marks = taken.setdefault("marks", {})
        todo = [q for q in open_questions(quiz) if args.remark or q["id"] not in marks]
        if not todo:
            continue
        print("=" * 72)
        print(f"{task_id} / {condition} / {folder.name}   code: {folder / 'source'}")
        for question in todo:
            print(f"\n{question['id']}: {question['question']}")
            print(f"Rubric: {question.get('rubric', '1 = correct, 0.5 = partly, 0 = wrong')}")
            print(f"Answer: {taken['answers'].get(question['id'], '?')}")
            while (value := input("Score [0 / 0.5 / 1, s = skip]: ").strip()) not in ("0", "0.5", "1", "s"):
                pass
            if value != "s":
                marks[question["id"]] = float(value)
                write_json(folder / "quiz.json", taken)
        scored = [marks[q["id"]] for q in open_questions(quiz) if q["id"] in marks]
        taken.update(structure_score=sum(scored), structure_total=len(scored))
        write_json(folder / "quiz.json", taken)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("take")
    t.add_argument("--task", required=True)
    t.add_argument("--cond", required=True)
    t.add_argument("--run", type=int, required=True)
    t.add_argument("--participant", default="")
    t.add_argument("--force", action="store_true")
    g = sub.add_parser("grade")
    g.add_argument("--regrade", action="store_true")
    g.add_argument("--config")
    m = sub.add_parser("mark", help="hand-score the open structure answers")
    m.add_argument("--remark", action="store_true")
    args = parser.parse_args(argv)
    {"take": take, "grade": grade, "mark": mark}[args.command](args)


if __name__ == "__main__":
    main()
