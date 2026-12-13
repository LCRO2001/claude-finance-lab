# PM-YYYY-NN: short title

Copy this file to `postmortems/PM-YYYY-NN-title.md`. One file per incident. Published post-mortems are anonymized: aliases only, no real amounts.

1. **Symptom**: what was observed, by whom, when.
2. **Impact**: deliverable, recipients (by role), order of magnitude at stake, distributed or not.
3. **Hypotheses**: candidate causes, ranked by likelihood.
4. **Investigation**: checks run (totals, line-by-line reconciliation, output diff, files and sheets read) and results.
5. **Root cause**: data, instruction, tool or model.
6. **Fix**: change to skill, pipeline or control (link to the commit).
7. **Prevention**: case added to the evaluation set (link to the case).
8. **Before / after**: evaluation score before and after the fix.

## Priority incident types

- Excel misread: merged cells, hidden rows, subtotals counted twice.
- Period or cut-off error (month, ISO week, MTD vs YTD).
- Wrong entity, wrong currency or wrong version code (actual vs budget).
- Plausible but false variance explanation.
- Undetected duplicate.
