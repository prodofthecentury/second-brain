VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261227-stage1-v2-checker-literals-pr1a-3-v2.md` is commit `27b5d88009d3` (28 Dec 2026, 7:18 am NZDT). That commit contains only the card. The first program commit is `dc4a4ecfc6fa` (28 Dec 2026, 7:18 am NZDT). Its parent is the card commit, and it adds `scripts/stage1_v2_checker/literals.py`. The two commits share a timestamp. The parent link is what decides the order.
Head reviewed: `dc4a4ecfc6fa3edc21b3e435050e9878863993ea` (PR #217).
Slice measures on this head passed. CI on this head is not complete. The card says the slice accepts nothing and claims ZERO Step 5 gate pass.
Tests and mutants passed in both SymPy modes at the card counts, 13 tests and 25 mutants, 0 survivors. Self-test with the card expect-tests printed PASS. `reason_engine_tests` exited 0 in both modes. Parent-relative counted diff is 253. GitHub checks: macos-latest and windows-latest cancelled.
Not measured: laptop p95, and the cancelled matrix legs.
