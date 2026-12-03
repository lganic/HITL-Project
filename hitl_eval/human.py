"""Condition C: a real person runs the HITL pipeline in the GUI as the stakeholder.

    python -m hitl_eval.human start   --task slugify --participant p1
      -> creates the project in the live workspace (.hitl) with the exact task prompt,
         records the run folder, and shows the sealed intent sheet.
         Then open the GUI (Launch_GUI.bat), switch to live mode, open the project
         and work through the checkpoints until a candidate is merged.

    python -m hitl_eval.human collect --task slugify --run 1
      -> exports the merged source, the audit trail, human decision time,
         token usage, and interventions.csv (every human decision, for coding).

    python -m hitl_eval.human exclude --task parse_duration --run 1 --gate dev.plan_review --reason "break"
      -> takes one checkpoint's wait out of the human and wall time (a break taken
         while the gate was open). The raw times and every exclusion stay in meta.json.

Human time is the sum of checkpoint latencies (gate opened -> decision submitted),
so agent work isn't counted. Time spent away from the screen while a gate is open
IS counted. Ask participants not to take breaks mid-run; if they do, they log it by
moving created_utc in meta.json later by the break's length, and collect subtracts it.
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
    apply_exclusions(meta, audit)
    write_json(folder / "meta.json", meta)
    print(f"Collected {folder}: merged={merged}, human time to merge {to_merge/60:.1f} min, "
          f"wall {meta['wall_seconds']/60:.1f} min, {len(audit['decisions'])} decisions.")
    print("Fill in the 'category' and 'caught_intent_ids' columns of interventions.csv (see README).")


def logged_break_seconds(meta, audit):
    """Breaks the participant logged by moving meta.json's created_utc later by the break's length.

    The engine's first event is the real start, so the gap between it and created_utc is the
    total logged break. It is assumed to have been taken while a checkpoint was open (otherwise
    it would not inflate human time), so it comes off both human and wall time.
    """
    first = parse_iso(audit["events"][0]["created"])
    gap = (parse_iso(meta["created_utc"]) - first).total_seconds()
    return round(gap, 1) if gap >= 60 else 0.0  # under a minute is just start-up delay


def apply_exclusions(meta, audit=None):
    """Recompute human and wall time: raw values minus logged breaks and excluded checkpoint waits."""
    meta.setdefault("human_active_seconds_raw", meta["human_active_seconds"])
    meta.setdefault("wall_seconds_raw", meta["wall_seconds"])
    if audit is not None:
        meta["logged_break_seconds"] = logged_break_seconds(meta, audit)
    gone = meta.get("idle_exclusions", [])
    removed = meta.get("logged_break_seconds", 0.0) + sum(x["seconds"] for x in gone if x["gate_state"].startswith(DEV_PHASES))
    meta["human_active_seconds"] = round(meta["human_active_seconds_raw"] - removed, 1)
    meta["wall_seconds"] = round(meta["wall_seconds_raw"] - removed, 1)


def exclude(args):
    folder = run_dir(args.task, "C", args.run)
    meta = read_json(folder / "meta.json")
    audit = read_json(folder / "audit.json")
    if not audit:
        raise SystemExit("Collect the run first.")
    rows = [r for r in sorted(calculate(audit), key=lambda r: r["gate_opened_utc"]) if r["state"] == args.gate]
    if not rows:
        raise SystemExit(f"No checkpoint {args.gate!r} in this run.")
    if not 1 <= args.nth <= len(rows):
        raise SystemExit(f"{args.gate} occurs {len(rows)} time(s); pick --nth 1..{len(rows)}.")
    row = rows[args.nth - 1]
    excluded = meta.setdefault("idle_exclusions", [])
    if any(x["gate_id"] == row["gate_id"] for x in excluded):
        raise SystemExit("That checkpoint is already excluded.")
    excluded.append({"gate_state": args.gate, "gate_id": row["gate_id"], "seconds": round(row["latency_seconds"], 1),
                     "reason": args.reason, "excluded_utc": now_iso()})
    apply_exclusions(meta, audit)
    write_json(folder / "meta.json", meta)
    print(f"Excluded {row['latency_seconds']/60:.1f} min at {args.gate} (#{args.nth}). Human time to merge is now "
          f"{meta['human_active_seconds']/60:.1f} min (raw {meta['human_active_seconds_raw']/60:.1f}).")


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
    x = sub.add_parser("exclude", help="take one checkpoint's wait (a break) out of the human time")
    x.add_argument("--task", required=True)
    x.add_argument("--run", type=int, required=True)
    x.add_argument("--gate", required=True, help="checkpoint state, e.g. dev.plan_review")
    x.add_argument("--nth", type=int, default=1, help="which occurrence of that checkpoint, in order (default 1)")
    x.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    {"start": start, "collect": collect, "exclude": exclude}[args.command](args)


if __name__ == "__main__":
    main()
