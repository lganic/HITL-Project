# HITL evaluation harness

These scripts measure what keeping a human in the loop actually buys. Each task
gives every condition the same **deliberately underspecified** prompt. The
stakeholder's real intent sits in a sealed sheet that only the human in condition
C sees. Hidden tests, written before any run, score every condition against that
intent.

| Condition | What runs | Human time |
|---|---|---|
| **A** | one-shot LLM call with the short prompt | 0 |
| **A_spec** | one-shot LLM call with the prompt plus the full intent sheet (the ceiling if you could write a perfect spec up front) | 0, though writing the spec isn't free |
| **B** | the full HITL pipeline, every gate auto-decided by a fixed policy (`run_autopilot.py`) | 0 |
| **C** | the full HITL pipeline, a person playing the stakeholder from the intent sheet | measured |

All conditions use the model in `.hitl/config.json` and score inside the same
Docker sandbox.

What each comparison shows:

- **B vs C**: what the human adds, with the scaffolding held constant. This is the headline.
- **A vs B**: what the multi-agent scaffolding adds by itself.
- **C vs A_spec**: whether interactive elicitation gets close to a perfect up-front spec.
- **Human minutes vs intent items met**: the cost/benefit tradeoff.

You can add any other condition by hand. For example, put code from an ordinary
iterative chat session in `results/<task>/chat/run-1/source/`, and `score.py`
and `report.py` will include it.

## Setup

```powershell
$env:HITL_API_KEY = "<your key>"
python -m hitl_eval.score --check-references   # every task must say OK
python -m hitl_eval.run_autopilot --selftest    # offline check of the autopilot policy
```

## Running the study

```powershell
python -m hitl_eval.run_baseline --task all --runs 3
python -m hitl_eval.run_baseline --task all --runs 3 --with-intent
python -m hitl_eval.run_autopilot --task all --runs 3
python -m hitl_eval.human start --task slugify --participant p1
#   ...p1 works through the GUI (live mode) until a candidate is merged...
python -m hitl_eval.human collect --task slugify --run 1
python -m hitl_eval.score
python -m hitl_eval.report        # -> results/summary.md and results/summary.csv
```

Run the LLM conditions at least 3 times per task, because the output varies
from run to run.

### Optional: comprehension and maintainability (per participant)

Do these **in this order** for a run, without opening the code first:

```powershell
python -m hitl_eval.quiz take --task slugify --cond C --run 1 --participant p1
python -m hitl_eval.modify start --task slugify --cond C --run 1 --participant p1
#   ...edit results/slugify/C/run-1/modified/ by hand, no AI...
python -m hitl_eval.modify finish --task slugify --cond C --run 1
python -m hitl_eval.quiz grade
python -m hitl_eval.quiz mark     # hand-score the open structure answers
```

- **Quiz, part 1 (behaviour)**: predict what specific calls return. The answer
  key is the produced code's real behaviour, executed in the sandbox, so it
  measures whether you know what was built, not whether it's correct.
- **Quiz, part 2 (structure)**: short written answers such as "which module
  writes the file?" or "what would you change to add a filter?". These appear
  only in the larger tasks. `quiz mark` shows each answer with a rubric and the
  path to the code, and the grader scores 0, 0.5 or 1. Ideally someone other
  than the participant marks them, without knowing the condition.
- **Modify**: a timed manual change request, scored by `change_tests/`, plus a
  regression check against the hidden tests that passed before the edit.

For a fair comparison, a participant's A or B run needs the same exposure time
as their C run. Let them read the A/B code for as many minutes as they spent at
C's checkpoints before the quiz. Otherwise the quiz only shows that more time
gives more familiarity.

## Protocol rules that keep the results credible

1. **Freeze tasks before running anything.** Write the prompt, intent sheet,
   hidden tests and quiz first, and run `--check-references`. Never edit a task
   after seeing any condition's output. If a test turns out to be wrong, fix it,
   note the change, and rescore **every** condition.
2. **Use fresh tasks per participant and condition.** Someone who did
   `slugify` in C can't do `slugify` in A. Counterbalance with a Latin square
   across participants, so each person does different tasks in different
   conditions and orders.
3. **Stakeholders answer; they don't dictate.** In C, answer what the pipeline
   asks and correct drafts that contradict the sheet, but don't paste the sheet
   in. Pasting it turns C into A_spec with extra steps.
4. **Have someone else write the tasks** if you can. As the tool's author, your
   intent sheets could unconsciously favour what the pipeline asks about.
5. **Report failures.** Runs that crash or never merge stay in the data with
   0 hidden tests passed. `report.py` includes them automatically.
6. **Code your interventions.** After `human collect`, fill in
   `interventions.csv`: set `category` (for example `requirement correction`,
   `clarification answer`, `design correction`, `bug fix request`,
   `rubber stamp`) and `caught_intent_ids` (for example `I3;I5`). This becomes
   the "what the human actually caught" slide.

## Writing a task

```
tasks/<id>/
  task.json            {"title", "prompt", "entry"}. The prompt fixes the interface (file + signature) and leaves behaviour open.
  intent.md            sealed stakeholder decisions, as bullets "- **I1**: ..."
  hidden_tests/        test_*.py; name each test test_I<k>_... after the intent item it checks (I0 = basic interface)
  reference/           your implementation of the intent (must pass hidden_tests)
  change_request.md    the manual change for modify.py
  change_tests/        test_C<k>_... tests for the change
  reference_change/    reference after the change (must pass change_tests and hidden_tests)
  quiz.json            {"setup": "...", "probes": [
                          {"id": "Q1", "call": "f(...)", "ask": "optional text shown instead of the call"},
                          {"id": "S1", "question": "Which module ...?", "rubric": "1 = ..., 0.5 = ..."}]}
```

Good intent items are decisions a reasonable developer could get either way:
tie-breaking, input validation, edge-case semantics, normalisation rules. They
shouldn't be arbitrary trivia. Aim for 5–8 items per task and 6–10 tasks. Don't
put docstrings on hidden test methods, because they change unittest's output
format.

**Put tests for each module in their own file** (for example
`test_hidden_inventory.py` and `test_hidden_inventory_cli.py`). A test file that
fails to import scores all of its tests as missing, so one absent module would
otherwise wipe out credit for everything else.

### Bundled tasks

| Task | Shape | Intent items | Change request |
|---|---|---|---|
| `word_freq` | one function | 6 | `stopwords` argument |
| `parse_duration` | one function | 7 | weeks unit |
| `slugify` | one function | 7 | `separator` argument |
| `inventory` | class + JSON persistence + CLI | 8 | stock history (forces a storage-format change) |
| `expenses` | CSV loader + aggregation + report CLI | 8 | monthly budgets with a report flag |
| `templating` | lexer + filters + renderer | 8 | `default:"..."` filter with an argument (forces a parser change) |

Use the small tasks for the intent and hidden-test scoring. Use the three larger
ones for that **and** for the comprehension and modification part: their quizzes
have structure questions, and their change requests cut across modules.

In a quick check, one-shot runs (condition A) met 0–2 of 8 intent items on the
larger tasks. They met 2 of 6 on `word_freq`.

## Output layout

```
results/<task>/<condition>/run-<n>/
  source/            code that was scored
  meta.json          model, timings, tokens, decisions, errors
  response.json      raw model output (A, A_spec)
  audit.json         full engine audit (B and C)
  score.json         hidden-test results per test and per intent item
  interventions.csv  every human decision (C)
  quiz.json, modify.json, modified/
results/summary.md, results/summary.csv, results/engine_step_timings.csv
workspaces/autopilot/   engine state for condition B projects
```

## Known limitations

- Every script that runs code checks first that Docker answers, and stops if it
  doesn't, so a stopped Docker Desktop can't be recorded as failing code.
  Start Docker Desktop before a session.
- The one-shot runner keeps source files the model puts at the top level of its
  JSON instead of under `files`, matching the pipeline's schema correction.
  `meta.json` lists them under `recovered_top_level_files`.
- Token counts include only the final attempt of each pipeline agent call, so
  schema-correction retries are slightly under-counted.
- Human time is checkpoint latency, so it includes any break taken while a gate
  is open. To log a break, move `created_utc` in the run's `meta.json` later by
  the break's length; `collect` subtracts the gap between it and the engine's
  first event (`logged_break_seconds`) from human and wall time. Or take one
  checkpoint's whole wait out with
  `python -m hitl_eval.human exclude --task <t> --run <n> --gate <state> --reason "..."`;
  `meta.json` keeps the raw times and lists every exclusion under `idle_exclusions`.
- The B policy always takes plan A and the first passing candidate. Those
  choices are deliberately mechanical.
