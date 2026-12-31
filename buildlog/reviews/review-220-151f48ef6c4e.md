VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261226-ci-timeout-and-docs-fastpath.md` is commit `f276ff244859` (27 Dec 2026, 12:29 pm NZDT). That commit contains only the card. The first program commit is `a414dfa2978e` (27 Dec 2026, 12:37 pm NZDT). Its parent is the card commit, and it edits `.github/workflows/ci.yml` and adds `scripts/ci_fastpath_classify.py`.
Head reviewed: `151f48ef6c4e2cdb6e39240678409a208a25e12d` (PR #220).
The unit measure passed. The speed gate was not measured, and CI on this head is not green.
`python3 scripts/ci_fastpath_tests.py --expect-tests 37 --expect-mutants 24` exited 0 in both SymPy modes and printed `37/37 rows passed, 24/24 mutants killed, 0 surviving`. Counted lines excluding the card are 300. GitHub checks: `hard-failure-fingerprint` failure, and `windows-latest (Python 3.11)` failure.
Not measured: G7 speed check.
