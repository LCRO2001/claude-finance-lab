# claude-finance-lab

A framework for industrializing Claude in corporate finance controlling: domain context, orchestration, evaluation and reliability of financial deliverables.

> Everything in this repository is anonymized and synthetic: no company, site or person names, no real figures, no patient data, no secrets. See [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## Principle

Nobody outside Anthropic trains Claude: the model weights are not ours to change. This repository pushes the system around the model instead: the context it is given, the tools it drives, how it is orchestrated and how its output is measured.

The work runs on two layers. This public repository holds the method: templates, evaluation harness, synthetic datasets and write-ups. Real skills, data and runs live in a private workspace that never touches the repository; only aggregated, anonymized results come back here.

## The five projects

| Folder | Project | Question it answers | Delivered |
|---|---|---|---|
| [`skills/`](skills/) | 1. Domain alignment | Does Claude apply the team's conventions on the first attempt? | [`weekly-kpi-pack`](skills/weekly-kpi-pack/) skill 1.0.0 |
| [`pipelines/`](pipelines/) | 2. Orchestration | Does the deliverable get produced on its own, on time, with no manual fix? | [Weekly KPI pack pipeline](pipelines/weekly-kpi-pack/): reader, controls, reviewer summary, weekly scheduled check |
| [`evals/`](evals/) | 3. Evaluation and safety | Can we trust the figures? | Two 60-case sets ([v1](evals/weekly-kpi-pack/), [v2](evals/weekly-kpi-pack-v2/)), baselines, manual and API runners, [commentary judge](evals/commentary-judge/) protocol |
| [`postmortems/`](postmortems/) | 4. Post-mortems | Why did an error happen, and why will it not come back? | [PM-2026-01](postmortems/PM-2026-01-identity-in-commit-metadata.md), [PM-2026-02](postmortems/PM-2026-02-eval-run-blocked-without-api-credit.md), [PM-2026-03](postmortems/PM-2026-03-answers-pasted-under-the-wrong-case.md) |
| [`shared/`](shared/) | 5. Open source | What has been published, and who reuses it? | [Register](shared/README.md) of released components and upstream candidates |

## Stack

Claude (projects, skills, connectors, scheduled tasks) · Python 3.11+ (pandas, openpyxl, pypdf) · Excel / Power Query · EPM/BI platform · ERP · clinical billing system.

## Operating rules

- The model reasons, Python computes: no amount that leaves the team is computed by the model.
- Any deliverable for senior management is reviewed by a human before it is sent.
- Every new skill version passes the evaluation set before it is used.
- Every closed incident adds at least one case to the evaluation set.

## Getting started

```bash
pip install -e ".[dev]"
pytest

# Build the messy-export case set and run the pipeline on one case
python -m finlab.weekly_kpi.cli build --set v2 --out evals/weekly-kpi-pack-v2/synthetic
python pipelines/weekly-kpi-pack/run.py --config pipelines/weekly-kpi-pack/config.yaml
```

`tests/test_repo_hygiene.py` fails if a secret or a real data file is committed. Code lives in `src/finlab/`; each evaluation set documents its own commands.

## Key results

| Evaluation set | Cases | Status |
|---|---|---|
| [Weekly KPI pack v1](evals/weekly-kpi-pack/) | 60 synthetic, clean workbooks | Oracle 60/60, naive reader 0/60. Manual chat pilot, Claude Opus 5.5: 10/10 on every dimension (95% CI 72% to 100%). At its ceiling: kept as a regression test. |
| [Weekly KPI pack v2](evals/weekly-kpi-pack-v2/) | 60 synthetic, messy exports | Oracle 60/60, careless reader 22/60. Manual chat pilot, Claude Opus 5.5: 9/10 (60% to 98%). Every trap in the file handled; the one failure is a sign error in a derived variance, which the pipeline's controls block. |
| [Pipeline](pipelines/weekly-kpi-pack/) | 60 v2 exports | 60/60 packs exact, 0 manual fixes, no amount computed by a model. |
| [Commentary judge](evals/commentary-judge/) | 50 synthetic commentaries | Screen against planted faults, Claude Opus 5.5 as judge: 36/36 faults found, kappa 1.00 on three criteria, 0.89 on `focus` (two false alarms from rubric overlap). Controller calibration still to run. |

Full figures and intervals in each set's `reports/` folder.

**What the measures say so far.** On clean files, Claude makes no error. On messy exports, it reads everything right (layouts, text amounts, parentheses, duplicates, missing budgets, injected instructions) and its residual errors move to arithmetic on figures it has already found. That is exactly what the operating rule below is for: the model reasons, Python computes and checks.

## Roadmap

| Phase | Content | Status |
|---|---|---|
| 1. Foundation | Repository, governance, first evaluation set | Done |
| 2. Measure | Baselines and model pilots on the weekly pack (v1, v2); commentary judge calibrated to kappa ≥ 0.8 | Pilots done; judge screen passed, controller calibration to run; three API runs per configuration once API access is funded |
| 3. Harden | Skill, pipeline, post-mortems, scheduled run (100% of amounts exact) | Done for the weekly pack; next deliverables listed in [`skills/`](skills/) |
| 4. Publish | Anonymized method and templates, upstream contributions | Public since 2026-12-13, after employer clearance; upstream candidates in [`shared/`](shared/) |

## Licence

[MIT](LICENSE). Contributions welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).
