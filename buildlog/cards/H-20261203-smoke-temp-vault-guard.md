# Hypothesis card H-20261203-smoke-temp-vault-guard
- Author: Cursor cloud agent. Area: security. Threat model: ACCIDENTAL MISCONFIGURATION ONLY.
- Prior: `buildlog.py check` at 6bed9320, 0 problems. Search vault / BRAIN_VAULT_DIR / smoke_test. Dead-ends DE-04, DE-17, DE-18. L-0034's pin stays unmet.
## Hypothesis
`python scripts/smoke_test.py` exits non-zero before importing `scripts.config` unless `BRAIN_VAULT_DIR` is lexically inside one accepted temp root and does not overlap the pointer text, the installed default, the repo, the main checkout, or home. A fresh temp copy still passes.
## Gates
- Allow only that lexical case. `normcase`, plus casefold on Windows and macOS. Prefix `vault` vs `vault-copy` is not containment.
- Refuse unset, overlap with the pointer, the installed default, the repo, the main checkout, and home. Refuse a temp root that is `/`, home, the repo, the main checkout, or an ancestor of the vault or its parent (`TMPDIR` = vault parent, `RUNNER_TEMP=/`). Do not resolve the vault on disk.
- Allow a fresh temp copy, a prefix sibling, and POSIX case-distinct paths. Subprocess: unset env, `scripts.config` not imported. Both SymPy modes. No `.github`, QUEUE, harness, gate, scorer, pin, or sealed-data edit.
- Measure: `python3 -m unittest scripts.smoke_vault_guard_tests`. Dataset NONE. Constructed cases only, not a rate.
## Change
`scripts/smoke_vault_guard.py`, the smoke_test preamble, the tests, one test_all line, this card, the limits card, one ledger entry.
## Fool / kill
Unresolved compare, `startswith`, trusting `/` or home. After 2 failed fix rounds, log FAILED.
