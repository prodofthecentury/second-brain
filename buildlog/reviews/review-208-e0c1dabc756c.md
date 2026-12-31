VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261226-ci-timeout-and-docs-fastpath-v8.md` is commit `995e18b21511` (27 Dec 2026, 12:35 pm NZDT). That commit contains only the card. The first program commit is `3d5273673d44` (27 Dec 2026, 12:37 pm NZDT). Its parent is the card commit, and it edits `.github/workflows/ci.yml` and adds `scripts/ci_change_class.py`.
Head reviewed: `e0c1dabc756c056963f56d4639b382acc5953ecd` (PR #208).
The card measures passed on this box. CI on this head is not green.
`python3 -m unittest scripts.ci_change_class_tests` exited 0, Ran 2, OK, family seed 20261226, mutants 4, survivors 0. `python3 buildlog/tools/buildlog.py check` printed `109 entries, 0 problems`. Counted lines excluding the card are 296, at most 300. GitHub check `hard-failure-fingerprint` failed. The card says unit n is not a CI wall-clock proof, and docs-only CI duration stays NOT MEASURED.
Not measured: docs-only CI duration after merge.
