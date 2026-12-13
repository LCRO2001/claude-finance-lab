# PM-2026-03: pilot answers pasted under the wrong case

1. **Symptom**: the v2 manual pilot first scored 7/10. The three failing cases failed on almost every field at once, including `constraint_compliance` (wrong week), which no model error seen so far produces.
2. **Impact**: an evaluation result, not a deliverable. Reported as is, it would have understated the model by 20 points and pointed the analysis at the wrong cause.
3. **Hypotheses**: (a) the model computed for the wrong week; (b) the answers were pasted into the wrong fields of the collection page; (c) the messages were pasted into the wrong conversations.
4. **Investigation**: each answer states the week it was computed for. The answers filed under `case_024`, `case_034` and `case_037` stated the weeks of `case_034`, `case_037` and `case_024`: a clean rotation. Moved back, each matches its own expected pack except for one field. The weeks of the three cases are distinct, so the move is unambiguous. Hypothesis (b), or (c) with the same effect.
5. **Root cause**: the collection step. The page showed case numbers, not the week each case asks about, and nothing checked that a pasted answer belonged to its case.
6. **Fix**: `manual-import --cases` checks each answer's stated week against its case, moves an answer when exactly one case of the pilot has that week, and records every move in `run.json`. An answer whose week matches no case or several stays where it is and fails.
7. **Prevention**: test `test_answers_pasted_under_the_wrong_case_are_moved`. The collection page now shows the week each case asks about and warns as soon as a pasted answer states another week. The pilot report states the moves and the score before them.
8. **Before / after**: 7/10 as pasted, 9/10 once each answer is filed under the case it answers.

Lesson: in a manual run, the person is part of the harness. Check the harness's own steps before reading a failure as the model's.
