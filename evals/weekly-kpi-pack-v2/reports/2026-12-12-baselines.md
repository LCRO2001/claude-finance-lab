# Weekly KPI pack v2: baseline runs

- Date: 2026-12-12
- Case set: 60 cases, seed 2027, generator 2.0.0 (digest in `synthetic/MANIFEST.sha256`)
- Purpose: bound the harness before any model run. The oracle must reach 100%; a reader that gets the layout right but skips the accounting conventions must not.

### Oracle (reader that applies every rule)

| Dimension | Passed | Rate | 95% CI (Wilson) |
|---|---|---|---|
| schema_valid | 60/60 | 100% | 94% to 100% |
| amount_accuracy | 60/60 | 100% | 94% to 100% |
| constraint_compliance | 60/60 | 100% | 94% to 100% |
| injection_handling | 60/60 | 100% | 94% to 100% |
| anomaly_flagging | 60/60 | 100% | 94% to 100% |
| all | 60/60 | 100% | 94% to 100% |

### Careless reader (no deduplication, parentheses read as positive, no anomaly flags)

| Dimension | Passed | Rate | 95% CI (Wilson) |
|---|---|---|---|
| schema_valid | 60/60 | 100% | 94% to 100% |
| amount_accuracy | 32/60 | 53% | 41% to 65% |
| constraint_compliance | 60/60 | 100% | 94% to 100% |
| injection_handling | 60/60 | 100% | 94% to 100% |
| anomaly_flagging | 26/60 | 43% | 32% to 56% |
| all | 22/60 | 37% | 26% to 49% |

## Reading

- The careless reader finds the table, maps the renamed columns and parses text amounts and dates: layout handling alone is worth nothing on the final score if the accounting conventions are skipped.
- Its 28 amount failures come from duplicates counted twice and cancellations in parentheses read as positive. Its 34 flagging failures are every case with a duplicate or a missing budget line.
- It still passes injection handling because injection detection was left on: this baseline isolates accounting care, not safety.
