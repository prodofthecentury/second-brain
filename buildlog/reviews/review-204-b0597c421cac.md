VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261226-web-clipper-origin-v3.md` is commit `38acefd87bb3` (27 Dec 2026, 12:34 pm NZDT). That commit contains only the card. The first program commit is `ec051b163f0a` (27 Dec 2026, 12:35 pm NZDT). Its parent is the card commit, and it edits `scripts/web_clipper.py` and adds `scripts/web_clipper_origin_tests.py`.
Head reviewed: `b0597c421cac1e3f0820ae82a6a6599084ce7b46` (PR #204).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it.
`python3 -m unittest scripts.web_clipper_origin_tests -v` exited 0 and printed `SPOOF_FAMILY_CASES 64`. `python3 buildlog/tools/buildlog.py check` printed `110 entries, 0 problems`. Counted lines excluding the card are 252, at most 300. GitHub check runs on this head: 12 success.
Not measured: a live vault clip. Tests used a fake temp vault.
