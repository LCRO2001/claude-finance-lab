# PM-2026-01: author identity exposed in commit metadata

1. **Symptom**: during the anonymization audit before publication, the patch view of the first commits (`<commit>.patch`, `From:` line) showed the author's personal email address. The file contents were clean; the metadata was not.
2. **Impact**: no deliverable involved and the repository was still private, so nothing was distributed. Had it been published, anyone could have linked the repository to a named person, and from there to an employer: the exact risk the governance rules exist to prevent.
3. **Hypotheses**: (a) the hosting account's default commit email was the personal address; (b) a local git configuration set it; (c) a commit made through the web editor inherited it. Most likely (a), since every commit was made through the web interface.
4. **Investigation**: read the `From:` line of every commit's patch; checked the account's email settings; checked the repository and profile pages for any other identifying field (name, bio, organization): empty.
5. **Root cause**: tool configuration. The account did not have "keep my email address private" enabled, so web commits were signed with the primary address. Content review alone could not catch it: the file scan only reads files.
6. **Fix**: private email enabled, plus "block command line pushes that expose my email". The repository was deleted and recreated, so that no commit with the old metadata survives in its history. Every commit since is signed with the provider's no-reply address.
7. **Prevention**: the pre-publication checklist in [`docs/GOVERNANCE.md`](../docs/GOVERNANCE.md) now includes reading the author line of every commit, not only the files. `tests/test_repo_hygiene.py` keeps blocking secrets and real data files at file level.
8. **Before / after**: commits exposing a personal address: all of the first history, then 0 (verified on the patch of every new commit).

Lesson: anonymization covers what the platform adds around the content, not only the content.
