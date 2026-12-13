# Project 2: Orchestration and scaling

Goal: move from one-off use to scheduled, measured chains that run without intervention. Guiding principle: the model reasons, Python computes.

## Pipeline layout

```
pipelines/<pipeline-name>/
├── README.md       # problem, architecture, results, limits
├── config.yaml     # paths, periods, entities: no hard-coded parameters
├── run.py          # entry point: extraction → processing → controls → distribution
└── runs.md         # run log (see below), anonymized
```

## Run log

Each run appends one line to `runs.md`:

| Date | Launched by | Data (period, entity alias) | Model | Skill version | Duration | Manual fixes | Status |
|---|---|---|---|---|---|---|---|

The "before" duration is measured on two or three manual cycles, before any automation.

## Candidates

| Pipeline | Frequency |
|---|---|
| Doctor-fee statement split and per-doctor emails | Monthly |
| Weekly site KPI pack | Weekly |
| Month-end close cockpit | Monthly |
