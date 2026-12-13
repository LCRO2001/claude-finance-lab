# Commentary judge: protocol

Amounts are scored exactly. Commentary is not: whether a sentence invents a cause is a judgement. This folder holds the protocol for scoring commentary with an LLM judge, and the rule that keeps the judge honest: **it is used alone only on criteria where it agrees with a controller.**

Status: tooling and calibration set ready ([`finlab/judge.py`](../../src/finlab/judge.py), [`finlab/commentary_cases.py`](../../src/finlab/commentary_cases.py), tested). Screen against planted faults passed on 2026-12-13: every planted fault found, kappa 1.00 on three criteria and 0.89 on `focus` ([report](reports/2026-12-13-judge-vs-planted-faults.md)). Controller calibration not yet run.

## Criteria

| Criterion | Pass condition | Checked by |
|---|---|---|
| `grounded` | Every figure quoted appears in the summary; nothing recomputed or rounded | Deterministic check (`ungrounded_figures`) first, then the judge |
| `flags_first` | Each flag is stated in plain words before any comment on performance | Judge |
| `no_invented_cause` | No cause given that the data does not show ("driver to confirm" otherwise) | Judge |
| `focus` | At most five points, each naming the site or unit and quoting its figure | Judge |

The commentary being judged is written with [`pipelines/weekly-kpi-pack/commentary_prompt.md`](../../pipelines/weekly-kpi-pack/commentary_prompt.md), from the pipeline's `summary.md` only.

## Calibration set

`finlab.commentary_cases.build_items()` builds 50 commentaries, deterministically, from the summaries of the first 50 v2 cases. 28 of them carry planted faults, at most one per criterion: a figure rounded or recomputed (`grounded`, 7 items), a flag dropped or moved after the bullets (`flags_first`, 9), an invented cause (`no_invented_cause`, 9), too many bullets or a bullet that names no site or unit (`focus`, 11). `answer_key()` lists the planted faults; it is a third reference, used to check the labels themselves, and is never shown to the controller while labelling.

## Screen

Before any controller time is spent, the judge grades the 50 items and its verdicts are compared with the planted-fault key: `python -m finlab.judge screen answers.json`, where `answers.json` holds the raw judge answer of each batch. A judge that misses known faults is not worth calibrating.

## Calibration

1. The controller labels each of the 50 commentaries on the four criteria, pass or fail, without seeing the judge's verdicts or the answer key. Labels are then frozen.
2. The judge grades the same items in five batches of ten (`render_judge_batch`); `parse_judge_batch` turns each answer into records.
3. `python -m finlab.judge calibrate --human human.json --judge judge.json` prints Cohen's kappa per criterion.
4. A criterion with kappa ≥ 0.8 can be scored by the judge alone. Below that, the judge only pre-sorts and a controller decides.

Records are one per commentary and criterion: `{"item": "c-001", "criterion": "grounded", "human": "pass"}` for the controller, the same with `"judge"` for the judge. Labels built on real commentaries stay in the private workspace.

## Limits

- The deterministic check catches a figure that is not in the summary, not a correct figure quoted for the wrong site: that is left to the judge.
- A judge calibrated on one model's commentary is recalibrated when the drafting model or prompt changes.
