VERDICT: FAILED
Card committed before the code: yes.
The card `buildlog/cards/H-20261210-uv-digest-fail-closed.md` is commit `cdb5200fd50f` (10 Dec 2026, 2:45 am NZDT). That commit contains only the card. The first program commit is `d9c096f4ccbc` (10 Dec 2026, 2:47 am NZDT). Its parent is the card commit, and it adds `scripts/uv_digest_fail_closed_tests.py` plus rows in `scripts/system_safety_tests.py` and `scripts/test_all.py`.
Head reviewed: `493fcbd0b0301917bd8a38ae973f185a7cad357f` (PR #132).
The box measure passed, and the card suite failed on Windows CI.
`python3 -m unittest scripts.uv_digest_fail_closed_tests -v` exited 0 and printed `mutants: killed 19/19 applicable; skipped M18 (identical); M20 killed`. GitHub check `windows-latest (Python 3.11)` on this head failed. The failing suite was `uv_digest_fail_closed`. `test_matrix` failed three cases, including `shasum-bad`, with rc 127, `cygpath: command not found`, and a leftover `.local\bin\uv`. The card requires a tampered archive to leave no uv binary.
Not measured: a local PowerShell run. This box has no Windows runner.
