"""Timed manual change: how quickly and correctly can a person extend the produced code?

    python -m hitl_eval.modify start  --task slugify --cond C --run 1 --participant p1
      -> copies source/ to modified/, shows the change request, starts the clock
    (edit the files in modified/ by hand, without AI assistance)
    python -m hitl_eval.modify finish --task slugify --cond C --run 1
      -> stops the clock and scores modified/ in the sandbox against change_tests/,
         plus a regression check: hidden tests that passed before and fail now

Run the quiz BEFORE this step: editing the code reveals the answers.
"""
from __future__ import annotations

import argparse
import shutil
import time

from .common import live_config, load_task, make_runner, now_iso, read_json, read_source, run_dir, test_files, write_json
from .score import score_source


def start(args):
    task = load_task(args.task)
    folder = run_dir(args.task, args.cond, args.run)
    target = folder / "modified"
    if target.exists() and not args.force:
        raise SystemExit(f"{target} already exists; pass --force to start over (it will be replaced).")
    if not read_source(folder / "source"):
        raise SystemExit("This run produced no source to modify.")
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(folder / "source", target)
    write_json(folder / "modify.json", {"participant": args.participant, "started_utc": now_iso(),
                                         "started_epoch": time.time()})
    print((task["dir"] / "change_request.md").read_text(encoding="utf-8"))
    print(f"Edit the code in:\n  {target}\n")
    print("No AI assistance. When done (or giving up), run:")
    print(f"  python -m hitl_eval.modify finish --task {args.task} --cond {args.cond} --run {args.run}")


def finish(args):
    task = load_task(args.task)
    folder = run_dir(args.task, args.cond, args.run)
    record = read_json(folder / "modify.json")
    if not record:
        raise SystemExit("Run `modify start` first.")
    if "finished_utc" in record and not args.force:
        raise SystemExit("Already finished; pass --force to rescore (the original time is kept).")
    if "finished_utc" not in record:
        record.update(finished_utc=now_iso(), seconds=round(time.time() - record["started_epoch"], 1),
                      gave_up=args.gave_up)
    runner = make_runner(live_config(args.config))
    modified = read_source(folder / "modified")
    change = score_source(runner, modified, test_files(task["dir"] / "change_tests"))
    hidden = score_source(runner, modified, test_files(task["dir"] / "hidden_tests"))
    before = (read_json(folder / "score.json") or {}).get("by_test", {})
    regressions = sorted(t for t, s in hidden["by_test"].items() if before.get(t) == "pass" and s != "pass")
    record.update(change={"passed": change["passed"], "total": change["total"], "by_test": change["by_test"]},
                  regressions=regressions, scored_utc=now_iso())
    write_json(folder / "modify.json", record)
    print(f"Change: {change['passed']}/{change['total']} tests in {record['seconds']/60:.1f} min; "
          f"regressions: {', '.join(regressions) or 'none'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "finish"):
        p = sub.add_parser(name)
        p.add_argument("--task", required=True)
        p.add_argument("--cond", required=True)
        p.add_argument("--run", type=int, required=True)
        p.add_argument("--force", action="store_true")
        if name == "start":
            p.add_argument("--participant", default="")
        else:
            p.add_argument("--gave-up", action="store_true", help="the participant stopped without finishing")
            p.add_argument("--config")
    args = parser.parse_args(argv)
    start(args) if args.command == "start" else finish(args)


if __name__ == "__main__":
    main()
