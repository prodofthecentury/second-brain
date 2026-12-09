# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-unmarked-and-equal-vault
- Hypothesis name: H-unmarked-and-equal-vault
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search smoke vault` on master 7341630b28bb5f15a28b1207dfef675a1165a3ec (#134). Cites card 1, H-smoke-vault-guard-limits (`buildlog/cards/H-20261209-smoke-vault-guard-limits.md`). Dead-ends checked: DE-18, DE-20, DE-23, DE-24. L-0072 and L-0073 FAILED (DE-20). L-0080 (#122, 2c2a7af3) added guard code (`scripts/smoke_vault_guard.py` and the tests beside it). Card 1 says L-0080 through L-0083 are card-only. That is false for L-0080. Card 1 is not amended. This card says the correction. Card 1 section 1 overstates what a limits card itself refuses. Section 4 of card 1 already caveats that. Card 1 is not amended.

## 1. Hypothesis (one sentence)
If both the vault path and the pointer path are resolved through symlinks and junctions before compare, then an unmarked vault is refused and a vault whose resolved path is the pointer vault is refused, including when a symlinked ancestor hides that equality.

## 2. Gates (fixed now; cannot be changed after code starts)
- Threat: a smoke run can write into the pointer vault. The race (a temp symlink swapped after the check) and a meta_path hook that skips the guard are named in card 1. They are not closed here.
- This card picks only the DE-18 realpath gate. Zero-touch is not a gate. There is no temp pin and no CI-name allow in this bet.
- Two refusals only: an unmarked vault, and a vault whose resolved path is the pointer vault. A marked directory that resolves somewhere else is a must-not-fire neighbour of these two rules.
- This module is not installed into `scripts/smoke_test.py`. This card does not claim a smoke run is protected.
- Mutant command, repo root, no result recorded in this card: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.smoke_vault_guard_tests`. It will be run at the code sha before any result is recorded. The result goes in the pull-request body, not in this file. This command is not a `test_all` suite in this bet, so CI does not run it yet.
- Measure: the command above, after the code exists. Fake worlds only. No live vault.
- Sample-size note: the generated family is a handful of spellings, not a rate.

## 3. Smallest change that tests it
`scripts/smoke_vault_guard.py` and `scripts/smoke_vault_guard_tests.py`. The family is generated in the test (exact, trailing separator, dotted, symlink, symlinked ancestor) plus must-not-fire neighbours (a marked sibling, a marked prefix neighbour, and a marked child). It runs in both SymPy modes the way `scripts/measure_laptop_guard_tests.py` does: once with SymPy imports recorded, once with SymPy blocked, and the outcomes match. The guard module imports no SymPy. No keyword list and no sealed-corpus strings. Aim under 300 added lines. Tests count toward that cap.

## 4. How it could fool us
- An unmarked check that also refuses the marked pointer vault, so deleting the equal check still looks refused. The equal case is marked, so only the equal rule refuses it.
- Comparing unresolved paths, so a symlinked ancestor still looks different (DE-18).
- Calling the race or the meta_path hook closed because card 1 names them.
- Recording this command's result in the card before the run (DE-23).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
