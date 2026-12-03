# HITL evaluation summary

Conditions:
- **A**: one-shot LLM, short prompt only
- **A_spec**: one-shot LLM, short prompt + full intent sheet (ceiling for spec-writing)
- **B**: HITL pipeline, every gate auto-approved (no human)
- **C**: HITL pipeline, real human acting as stakeholder

Values are mean ± standard deviation across runs. "Hidden tests" and "intent items
met" come from tests the conditions never saw. An intent item counts as met only if
all of its tests pass (basic interface checks, I0, are excluded). "Human min" is
active checkpoint time; it is 0 for A and B.

## By condition (all tasks)

| condition | runs | hidden tests | intent items met | human min | wall min | tokens | quiz (behaviour) | quiz (structure) | change min | change tests | regressions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 18 | 58% ± 7 | 33% ± 11 | 0.0 ± 0.0 | 0.2 ± 0.1 | 2005 ± 815 | 12% ± 11 | 56% ± 27 | 21.6 ± 0.1 | 8% ± 12 | 0.0 ± 0.0 |
| A_spec | 18 | 98% ± 6 | 99% ± 4 | 0.0 ± 0.0 | 0.3 ± 0.1 | 2809 ± 852 | — | — | — | — | — |
| B | 18 | 56% ± 11 | 29% ± 15 | 0.0 ± 0.0 | 2.9 ± 1.0 | 92348 ± 34774 | — | — | — | — | — |
| C | 3 | 87% ± 12 | 78% ± 20 | 22.8 ± 2.7 | 28.1 ± 5.1 | 179807 ± 142996 | 73% ± 6 | 67% | 13.8 | 75% | 0.0 |

## By task and condition

| task | condition | runs | hidden tests | intent items met | human min | wall min | tokens | quiz (behaviour) | quiz (structure) | change min | change tests | regressions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| expenses | A | 3 | 50% ± 0 | 25% ± 0 | 0.0 ± 0.0 | 0.2 ± 0.1 | 2142 ± 473 | 12% | 38% | 21.6 | 0% | 0.0 |
| expenses | A_spec | 3 | 88% ± 11 | 92% ± 7 | 0.0 ± 0.0 | 0.3 ± 0.0 | 3544 ± 350 | — | — | — | — | — |
| expenses | B | 3 | 48% ± 4 | 25% ± 0 | 0.0 ± 0.0 | 3.2 ± 0.2 | 103230 ± 7553 | — | — | — | — | — |
| inventory | A | 3 | 56% ± 3 | 21% ± 7 | 0.0 ± 0.0 | 0.3 ± 0.0 | 2702 ± 136 | 0% | 75% | 21.7 | 17% | 0.0 |
| inventory | A_spec | 3 | 100% ± 0 | 100% ± 0 | 0.0 ± 0.0 | 0.4 ± 0.0 | 4086 ± 405 | — | — | — | — | — |
| inventory | B | 3 | 54% ± 5 | 17% ± 7 | 0.0 ± 0.0 | 4.4 ± 1.2 | 136320 ± 50090 | — | — | — | — | — |
| parse_duration | A | 3 | 69% ± 4 | 52% ± 8 | 0.0 ± 0.0 | 0.3 ± 0.0 | 2466 ± 323 | — | — | — | — | — |
| parse_duration | A_spec | 3 | 100% ± 0 | 100% ± 0 | 0.0 ± 0.0 | 0.2 ± 0.0 | 2403 ± 147 | — | — | — | — | — |
| parse_duration | B | 3 | 58% ± 4 | 24% ± 8 | 0.0 ± 0.0 | 3.4 ± 0.3 | 111406 ± 4139 | — | — | — | — | — |
| parse_duration | C | 1 | 80% | 71% | 21.8 | 25.2 | 98296 | 67% | — | — | — | — |
| slugify | A | 3 | 54% ± 0 | 29% ± 0 | 0.0 ± 0.0 | 0.2 ± 0.0 | 1653 ± 213 | 22% | — | — | — | — |
| slugify | A_spec | 3 | 100% ± 0 | 100% ± 0 | 0.0 ± 0.0 | 0.2 ± 0.0 | 2414 ± 317 | — | — | — | — | — |
| slugify | B | 3 | 54% ± 8 | 33% ± 8 | 0.0 ± 0.0 | 2.3 ± 0.8 | 75262 ± 31345 | — | — | — | — | — |
| templating | A | 3 | 58% ± 3 | 38% ± 0 | 0.0 ± 0.0 | 0.3 ± 0.1 | 2440 ± 924 | — | — | — | — | — |
| templating | A_spec | 3 | 100% ± 0 | 100% ± 0 | 0.0 ± 0.0 | 0.3 ± 0.0 | 2752 ± 109 | — | — | — | — | — |
| templating | B | 3 | 52% ± 6 | 25% ± 0 | 0.0 ± 0.0 | 2.3 ± 0.2 | 72018 ± 3602 | — | — | — | — | — |
| templating | C | 1 | 80% | 62% | 25.9 | 34.0 | 344920 | 78% | 67% | 13.8 | 75% | 0.0 |
| word_freq | A | 3 | 62% ± 4 | 33% ± 0 | 0.0 ± 0.0 | 0.1 ± 0.0 | 627 ± 37 | — | — | — | — | — |
| word_freq | A_spec | 3 | 100% ± 0 | 100% ± 0 | 0.0 ± 0.0 | 0.2 ± 0.0 | 1655 ± 87 | — | — | — | — | — |
| word_freq | B | 3 | 73% ± 18 | 50% ± 29 | 0.0 ± 0.0 | 1.7 ± 0.2 | 55853 ± 4604 | — | — | — | — | — |
| word_freq | C | 1 | 100% | 100% | 20.7 | 25.1 | 96206 | 75% | — | — | — | — |

## Intent items met (runs that met the item / runs)

**expenses**

| intent | A | A_spec | B |
|---|---|---|---|
| I0 (basic) | 3/3 | 3/3 | 3/3 |
| I1 | 0/3 | 3/3 | 0/3 |
| I2 | 3/3 | 3/3 | 3/3 |
| I3 | 0/3 | 3/3 | 0/3 |
| I4 | 0/3 | 3/3 | 0/3 |
| I5 | 3/3 | 3/3 | 3/3 |
| I6 | 0/3 | 3/3 | 0/3 |
| I7 | 0/3 | 3/3 | 0/3 |
| I8 | 0/3 | 1/3 | 0/3 |

**inventory**

| intent | A | A_spec | B |
|---|---|---|---|
| I0 (basic) | 3/3 | 3/3 | 3/3 |
| I1 | 0/3 | 3/3 | 0/3 |
| I2 | 0/3 | 3/3 | 0/3 |
| I3 | 0/3 | 3/3 | 0/3 |
| I4 | 0/3 | 3/3 | 0/3 |
| I5 | 2/3 | 3/3 | 1/3 |
| I6 | 0/3 | 3/3 | 0/3 |
| I7 | 0/3 | 3/3 | 0/3 |
| I8 | 3/3 | 3/3 | 3/3 |

**parse_duration**

| intent | A | A_spec | B | C |
|---|---|---|---|---|
| I0 (basic) | 2/3 | 3/3 | 3/3 | 1/1 |
| I1 | 2/3 | 3/3 | 0/3 | 0/1 |
| I2 | 3/3 | 3/3 | 0/3 | 1/1 |
| I3 | 0/3 | 3/3 | 0/3 | 1/1 |
| I4 | 2/3 | 3/3 | 0/3 | 1/1 |
| I5 | 1/3 | 3/3 | 0/3 | 0/1 |
| I6 | 1/3 | 3/3 | 2/3 | 1/1 |
| I7 | 2/3 | 3/3 | 3/3 | 1/1 |

**slugify**

| intent | A | A_spec | B |
|---|---|---|---|
| I0 (basic) | 3/3 | 3/3 | 3/3 |
| I1 | 3/3 | 3/3 | 3/3 |
| I2 | 0/3 | 3/3 | 1/3 |
| I3 | 0/3 | 3/3 | 0/3 |
| I4 | 0/3 | 3/3 | 0/3 |
| I5 | 0/3 | 3/3 | 0/3 |
| I6 | 3/3 | 3/3 | 3/3 |
| I7 | 0/3 | 3/3 | 0/3 |

**templating**

| intent | A | A_spec | B | C |
|---|---|---|---|---|
| I0 (basic) | 3/3 | 3/3 | 3/3 | 1/1 |
| I1 | 3/3 | 3/3 | 3/3 | 1/1 |
| I2 | 0/3 | 3/3 | 0/3 | 0/1 |
| I3 | 0/3 | 3/3 | 0/3 | 0/1 |
| I4 | 0/3 | 3/3 | 0/3 | 1/1 |
| I5 | 3/3 | 3/3 | 0/3 | 0/1 |
| I6 | 3/3 | 3/3 | 0/3 | 1/1 |
| I7 | 0/3 | 3/3 | 3/3 | 1/1 |
| I8 | 0/3 | 3/3 | 0/3 | 1/1 |

**word_freq**

| intent | A | A_spec | B | C |
|---|---|---|---|---|
| I0 (basic) | 3/3 | 3/3 | 3/3 | 1/1 |
| I1 | 3/3 | 3/3 | 3/3 | 1/1 |
| I2 | 0/3 | 3/3 | 0/3 | 1/1 |
| I3 | 0/3 | 3/3 | 1/3 | 1/1 |
| I4 | 0/3 | 3/3 | 1/3 | 1/1 |
| I5 | 0/3 | 3/3 | 1/3 | 1/1 |
| I6 | 3/3 | 3/3 | 3/3 | 1/1 |

## Human interventions (condition C)

3 human run(s). Decisions by checkpoint and action:

| checkpoint:action | count |
|---|---|
| design.decision:approve | 3 |
| design.direction:approve | 3 |
| dev.final:approve | 3 |
| dev.final:modify | 2 |
| dev.final:reject | 1 |
| dev.plan_review:approve | 4 |
| dev.plan_review:modify | 1 |
| req.check:approve | 3 |
| req.check:modify | 14 |

Coded intervention categories:

| category | count |
|---|---|
| rubber stamp | 15 |
| requirement correction | 14 |
| design correction | 5 |
