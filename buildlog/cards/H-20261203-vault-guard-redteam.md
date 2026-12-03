# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-vault-guard-redteam
- Author bot: Cursor cloud agent
- Area: security
- Prior attempts checked: `buildlog.py check` at 6bed9320 was 67 entries, 0 problems (same session as H-20261203-smoke-temp-vault-guard, commit 786641d). This card supersedes that card's caller-set allow rule where they differ. Dead-ends: DE-04 (family plus must-not-fire), DE-17, DE-18 (realpath the caller-set path; do not stat the pointer target). Search hits unchanged: L-0034, L-0045 (measure_laptop only), L-0053 and later smoke runs (do not re-cite).

## 1. Hypothesis (one sentence)
If both scripts hit one helper before any import that loads `scripts.config`, smoke_test exits when `BRAIN_VAULT_DIR` is unset, speed_benchmark substitutes a fresh empty temp dir, and a caller-set path is refused when its realpath equals, sits inside, or contains the live vault, the installed default, the repo, or the main checkout's `brain/`, then neither script can resolve the owner's vault and a prefix sibling still runs.

## 2. Gates (fixed now; the red-team conditions; cannot be loosened after code starts)
- Hard gates (any failure = FAILED):
  - (a) The guard is the first `scripts` use. A sentinel pointer at a decoy gets zero `stat`/`open`/`listdir` of that decoy (audit hook). The helper may read the pointer file's text and must not import `scripts.config` or touch the target.
  - (b) speed_benchmark, only when `BRAIN_VAULT_DIR` is unset or blank, sets it to the real path from `tempfile.mkdtemp()`, checks the directory is empty and not a symlink or junction, and deletes it on exit. The `VAULT_GUARD: auto_temp_vault` token goes to stderr with no path so stdout stays pure JSON. That is a deliberate deviation from printing the token on stdout.
  - (c) A caller-set path is compared with `realpath` + `normcase` and refused when it equals, is inside, or contains the pointer target, the installed default, the repo root, or the main checkout `brain/` (`git rev-parse --git-common-dir`, else the `.git` gitdir file). Must-not-fire: `vault2` beside `vault`, and an unrelated temp dir. smoke_test still refuses unset, and still refuses a caller-set path that is not strictly inside the system temp dir (`not_temp`).
  - (d) smoke_test refusals print `VAULT_GUARD: refused <reason-code>` on stdout with no path. speed_benchmark refusals and its auto token use stderr, same words, no path. Codes include `unset`, `not_temp`, `symlink`, `equals_live_vault`, `inside_live_vault`, `contains_live_vault`, `installed_default`, `repo_root`, `main_brain`, `auto_temp`, `config_already_imported`.
  - Both SymPy modes, plus the subprocess proofs. No QUEUE, allowlist, harness, gate, scorer, pin, or sealed-data edit.
- Measure: `python3 -m unittest scripts.smoke_vault_guard_tests -v`. Dataset hash: NONE (temp dirs only).
- Sample-size note: the constructed cases only. Not a rate.

## 3. Smallest change that tests it
Shared `scripts/smoke_vault_guard.py`, preambles in `scripts/smoke_test.py` and `scripts/speed_benchmark.py`, the family tests, this card, one ledger entry. No `.github/` edit. speed_benchmark is the second PR.

## 4. How it could fool us
Statting the decoy while reading the pointer. `startswith` treating `vault2` as inside `vault`. realpath of `/tmp` on macOS failing a leaf check. Printing the temp path in the token. A worktree test that never leaves the main checkout.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
