# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-vault-copy-family-residuals
- Author bot: Cursor cloud agent (parallel helper; tests only)
- Area: laptop
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search VaultCopyRefusalFamily` (L-0075, INCONCLUSIVE, this card's parent, PR #92), `search vacuous` (L-0070, unrelated), `search sympy mode family` (L-0006 / DE-04: family tests must run in both SymPy modes). DE-18 and DE-20 read: no guard code changes here, so neither is reopened. No open PR covers these residuals.

## 0. Residuals found by an independent re-run of #92 (L-0075)
1. L-0075's `measured.command` uses `python3 -m pytest ... -k VaultCopyRefusalFamily`. pytest is not in the pinned env, so the recorded command cannot be re-run there. The runnable command is `python -m unittest scripts.measure_laptop_guard_tests.VaultCopyRefusalFamilyTests`.
2. The both-SymPy-modes gate is vacuous: `tools/measure_laptop.py` never imports SymPy, so "natural summary == blocked summary" cannot differ whatever the guard does.
3. Only the `unmarked` must-fire case goes through the real entry point `resolve_vault_copy` (which resolves symlinks first). The other 15 must-fire cases call `refuse_vault_relations` directly, and must-fire cases pass on any `SystemExit`, without checking which rule fired. A mutant `resolve_vault_copy` that never calls `refuse_vault_relations` passes the current family.

## 1. Hypothesis (one sentence)
If the family test (a) proves the guard path is SymPy-free (no SymPy import in the guard module's source, and zero SymPy import attempts while the family runs), so the both-modes requirement is met by construction instead of by an equality that cannot fail, and (b) sends every must-fire case through `resolve_vault_copy` and checks the exact refusal per relation, then mutants that import SymPy in the guard path, bypass `refuse_vault_relations` from the entry point, or mislabel the refusing rule are caught, while the current master code still passes and nothing else in `measure_laptop_guards` regresses.

## 2. Gates (fixed now; cannot be changed after code starts)
- G1 Recorded command: one NEW ledger entry via `buildlog.py add` with `"supersedes": "L-0075"`, `measured.command` = `python -m unittest scripts.measure_laptop_guard_tests.VaultCopyRefusalFamilyTests`, verdict INCONCLUSIVE, claim_status UNVERIFIED. L-0075 and `buildlog/measurements/vault-copy-refusal-family-2026-12-09.txt` are not edited. A new measurement file records that command's output at the code head.
- G2 SymPy gate meaningful: the family test fails if `tools/measure_laptop.py` contains any `import sympy` / `from sympy ...` (any depth) or a `"sympy..."` string constant (dynamic import), and fails if any `sympy` import is attempted while the natural-mode family runs. The natural == blocked comparison stays, documented as trivially true because the path is SymPy-free. Failing first: mutant M1 (`import sympy` inside `refuse_vault_relations`) and M2 (`import sympy` at module top) must each fail the new test; the #92 test on master must pass both (proving the old gate missed them).
- G3 Real entry point: every must-fire case calls `resolve_vault_copy`; each relation asserts the exact `SystemExit` message of the rule expected to fire (test-side oracle, one per relation; nothing added to engine code). Failing first: mutant M3 (`resolve_vault_copy` skips `refuse_vault_relations`) and M4 (inside/contains messages swapped) must fail the new test; the #92 test on master must pass both.
- G4 No regressions: `python -m unittest scripts.measure_laptop_guard_tests -v` and `uv run --frozen python scripts/test_all.py --only measure_laptop_guards` both exit 0; `buildlog.py check` clean; CI green.
- Scope limits: no edits to `tools/measure_laptop.py`, gates, harness, PINNED_HARNESS_SHA, QUEUE, allowlist, ci.yml, sealed data; temp fixtures only, no live vault.
- Measure: the G1 command plus `buildlog/measurements/vault-copy-family-residuals-mutants.py` (copies the two files to a temp tree, applies M1-M4, runs old and new family tests). Dataset hash: NONE (constructed temp paths).
- Sample-size note: 27 constructed cases and 4 mutants prove those cases and mutants only (H5); not a rate.

## 3. Smallest change that tests it
`scripts/measure_laptop_guard_tests.py` family section only (~60 lines), one mutant script, one measurement file, one ledger entry + LEDGER.md. No keyword lists in engine code; the expected messages are a test oracle, compared exactly, not substring rules.

## 4. How it could fool us
- The import recorder hooks `builtins.__import__` but SymPy is reached another way (importlib) -> the AST check also rejects `"sympy"` string constants, and the test checks `sys.modules` gained no `sympy` key.
- SymPy was already imported by an earlier test, so no import attempt is seen -> the recorder logs attempts, not new modules, and the AST check does not depend on runtime state.
- Exact-message oracle drifts if the guard's wording changes -> that is intended: a wording change must be reviewed with the test.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
