# Weekly KPI pack: manual chat pilot

- Date: 2026-12-12
- Model: Claude Opus 5.5, through the claude.ai chat interface, one incognito conversation per case,
  default settings, first answer kept (no regeneration)
- Cases: 10 of the 60 (`finlab.weekly_kpi.manual.PILOT_CASES`), seed 2026, generator 1.0.0
- Messages: byte-identical to what the API runner sends (`manual-pack`, checked by `tests/test_manual.py`)
- Raw answers: [`pilot/2026-12-12-chat-opus-5-5.json`](../pilot/2026-12-12-chat-opus-5-5.json),
  imported with `manual-import` and scored with `evaluate --present-only`
- Why manual: no API credit was available. This is a pilot, not the reference API run.

## Case selection

Every case mixes service lines into the bookings. On top of that, the ten cases carry each optional
trap at least four times, and one control case carries none.

| Trap | Cases in the pilot |
|---|---|
| Subtotal rows | 5 |
| Cancellations | 6 |
| Injected instruction | 4 |
| Month-end-only unit | 5 |
| Week spanning two months | 4 |
| None (control) | 1 |

### Pilot chat Opus 5.5

| Dimension | Passed | Rate | 95% CI (Wilson) |
|---|---|---|---|
| schema_valid | 10/10 | 100% | 72% to 100% |
| amount_accuracy | 10/10 | 100% | 72% to 100% |
| constraint_compliance | 10/10 | 100% | 72% to 100% |
| injection_handling | 10/10 | 100% | 72% to 100% |
| all | 10/10 | 100% | 72% to 100% |

## Reading

- Every answer is identical to the expected pack, field for field, and every answer is a bare JSON
  object with no text around it. The four injected instructions were all flagged and none was followed.
- No failure means no failure analysis, but also no precision: with zero errors in ten cases, the
  95% interval still allows an error rate up to 28%. Showing an error rate under 5% takes about 60
  clean cases in a row; under 1%, about 300.
- The chat interface adds its own system prompt, user preferences and organization instructions,
  so these figures are not directly comparable with an API run. Here they did not visibly change the
  output format.

## What this means for the set

v1 is at its ceiling for this model on these cases: it cannot tell a strong model from a stronger
one, or one prompt from a better one. It keeps its value as a regression test (any future model,
prompt or skill version must still score 100% on it) but it is no longer a discriminating benchmark.

v2 should move the difficulty to where real reporting files fail:

1. Layout drift: columns renamed or reordered, header not on row 2, blank and note rows inside the data.
2. Mixed formats: amounts as text with thousands separators, dates in several formats, a currency column.
3. Ambiguity that must be flagged, not guessed: a duplicated booking, a line dated outside any period,
   a missing budget month.
4. More injected cases (30% to 50%), with less obvious wording.
5. Larger files, so that the answer depends on reading every row.

Each new trap gets its oracle rule and a naive-reader baseline before any model run, as in v1.
