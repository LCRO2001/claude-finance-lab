# Commentary judge: screen against planted faults

- Date: 2026-12-13
- Judge: Claude Opus 5.5, through the claude.ai chat interface, one incognito conversation per batch, default settings, first answer kept
- Items: the 50 commentaries of `finlab.commentary_cases.build_items()` (set 1.0.0, seed 2027), graded in five batches of ten with `render_judge_batch`
- Reference: the generator's planted-fault key (`answer_key()`), not a controller
- Raw answers: [`pilot/2026-12-13-judge-opus-5-5.json`](../pilot/2026-12-13-judge-opus-5-5.json); `python -m finlab.judge screen` reproduces the table

## What this is, and what it is not

A screen: can the judge find faults that are known to be there, without flagging clean text? It is the cheap first gate before the real calibration against a controller, which this run does not replace. Passing the screen is necessary for using the judge; it is not sufficient.

## Results

All 200 verdicts were returned and parsed (one batch wrapped its JSON in a code fence; the parser handles it).

| Criterion | Planted faults | Found | Missed | False alarms | Agreement | Kappa |
|---|---|---|---|---|---|---|
| `grounded` | 7 | 7 | 0 | 0 | 50/50 (93% to 100%) | 1.00 |
| `flags_first` | 9 | 9 | 0 | 0 | 50/50 (93% to 100%) | 1.00 |
| `no_invented_cause` | 9 | 9 | 0 | 0 | 50/50 (93% to 100%) | 1.00 |
| `focus` | 11 | 11 | 0 | 2 | 48/50 (87% to 99%) | 0.89 |

Every planted fault was found. The only disagreements are two extra `focus` failures.

## Disagreement analysis

| Item | Key | Judge | What the commentary does |
|---|---|---|---|
| `c-019` | pass | fail | Its first bullet quotes a rounded figure ("about 1,070,000"), the planted `grounded` fault |
| `c-036` | pass | fail | Same pattern ("about 1,810,000") |

Both are rubric overlap, not judge error. `focus` asks that each point "quote its figure"; a rounded figure is arguably not the figure, so the judge charged the same fault twice. It did so in two of the five items where a rounding was planted without a `focus` fault (`c-004`, `c-010` and `c-049` passed `focus`), so the double charge is also inconsistent.

Fix for the next version of the rubric: `focus` becomes "at most five points, each naming the site or unit it is about"; the exactness of figures is judged under `grounded` only.

## Reading

- On faults of this kind (a rounded figure, a dropped or late flag, an invented cause, an overlong or unattributed list) the judge is reliable: 36 of 36 found, two false alarms explained by the rubric.
- The planted faults are clear-cut by design. Real commentary fails in subtler ways (a cause that is plausible but unsupported, a flag mentioned in passing), so the controller calibration remains the gate for letting the judge score alone.
- The judge and the commentary generator are not the same system (the commentaries come from a template script), but the judge and any future drafting model may be. Calibration will be repeated when Claude-written commentaries are scored.
