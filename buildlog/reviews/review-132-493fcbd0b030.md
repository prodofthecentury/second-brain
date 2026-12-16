VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261210-uv-digest-fail-closed.md` is commit `cdb5200fd50f` (10 Dec 2026, 2:45 am NZDT). That commit contains only the card. The first program commit is `d9c096f4ccbc` (10 Dec 2026, 2:47 am NZDT). Its parent is the card commit, and it adds `scripts/uv_digest_fail_closed_tests.py` plus rows in `scripts/system_safety_tests.py` and `scripts/test_all.py`.
Head reviewed: `493fcbd0b0301917bd8a38ae973f185a7cad357f` (PR #132). This pass did not re-run the measure, so the hypothesis gates stay unmeasured.
