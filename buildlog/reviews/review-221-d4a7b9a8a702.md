VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261228-stage1-v2-checker-align-pr1c-1-v2.md` is commit `4a0989bb9d14` (28 Dec 2026, 7:18 am NZDT). That commit contains only the card. The first program commit is `d4a7b9a8a702` (28 Dec 2026, 7:18 am NZDT). Its parent is the card commit, and it adds `scripts/stage1_v2_checker/align.py`. The two commits share a timestamp. The parent link is what decides the order.
Head reviewed: `d4a7b9a8a702d838b78a4b5760bd69dc8db27be6` (PR #221).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it. The card says the slice accepts nothing and claims ZERO Step 5 gate pass.
Tests `--expect-tests 17` exited 0 in both SymPy modes. Mutants printed `mutants=53 killed=53 survived=0` in both modes. Self-test printed PASS. `reason_engine_tests` exited 0 in both modes. Parent-relative counted diff is 285, at most 300. GitHub check runs on this head: 12 success.
Not measured: Step 5 gates, which this slice does not claim. Laptop p95 stays NOT MEASURED.
