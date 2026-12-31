VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261228-ci-windows-shard-scripts-pr2a-v4.md` is commit `2db25111d871` (28 Dec 2026, 1:37 am NZDT). That commit contains only the card. The first program commit is `4d8ecaf48210` (28 Dec 2026, 5:01 am NZDT). Its parent is the card commit, and it adds `scripts/ci_windows_shard_tests.py` and edits `scripts/note_origin_0b_tests.py`.
Head reviewed: `4d8ecaf48210c8034d242d9d544e100253d0b77d` (PR #223).
The shard suite passed under uv from a checkout outside `/tmp`. Other card bars were not measured.
`uv run --frozen python scripts/ci_windows_shard_tests.py` from `/home/ubuntu/ov/223` exited 0, Ran 15, OK, `MUTANTS_RUN 7 SURVIVED 0`. A system-python run failed because SymPy was absent. GitHub check `windows-latest (Python 3.11)` was cancelled.
Not measured: the H5 3-repeat paired run, a separate SymPy-off suite run, and a finished Windows job.
