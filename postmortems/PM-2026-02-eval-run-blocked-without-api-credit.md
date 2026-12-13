# PM-2026-02: first Claude evaluation run blocked, no API credit

1. **Symptom**: the first `claude-eval` workflow run (5-case smoke test) failed in the "Run Claude" step after 20 seconds with `400 Your credit balance is too low to access the Anthropic API`.
2. **Impact**: no model measurement on the v1 set on the planned day. No wrong figure produced: the run stopped before any output.
3. **Hypotheses**: (a) invalid or mistyped key; (b) key stored under the wrong secret name; (c) no prepaid credit on the API account.
4. **Investigation**: the error was an authenticated `invalid_request_error`, not an authentication error, so (a) and (b) were ruled out: the key and secret wiring worked. The account had no prepaid credit, and new API accounts no longer receive trial credit. A chat subscription does not include API usage unless the plan provides monthly API credit.
5. **Root cause**: funding, not code. The run had been planned without checking how API usage would be paid.
6. **Fix**: a manual pilot mode. `manual-pack` exports the exact messages the API runner would send; a person pastes each one into a fresh chat (incognito, so no memory) and copies the answer back; `manual-import` turns the answers into a run that `evaluate` scores like any other. The v1 pilot ran the same day: 10/10.
7. **Prevention**: the cost of a run is estimated before it is planned (about 143,000 input tokens for the 60 v1 cases; the full protocol of three runs costs about 17 USD at list price), and the funding route is settled first. The 5-case smoke test stays the first step of any new configuration: it cost nothing here and found the problem in 20 seconds.
8. **Before / after**: model runs possible without API credit: none, then 10 cases per pilot in about 20 minutes of manual work. Manual runs are labelled as such and are not compared directly with API runs (different system prompt).
