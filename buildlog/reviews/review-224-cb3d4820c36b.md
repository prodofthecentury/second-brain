VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261228-stage1-v2-checker-replay-pr1d-1-v2.md` is commit `223c159d0e2b` (28 Dec 2026, 7:18 am NZDT). That commit contains only the card. The first program commit is `cb3d4820c36b` (28 Dec 2026, 7:18 am NZDT). Its parent is the card commit, and it adds `scripts/stage1_v2_checker/replay.py`. The two commits share a timestamp. The parent link is what decides the order.
Head reviewed: `cb3d4820c36b9e6135f4e52c2f76e38646bfa250` (PR #224).
Slice measures on this head passed. CI on this head is not complete. The card says the slice accepts nothing and claims ZERO Step 5 gate pass.
Tests and mutants passed in both SymPy modes at 19 tests and 87 mutants, 0 survivors. Parent-relative counted diff is 282. GitHub checks: macos-latest and windows-latest cancelled.
Not measured: laptop p95, and the cancelled matrix legs.
