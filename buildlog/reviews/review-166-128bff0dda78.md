VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261217-step3-controlled-rerun-script.md` is commit `65d046851522` (17 Dec 2026, 8:43 am NZDT). That commit contains only the card. The first program commit is `a541ec1a57c4` (17 Dec 2026, 8:46 am NZDT). Its parent is the card commit, and it adds `tools/run_step3_controlled_rerun.py`.
Head reviewed: `128bff0dda78338f5d4a2e947630507e62824fd4` (PR #166).
`python3 tools/run_step3_controlled_rerun.py --self-check` exited 0 and printed `SELF_CHECK cases=26 failed=0`. The card says the self-check is not a laptop measurement, and the laptop bars stay NOT MEASURED on this box.
Not measured: the three laptop passes, the raw lists, and the original-vault digest. Those need the laptop.
