"""Condition C: a real person runs the HITL pipeline in the GUI as the stakeholder.

    python -m hitl_eval.human start   --task slugify --participant p1
      -> creates the project in the live workspace (.hitl) with the exact task prompt,
         records the run folder, and shows the sealed intent sheet.
         Then open the GUI (Launch_GUI.bat), switch to live mode, open the project
         and work through the checkpoints until a candidate is merged.

    python -m hitl_eval.human collect --task slugify --run 1
      -> exports the merged source, the audit trail, human decision time,
         token usage, and interventions.csv (every human decision, for coding).

Human time is the sum of checkpoint latencies (gate opened -> decision submitted),
so agent work isn't counted. Time spent away from the screen while a gate is open
IS counted. Ask participants not to take breaks mid-run.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter

from .common import (REPO, audit_usage, load_task, new_run_dir, now_iso, parse_iso, read_json,
                     run_dir, write_json, write_source)
from hitl_se.human_decision_time import calculate
from hitl_se.store import Store

DEV_PHASES = ("req.", "design.", "dev.")


def start(args):
    task = load_task(args.task)
    store = Store(args.workspace)
    folder = new_run_dir(task["id"], "C")
    name = f"eval:{task['id']}:C:{folder.name}" + (f":{args.participant}" if args.participant else "")
    project = store.create(name, task["prompt"], store.keyfile.read_text().strip())
    write_json(folder / "meta.json", {"task": task["id"], "condition": "C", "project": project, "project_name": name,
                                      "workspace": str(store.root), "participant": args.participant,
                                      "prompt": task["prompt"], "created_utc": now_iso()})
    print(f"Created project {name!r} ({project}) in {store.root}")
    print(f"Run folder: {folder}\n")
    print("1. Open the GUI (Launch_GUI.bat), switch to LIVE mode and open the project above.")
    print("2. Act as the stakeholder using ONLY the intent sheet below. Don't paste it in up front:")
    print("   answer questions and correct drafts where they disagree with it.")
    print("3. Stop once a candidate is merged (the first Testing checkpoint appears).")
    print(f"4. Then run:  python -m hitl_eval.human collect --task {task['id']} --run {folder.name.split('-')[1]}\n")
    print("-" * 72)
    print(task["intent"])


def collect(args):
    folder = run_dir(args.task, "C", args.run)
    meta = read_json(folder / "meta.json")
    if (folder / "audit.json").exists() and not args.force:
        raise SystemExit("Already collected; pass --force to collect again.")
    store = Store(meta["workspace"])
    p = store.project(meta["project"])
    audit = {"project": p, "artifacts": [store.artifact(a["id"]) for a in store.artifacts(p["id"])],
             "gates": store.gates(p["id"]), "decisions": store.decisions(p["id"]), "events": store.events(p["id"])}
    write_json(folder / "audit.json", audit)

    merged = "selected_candidate" in p["data"]
    if merged:
        write_source(folder / "source", store.artifact(p["data"]["main"])["payload"]["files"])
    (folder / "source").mkdir(exist_ok=True)

    rows = calculate(audit)
    to_merge = sum(r["latency_seconds"] for r in rows if r["state"].startswith(DEV_PHASES))
    events = audit["events"]
    created = parse_iso(events[0]["created"])
    merge_event = next((e for e in events if e["state"] == "dev.merge" and e["type"] == "step_completed"), None)
    end = parse_iso((merge_event or events[-1])["created"])

    gates = {g["id"]: g for g in audit["gates"]}
    latency = {r["gate_id"]: r["latency_seconds"] for r in rows}
    with (folder / "interventions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["gate_state", "action", "selection", "latency_seconds", "feedback", "category", "caught_intent_ids"])
        for d in sorted(audit["decisions"], key=lambda d: d["created"]):
            gate = gates.get(d["gate_id"], {})
            payload = d.get("payload") or {}
            writer.writerow([gate.get("state", ""), d["action"], payload.get("selection", ""),
                             latency.get(d["gate_id"], "") if d["action"] != "info" else "", d["feedback"], "", ""])

    meta.update(collected_utc=now_iso(), ok=merged, merged=merged, final_state=p["state"],
                selected_candidate=p["data"].get("selected_candidate"), dev_rounds=p["data"].get("dev_round"),
                human_active_seconds=round(to_merge, 1),
                human_active_seconds_total=round(sum(r["latency_seconds"] for r in rows), 1),
                wall_seconds=round((end - created).total_seconds(), 1),
                decisions=dict(Counter(f"{gates.get(d['gate_id'], {}).get('state', '?')}:{d['action']}" for d in audit["decisions"])),
                usage=audit_usage(audit))
    write_json(folder / "meta.json", meta)
    print(f"Collected {folder}: merged={merged}, human time to merge {to_merge/60:.1f} min, "
          f"wall {meta['wall_seconds']/60:.1f} min, {len(audit['decisions'])} decisions.")
    print("Fill in the 'category' and 'caught_intent_ids' columns of interventions.csv (see README).")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start")
    s.add_argument("--task", required=True)
    s.add_argument("--participant", default="")
    s.add_argument("--workspace", default=str(REPO / ".hitl"), help="must be the GUI's live workspace")
    c = sub.add_parser("collect")
    c.add_argument("--task", required=True)
    c.add_argument("--run", type=int, required=True)
    c.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    start(args) if args.command == "start" else collect(args)


if __name__ == "__main__":
    main()
