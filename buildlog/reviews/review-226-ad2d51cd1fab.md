VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261228-stage1-v2-checker-format-pr1e-1.md` is commit `25639ae7ba06` (28 Dec 2026, 7:18 am NZDT). That commit contains only the card. The first program commit is `ad2d51cd1fab` (28 Dec 2026, 7:18 am NZDT). Its parent is the card commit, and it adds `scripts/stage1_v2_checker/format.py`. The two commits share a timestamp. The parent link is what decides the order.
Head reviewed: `ad2d51cd1fabd2e2658d2e8df53683b1981c5650` (PR #226).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it. The card says the slice accepts nothing and claims ZERO Step 5 gate pass.
Tests `--expect-tests 21` exited 0 in both SymPy modes. Mutants printed `mutants=121 killed=121 survived=0` in both modes. Self-test printed PASS. `reason_engine_tests` exited 0 in both modes. Parent-relative counted diff is 92, under the 285 forecast and the 300 hard cap. GitHub check runs on this head: 12 success.
Not measured: Step 5 gates, which this slice does not claim. The accepting entry is not in this slice. Laptop p95 stays NOT MEASURED.
