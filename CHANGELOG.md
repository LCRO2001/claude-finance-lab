# Changelog

## 0.2.1 (2026-12-13)

- Commentary judge screen against planted faults (`python -m finlab.judge screen`): Claude Opus 5.5 found 36/36 planted faults; kappa 1.00 on `grounded`, `flags_first` and `no_invented_cause`, 0.89 on `focus`. Report and raw answers in `evals/commentary-judge/`.
- Repository made public with a single-commit, English-only history.

## 0.2.0 (2026-12-12)

- Weekly KPI pack **v2** evaluation set: 60 cases built on messy exports (layout drift, text amounts and dates, parentheses negatives, out-of-window rows, duplicated references, missing budget lines, subtler injected instructions). Oracle 60/60, careless reader 22/60.
- New scoring dimension `anomaly_flagging`; `injection_handling` now checks the instruction flag only. v1 results are unchanged (v1 has no anomaly flags).
- Manual pilot mode (`manual-pack`, `manual-import`) for model runs through a chat interface when no API credit is available. v1 pilot with Claude Opus 5.5: 10/10.
- Pipeline `pipelines/weekly-kpi-pack/`: reader, controls, reviewer summary, run log, commentary prompt; scheduled workflow checking 60 exports every Monday.
- Skill `skills/weekly-kpi-pack/` 1.0.0.
- Commentary judge protocol and tooling (`finlab.judge`): deterministic grounding check, kappa calibration per criterion.
- v2 manual pilot with Claude Opus 5.5: 9/10, one sign error in a derived variance (caught by the pipeline controls).
- `manual-import --cases` moves answers pasted under the wrong case, by the week they state, and records the moves.
- Post-mortems PM-2026-01, PM-2026-02 and PM-2026-03.
- MIT licence, contributing guide.
- Commentary calibration set (`finlab.commentary_cases`): 50 synthetic commentaries with planted faults and an answer key; batch judging (`render_judge_batch`, `parse_judge_batch`) and `calibrate --human --judge`.

## 0.1.0 (2026-12-12)

- Repository structure, governance, hygiene test, CI.
- Weekly KPI pack v1 evaluation set: 60 synthetic cases, deterministic scoring, Wilson intervals, McNemar and kappa helpers, oracle and naive baselines, Anthropic API runner and manual workflow.
