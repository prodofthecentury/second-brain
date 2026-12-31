VERDICT: INCONCLUSIVE
Card committed before the code: yes.
The card `buildlog/cards/H-20261228-stage1-v2-checker-mutants-pr1e-2.md` is commit `834faf0076c6` (28 Dec 2026, 7:47 am NZDT). That commit contains only the card. The first program commit is `e785ecdf1840` (28 Dec 2026, 7:47 am NZDT). Its parent is the card commit, and it edits `scripts/stage1_v2_checker_mutants.py`. The two commits share a timestamp. The parent link is what decides the order.
Head reviewed: `e785ecdf1840f955fcb94b44b764a99ead18896d` (PR #227).
Slice measures on this head passed. CI on this head is not green. The card says the slice accepts nothing and claims ZERO Step 5 gate pass.
Tests `--expect-tests 21` exited 0 in both SymPy modes. Mutants printed `mutants=194 killed=194 survived=0` in both modes. FAIL-only classification passed 73/73 in the four SymPy modes. `BRAIN_VAULT_DIR=/nonexistent-vault uv run --frozen python -m unittest scripts.reason_engine_tests -q` exited 0 with SymPy present, and the SymPy-uninstalled re-run exited 0. Parent-relative counted diff is 93. GitHub checks on this head: the five matrix legs failed. Ubuntu Python 3.11 failed `ledger_integrity_tests` because clean-copy neighbours N01-N04 did not pass. `reason hard gate` and `harness gates fb57089` succeeded.
Not measured: laptop p95, and a green matrix.
