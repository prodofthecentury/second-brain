VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261226-buildlog-search-packs-v4.md` is commit `5a23617bec22` (27 Dec 2026, 12:33 pm NZDT). That commit contains only the card. The first program commit is `35e2c9065bfc` (27 Dec 2026, 12:35 pm NZDT). Its parent is the card commit, and it edits `buildlog/tools/buildlog.py` and adds `scripts/buildlog_packs_search_tests.py`.
Head reviewed: `fdf6f9be83ba7a5ba21948c351fb3bd215fa9c25` (PR #201).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it.
`python3 -m unittest scripts.buildlog_packs_search_tests -v` exited 0, Ran 8, OK. `python3 buildlog/tools/buildlog.py check` printed `110 entries, 0 problems`. Counted lines excluding the card are 299, at most 300. Default search with the master `4fcd3612` tool and the pull-request tool, on the same ledger tree, was identical for `ledger`, `packs`, `pack`, a no-hit token, and bare search. GitHub check runs on this head: 12 success.
Not measured: a separate Windows-only packs walk beyond the CI Windows leg, which succeeded.
