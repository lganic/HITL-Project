"""Condition B: the full HITL pipeline with every human gate decided by a fixed policy.

    python -m hitl_eval.run_autopilot --task all --runs 3
    python -m hitl_eval.run_autopilot --task slugify --through full
    python -m hitl_eval.run_autopilot --selftest          # offline check with the scripted demo agents

This is an ablation: same agents, same model, same sandbox, but no human judgement.
Comparing B with C isolates what the human adds; comparing A with B isolates what
the multi-agent scaffolding adds.

Autopilot policy (mechanical, never uses the intent sheet):
  * requirements: answer nothing, accept the model's assumptions
  * design: pick the option the architect recommends (else the first one)
  * dev plan review: pick plan A and authorize the sandbox checks
  * dev final: merge A if it passes, else B; if both fail, ask for fixes
    (or re-plan once when both fail the same tests); give up after --max-rounds
  * testing/deploy/review: approve what the policy allows, defer deployment, close

By default the run stops once a candidate is merged (--through merge), because
the testing phase cannot change production code. Use --through full to run the
whole lifecycle.
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
import time
import traceback
from collections import Counter
from pathlib import Path

from .common import (ROOT, InfrastructureFailure, audit_usage, is_infrastructure_error, live_config, load_task,
                     make_provider, make_runner, new_run_dir, now_iso, task_ids, write_json, write_source)
from hitl_se.agents import Agents
from hitl_se.engine import Engine
from hitl_se.store import Store
from hitl_se.util import WorkflowError

ACTOR = "AUTOPILOT_NO_HUMAN"
WORKSPACE = ROOT / "workspaces" / "autopilot"


def recommended(proposal, kinds):
    """The selection option the agent recommended, falling back to the first option."""
    options = proposal.get("selection_options") or []
    for kind in kinds:
        for ref in reversed(proposal.get("artifacts", [])):
            if ref["kind"] == kind:
                text = str(ref["content"].get("recommendation", ""))
                for option in sorted(options, key=len, reverse=True):
                    if option and option in text:
                        return option
    return options[0] if options else None


class Policy:
    def __init__(self, max_rounds):
        self.max_rounds = max_rounds
        self.dev_modifies = 0
        self.dev_replans = 0
        self.gave_up = None

    def decide(self, gate):
        state, proposal = gate["state"], gate["proposal"]
        if state == "req.clarify":
            return "approve", {}, "AUTOPILOT: no stakeholder answers; proceed with the stated assumptions."
        if state in ("design.direction", "design.decision"):
            choice = recommended(proposal, ["design_refined", "design_options"])
            return "approve", {"selection": choice}, f"AUTOPILOT: selected the recommended option {choice}."
        if state == "dev.plan_review":
            return "approve", {"selection": "A", "allow_evaluation": True}, "AUTOPILOT: plan A; sandbox checks authorized."
        if state == "dev.final":
            evidence = {r["kind"]: r["content"] for r in proposal["artifacts"] if r["kind"] in ("evidence_a", "evidence_b")}
            for side in ("A", "B"):
                if Engine.evidence_passes(evidence.get("evidence_" + side.lower(), {})):
                    return "approve", {"selection": side}, f"AUTOPILOT: merging {side}, the first passing candidate."
            if proposal.get("shared_failures") and self.dev_replans < 1:
                self.dev_replans += 1
                return "reject", {}, ("AUTOPILOT: both candidates fail the same locked tests ("
                                      + ", ".join(proposal["shared_failures"]) + "); the tests are probably wrong. Re-plan.")
            if self.dev_modifies < self.max_rounds:
                self.dev_modifies += 1
                return "modify", {"allow_evaluation": True}, "AUTOPILOT: neither candidate passes; fix the failures in your previous evidence."
            self.gave_up = "no passing candidate after the allowed development rounds"
            return None
        if state == "test.policy":
            if proposal.get("policy", {}).get("allowed"):
                return "approve", {}, "AUTOPILOT: approved the policy-permitted recipe."
            return "reject", {}, "AUTOPILOT: policy denies this action; propose an allowed recipe."
        if state == "test.verify":
            if proposal.get("measured_checks_pass"):
                return "approve", {}, "AUTOPILOT: measured checks pass."
            return "reject", {}, "AUTOPILOT: measured checks do not pass yet."
        if state == "deploy.manual":
            return "approve", {"status": "deferred", "record": "AUTOPILOT evaluation run; nothing deployed."}, "AUTOPILOT: deferred."
        if state == "review.feedback":
            return "approve", {"demo_notes": "AUTOPILOT evaluation run; no stakeholder review.", "close": True}, "AUTOPILOT: closing."
        return "approve", {}, "AUTOPILOT: accepted as proposed."


def merged(p):
    return "selected_candidate" in p["data"] and not p["state"].startswith(("req.", "design.", "dev."))


def drive(engine, project, token, policy, through, max_steps, max_recoveries):
    """Advance the project, auto-deciding gates. Returns (finished, decisions Counter, error)."""
    decisions, recoveries = Counter(), 0
    for _ in range(max_steps):
        p = engine.store.project(project)
        if p["state"] == "review.closed" or (through == "merge" and merged(p)):
            return True, decisions, None
        if p["status"] == "failed":
            if recoveries >= max_recoveries or is_infrastructure_error(p["error"]):
                return False, decisions, p["error"]
            recoveries += 1
            print(f"    recovering from failure at {p['state']}: {p['error']}")
            engine.recover(project, token)
            continue
        try:
            result = engine.step(project)
        except WorkflowError as exc:
            print(f"    step failed: {exc}")
            continue  # the project is now marked failed; the next loop recovers or stops
        if result["status"] == "waiting":
            gate = result["gate"]
            choice = policy.decide(gate)
            if choice is None:
                return False, decisions, policy.gave_up
            action, payload, feedback = choice
            engine.decide(project, gate["id"], gate["digest"], action, feedback, payload, ACTOR, token)
            decisions[f"{gate['state']}:{action}"] += 1
            print(f"    {gate['state']:<18} -> {action} {payload.get('selection', '')}")
    return False, decisions, "step budget exhausted"


def run_once(task, engine, store, model, args):
    folder = new_run_dir(task["id"], "B")
    token = store.keyfile.read_text().strip()
    project = store.create(f"eval:{task['id']}:B:{folder.name}", task["prompt"], token)
    print(f"{task['id']} B {folder.name}  project {project}")
    policy = Policy(args.max_rounds)
    meta = {"task": task["id"], "condition": "B", "model": model, "prompt": task["prompt"], "project": project,
            "workspace": str(store.root), "through": args.through, "started_utc": now_iso(), "human_active_seconds": 0.0}
    started = time.monotonic()
    try:
        finished, decisions, error = drive(engine, project, token, policy, args.through, args.max_steps, args.max_recoveries)
    except Exception:
        finished, decisions, error = False, Counter(), traceback.format_exc(limit=4)
    if is_infrastructure_error(error):
        shutil.rmtree(folder)  # our setup failed (key, quota, network): leave no fake data point behind
        raise InfrastructureFailure(f"Stopped: {error}\nNo run was recorded for {task['id']} B "
                                    f"(engine project {project} is left in the workspace). Fix the API key/provider and rerun.")
    meta["wall_seconds"] = round(time.monotonic() - started, 2)
    audit = engine.export(project)
    write_json(folder / "audit.json", audit)
    p = store.project(project)
    has_merge = "selected_candidate" in p["data"]
    write_source(folder / "source", engine.payload(p, "main")["files"] if has_merge else {})
    (folder / "source").mkdir(exist_ok=True)
    meta.update(finished_utc=now_iso(), ok=finished and has_merge, final_state=p["state"], merged=has_merge,
                selected_candidate=p["data"].get("selected_candidate"), dev_rounds=p["data"].get("dev_round"),
                decisions=dict(decisions), usage=audit_usage(audit))
    if error:
        meta["error"] = error
    write_json(folder / "meta.json", meta)
    print(f"    done in {meta['wall_seconds']:.0f}s, merged={has_merge}, state={p['state']}" + (f", error: {error}" if error else ""))
    return folder


def selftest():
    """Drive the scripted demo agents and fixture runner through the autopilot. No API key or Docker needed."""
    from hitl_se.demo_fixtures import GOAL, FixtureProvider, FixtureRunner
    with tempfile.TemporaryDirectory(prefix="hitl-autopilot-selftest-") as temp:
        store = Store(temp)
        engine = Engine(store, Agents(FixtureProvider()), FixtureRunner())
        token = store.keyfile.read_text().strip()
        for through in ("merge", "full"):
            project = store.create("selftest-" + through, GOAL, token)
            finished, decisions, error = drive(engine, project, token, Policy(2), through, 200, 0)
            p = store.project(project)
            print(f"selftest through={through}: finished={finished} state={p['state']} "
                  f"merged={p['data'].get('selected_candidate')} decisions={sum(decisions.values())} error={error}")
            assert finished and p["data"].get("selected_candidate"), "autopilot self-test failed"
    print("autopilot self-test passed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--task", default="all", help="task id, or 'all'")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--through", choices=["merge", "full"], default="merge")
    parser.add_argument("--max-rounds", type=int, default=2, help="development 'modify' rounds before giving up")
    parser.add_argument("--max-steps", type=int, default=300)
    parser.add_argument("--max-recoveries", type=int, default=2, help="automatic retries after an agent/provider failure")
    parser.add_argument("--config", help="config.json to use (default: .hitl/config.json)")
    parser.add_argument("--workspace", default=str(WORKSPACE), help="engine state for autopilot projects")
    parser.add_argument("--selftest", action="store_true", help="offline check with scripted agents")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    config = live_config(args.config)
    store = Store(args.workspace)
    engine = Engine(store, Agents(make_provider(config)), make_runner(config), config.get("lease_seconds", 600))
    for task_id in (task_ids() if args.task == "all" else [args.task]):
        task = load_task(task_id)
        for _ in range(args.runs):
            run_once(task, engine, store, config["provider"]["model"], args)


if __name__ == "__main__":
    main()
