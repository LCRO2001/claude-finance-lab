# Pipeline: weekly KPI pack

From the weekly export to a pack a controller can sign off, with no manual fix and no amount computed by a language model.

## Problem

Every week, a KPI pack for two sites and three network units is rebuilt by hand from a booking export and a budget file. The export is never quite the same: columns move, amounts arrive as text, a booking appears twice, a budget line is missing. The manual pass takes time and is exactly where errors slip in (see [`evals/weekly-kpi-pack-v2/`](../../evals/weekly-kpi-pack-v2/)).

## Architecture

```
export (xlsx) ──> reader ──> pack.json ──> controls ──> summary.md ──> Claude: commentary ──> controller sign-off
                  finlab.weekly_kpi.v2     finlab.weekly_kpi.controls       (draft only)
```

| Step | Who | What |
|---|---|---|
| Extraction and processing | Python | Finds the header, maps columns, parses text amounts and dates, drops totals and out-of-window rows, counts duplicated references once, computes every amount |
| Controls | Python | Schema, arithmetic identities (WoW, variances, total), known flags only. A failed control blocks distribution |
| Summary | Python | Status (`blocked`, `review`, `ready`), flags in plain words, tables |
| Commentary | Claude | Drafts the variance commentary from `summary.md` only, never from the raw export ([`commentary_prompt.md`](commentary_prompt.md)) |
| Sign-off | Controller | Reads flags first, then commentary; nothing leaves the team before this step |

## Usage

```bash
pip install -e ".[dev]"
python -m finlab.weekly_kpi.cli build --set v2 --out evals/weekly-kpi-pack-v2/synthetic
python pipelines/weekly-kpi-pack/run.py --config pipelines/weekly-kpi-pack/config.yaml
```

Outputs go to `out/` (kept out of git): `pack.json`, `summary.md` and `runs.md`, the run log. The exit code is 1 when the pack is blocked, so a scheduler can alert on it.

The scheduled workflow [`weekly-pipeline.yml`](../../.github/workflows/weekly-pipeline.yml) runs the pipeline every Monday on every synthetic v2 case and fails if any pack differs from the expected one: a regression test for the reader on 60 messy exports.

## Results

| Measure | Value |
|---|---|
| Synthetic v2 exports processed exactly | 60/60 (all traps included) |
| Manual fixes per run | 0 |
| Run time per pack | under one second |
| Amounts computed by a model | 0 |

The before/after on real weeks (manual time per cycle, corrections after sending) is measured in the private workspace and reported here in aggregate only.

## Limits

- The reader knows the header names it has seen. A new column name stops the run (header not found) instead of guessing: deliberate, but it needs a one-line update.
- Injected instructions are detected by matching known texts in this synthetic setting. On real files, detection is Claude's job in the commentary step, and the control is the rule that Claude never takes instructions from data.
- The commentary is not scored yet; see [`evals/commentary-judge/`](../../evals/commentary-judge/).
