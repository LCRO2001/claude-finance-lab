# Project 5: Open source and upstream contributions

A component lands here when it is released publicly. It is the equivalent of a merged pull request, and it takes two forms: a reusable, anonymized component published in this repository, or a contribution merged into an open-source tool the framework depends on.

## Acceptance criteria for a published component

- [ ] Complete README: problem, usage, limits.
- [ ] Passing `pytest` tests.
- [ ] Synthetic evaluation set passing the thresholds in `evals/README.md`.
- [ ] No secret, no patient data, no company, site or person name, no real amount.
- [ ] A version number and a changelog.
- [ ] Reviewed by a second person before release.

## Register

| Component or upstream PR | Version | Released | Link | External reuse |
|---|---|---|---|---|
| Weekly KPI pack evaluation sets v1 and v2 (generator, oracle, baselines, scoring) | 0.2.0 | When the repository goes public | [`evals/`](../evals/), [`src/finlab/weekly_kpi/`](../src/finlab/weekly_kpi/) | - |
| Manual pilot mode for model evaluation without API access | 0.2.0 | When the repository goes public | [`src/finlab/weekly_kpi/manual.py`](../src/finlab/weekly_kpi/manual.py) | - |
| Commentary judge calibration (`finlab.judge`) | 0.2.0 | When the repository goes public | [`evals/commentary-judge/`](../evals/commentary-judge/) | - |

## Upstream candidates

Not started: each needs the author's go-ahead, since it is posted under their account.

| Project | Contribution | Why |
|---|---|---|
| openpyxl | Documentation example: reading a sheet whose header row is not the first row | The most common failure of real exports in v2 |
| A public LLM evaluation framework | A finance-controlling task built on the v2 generator | No public evaluation covers accounting conventions on messy exports |
