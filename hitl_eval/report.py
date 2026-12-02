"""Aggregate every run into results/summary.csv (one row per run) and results/summary.md.

    python -m hitl_eval.report
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from statistics import mean, stdev

from .common import CONDITIONS, RESULTS, all_runs, by_intent, read_json

COLUMNS = ["task", "condition", "run", "ok", "hidden_passed", "hidden_total", "hidden_rate", "intent_met",
           "intent_total", "intent_rate", "human_min", "wall_min", "total_tokens", "llm_calls",
           "quiz_correct", "quiz_total", "quiz_rate", "structure_rate", "modify_min", "change_passed", "change_total",
           "change_rate", "regressions"]


def ratio(a, b):
    return round(a / b, 4) if b else None


def row_for(task, condition, folder):
    meta = read_json(folder / "meta.json", {})
    score = read_json(folder / "score.json")
    quiz = read_json(folder / "quiz.json")
    modify = read_json(folder / "modify.json")
    row = {"task": task, "condition": condition, "run": folder.name, "ok": meta.get("ok")}
    if score:
        intent = {k: v for k, v in by_intent(score["by_test"]).items() if k not in ("I0", "other")}
        met = sum(v["met"] for v in intent.values())
        row.update(hidden_passed=score["passed"], hidden_total=score["total"], hidden_rate=ratio(score["passed"], score["total"]),
                   intent_met=met, intent_total=len(intent), intent_rate=ratio(met, len(intent)))
    if "human_active_seconds" in meta:
        row["human_min"] = round(meta["human_active_seconds"] / 60, 2)
    if "wall_seconds" in meta:
        row["wall_min"] = round(meta["wall_seconds"] / 60, 2)
    usage = meta.get("usage") or {}
    row.update(total_tokens=usage.get("total_tokens"), llm_calls=usage.get("llm_calls"))
    if quiz and "correct" in quiz:
        row.update(quiz_correct=quiz["correct"], quiz_total=quiz["total"], quiz_rate=ratio(quiz["correct"], quiz["total"]))
    if quiz and quiz.get("structure_total"):
        row["structure_rate"] = ratio(quiz["structure_score"], quiz["structure_total"])
    if modify and "change" in modify:
        row.update(modify_min=round(modify["seconds"] / 60, 2), change_passed=modify["change"]["passed"],
                   change_total=modify["change"]["total"], change_rate=ratio(modify["change"]["passed"], modify["change"]["total"]),
                   regressions=len(modify["regressions"]))
    return row


def fmt(values, pct=False, digits=1):
    values = [v for v in values if v is not None]
    if not values:
        return "—"
    scale, digits = (100, 0) if pct else (1, digits)
    spread = f" ± {stdev(values) * scale:.{digits}f}" if len(values) > 1 else ""
    return f"{mean(values) * scale:.{digits}f}{'%' if pct else ''}{spread}"


def aggregate_table(rows, keys):
    header = keys + ["runs", "hidden tests", "intent items met", "human min", "wall min", "tokens", "quiz (behaviour)", "quiz (structure)", "change min", "change tests", "regressions"]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    for group, members in sorted(groups.items()):
        col = lambda k: [m.get(k) for m in members]  # noqa: E731
        lines.append("| " + " | ".join(list(group) + [
            str(len(members)), fmt(col("hidden_rate"), True), fmt(col("intent_rate"), True), fmt(col("human_min")),
            fmt(col("wall_min")), fmt(col("total_tokens"), digits=0), fmt(col("quiz_rate"), True), fmt(col("structure_rate"), True), fmt(col("modify_min")),
            fmt(col("change_rate"), True), fmt(col("regressions"))]) + " |")
    return "\n".join(lines)


def intent_matrix(runs):
    """For each task: which intent items each condition got right, as met/runs."""
    out = []
    by_task = defaultdict(lambda: defaultdict(list))
    for task, condition, folder in runs:
        score = read_json(folder / "score.json")
        if score:
            by_task[task][condition].append(by_intent(score["by_test"]))
    for task, conds in sorted(by_task.items()):
        names = sorted(conds)
        items = sorted({k for runs_ in conds.values() for r in runs_ for k in r if k != "other"},
                       key=lambda k: (k[0], int(k[1:])))
        out.append(f"\n**{task}**\n\n| intent | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
        for item in items:
            cells = [f"{sum(r.get(item, {}).get('met', False) for r in conds[c])}/{len(conds[c])}" for c in names]
            out.append(f"| {item}{' (basic)' if item == 'I0' else ''} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def interventions(runs):
    actions, categories, n = Counter(), Counter(), 0
    for task, condition, folder in runs:
        path = folder / "interventions.csv"
        if condition != "C" or not path.exists():
            continue
        n += 1
        with path.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                actions[f"{row['gate_state']}:{row['action']}"] += 1
                if row.get("category"):
                    categories[row["category"]] += 1
    if not n:
        return "No collected condition-C runs yet."
    text = f"{n} human run(s). Decisions by checkpoint and action:\n\n| checkpoint:action | count |\n|---|---|\n"
    text += "\n".join(f"| {k} | {v} |" for k, v in sorted(actions.items()))
    if categories:
        text += "\n\nCoded intervention categories:\n\n| category | count |\n|---|---|\n"
        text += "\n".join(f"| {k} | {v} |" for k, v in categories.most_common())
    return text


def main():
    runs = list(all_runs())
    rows = [row_for(*r) for r in runs]
    RESULTS.mkdir(parents=True, exist_ok=True)
    with (RESULTS / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    legend = "\n".join(f"- **{k}**: {v}" for k, v in CONDITIONS.items())
    md = f"""# HITL evaluation summary

Conditions:
{legend}

Values are mean ± standard deviation across runs. "Hidden tests" and "intent items
met" come from tests the conditions never saw. An intent item counts as met only if
all of its tests pass (basic interface checks, I0, are excluded). "Human min" is
active checkpoint time; it is 0 for A and B.

## By condition (all tasks)

{aggregate_table(rows, ['condition'])}

## By task and condition

{aggregate_table(rows, ['task', 'condition'])}

## Intent items met (runs that met the item / runs)
{intent_matrix(runs)}

## Human interventions (condition C)

{interventions(runs)}
"""
    (RESULTS / "summary.md").write_text(md, encoding="utf-8")
    print(f"Wrote {RESULTS / 'summary.csv'} ({len(rows)} runs) and {RESULTS / 'summary.md'}")


if __name__ == "__main__":
    main()
