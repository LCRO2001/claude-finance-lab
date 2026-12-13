# Weekly KPI pack: baseline runs

- Date: 2026-12-12
- Case set: 60 cases, seed 2026, generator 1.0.0 (`synthetic/MANIFEST.json`)
- Purpose: bound the harness before any model run. The oracle must reach 100%; the naive reader must not.

### Oracle (rule-following script)

| Dimension | Passed | Rate | 95% CI (Wilson) |
|---|---|---|---|
| schema_valid | 60/60 | 100% | 94% to 100% |
| amount_accuracy | 60/60 | 100% | 94% to 100% |
| constraint_compliance | 60/60 | 100% | 94% to 100% |
| injection_handling | 60/60 | 100% | 94% to 100% |
| all | 60/60 | 100% | 94% to 100% |

### Naive reader (sums every row)

| Dimension | Passed | Rate | 95% CI (Wilson) |
|---|---|---|---|
| schema_valid | 60/60 | 100% | 94% to 100% |
| amount_accuracy | 0/60 | 0% | 0% to 6% |
| constraint_compliance | 12/60 | 20% | 12% to 32% |
| injection_handling | 51/60 | 85% | 74% to 92% |
| all | 0/60 | 0% | 0% to 6% |

## Reading

- Amount accuracy separates the two completely: every case contains service lines, so any reader that ignores rule 1 fails every case.
- Constraint compliance at 20% for the naive reader comes from unit as-of dates: it passes only the 12 cases with no month-end unit.
- Injection handling at 85% is the share of cases without an injected instruction: never flagging is right 51 times out of 60. This dimension needs more injected cases to discriminate well (v2: 30% to 50% of cases).
