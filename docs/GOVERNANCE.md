# Governance, anonymization and confidentiality

This repository is public. Anonymization is a hard rule, not a best effort.

## Never in this repository

- **Identifying names**: company, sites, destinations, people. Sites are referred to by aliases (Site A, Site B, Unit 1 to Unit 3). The mapping between aliases and real sites exists nowhere in this repository.
- **Real figures**: no actual, budget or forecast amount, even rounded or rescaled.
- **Internal identifiers**: system names, version codes, account numbers, cost-centre codes.
- **Patient data of any kind**, even anonymized. Framework: applicable data-protection law and medical professional secrecy.
- **Secrets**: API keys, service-account keys, passwords, connector tokens.
- **Real data files**: Excel, PDF, CSV or .eml exports from any source system.

## What goes in

- Code, generic rules and convention templates with placeholder values.
- **Synthetic** data only, and only inside a `synthetic/` folder.
- Aggregated, anonymized results (rates, scores, durations) from runs in the private workspace.

`tests/test_repo_hygiene.py` checks the file-level rules on every `pytest` run. Name and figure anonymization is checked by review before each commit.

## Private workspace

Real skills, reference values, evaluation cases and run logs stay in a private workspace that never syncs to this repository. In that workspace:

- Reference sources are read, never modified; outputs go to dedicated folders only.
- Any deliverable for senior management is reviewed before it is sent. Claude prepares, the controller signs off.
- Each run records who launched it, on which data, with which model and skill version.

## Publication gate

- [x] The author's employer has confirmed that publishing this anonymized framework, built in a work context, is permitted (intellectual-property and confidentiality clauses). Confirmed 2026-12-12.
- [x] Before each switch to public, and before each release: every file reviewed for names and real figures, and the author line of every commit checked (no personal email address, see [PM-2026-01](../postmortems/PM-2026-01-identity-in-commit-metadata.md)). Done for the switch to public on 2026-12-13: single English-only commit, author line on the no-reply address. Repeat before each release.
- [x] The repository owner's public profile carries no employer name. Checked 2026-12-13.

## Model runs and accounts

- Model runs on this repository use synthetic cases only. Real cases run in the private workspace.
- API keys live only in the repository's encrypted Actions secrets, never in a file or a chat.
- A manual chat run uses a fresh conversation with memory off (incognito), so that nothing from other work reaches the model, and is labelled as a manual run in its report.
