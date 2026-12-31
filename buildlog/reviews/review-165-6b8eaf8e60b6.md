VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261217-human-first-collaboration.md` is commit `d946aaa07ac0` (17 Dec 2026, 8:45 am NZDT). That commit contains only the card. The first program commit is `9ad160a3396d` (17 Dec 2026, 8:45 am NZDT). Its parent is the card commit, and it adds `scripts/human_first_collaboration.py` and `scripts/human_first_collaboration_tests.py`.
Head reviewed: `6b8eaf8e60b6e03ea15b6b70a784f1a524d5387c` (PR #165).
The card measure is `python -m unittest scripts.human_first_collaboration_tests`. `python` is not on PATH on this box. `python3 -m unittest scripts.human_first_collaboration_tests` exited 0, Ran 9, OK. GitHub check `macos-latest (Python 3.11)` was cancelled.
Not measured: the card command as written, and a finished macOS job.
