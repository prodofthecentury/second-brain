# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-resolved-vault-guard
- Author bot: Cursor cloud agent (parallel helper; new card after FAILED PR #66)
- Area: security
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on origin/master: 69 entries, 0 problems. Search `vault-copy` / `live-vault` / `smoke_test`: L-0034 FAILED (unresolved compare), L-0040/L-0045 WORKED (resolve both sides for measure_laptop), L-0053/L-0057/L-0062 smoke copy runs, Q-023/Q-024 BLOCKED until smoke_test refuses unless resolved BRAIN_DIR is the temp copy. Dead-ends: DE-04 (family + must-not-fire), DE-17 (live-vault default), DE-18 (must resolve both sides). Open PR #48 is loop_command_gate for the distiller + QUEUE/allowlist; not redone here. Closed PR #66 lexical smoke guard FAILED (gate narrowed after code; weak strace); this card fixes resolve-both from the start and drops the strace gate.

## 1. Hypothesis (one sentence)
If `scripts/smoke_test.py` runs a pre-config guard that refuses when `BRAIN_VAULT_DIR` is unset/empty, not a directory after resolve, not strictly inside one accepted temp root, or overlaps any resolved live-vault candidate (pointer text, installed defaults, repo `brain/`), then accidental live-vault smoke runs exit 2 before `scripts.config` binds `BRAIN_DIR`, while a fresh temp-dir copy still proceeds.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Resolve both sides with `Path.expanduser().resolve(strict=False)` then casefold/normpath (same shape as measure_laptop `path_key`). Refuse unset/empty. Refuse non-directory after resolve. Refuse equal / inside / contains any live candidate. Symlinked ancestor of a live vault must refuse (DE-18).
  - Accepted temp roots: resolved `tempfile.gettempdir()`, plus absolute existing dirs from `RUNNER_TEMP`, `TMPDIR`, `TEMP`, `TMP` when each root does not overlap any live candidate, the repo, or home. Refuse `/` as a temp root. The vault must be strictly inside at least one accepted root.
  - Live candidates without importing `scripts.config`: readable `vault-path.txt` under `BRAIN_SECURITY_STATE_DIR` / XDG or LOCALAPPDATA defaults, plus installed default vault dirs, plus repo `brain/`. Reading the pointer and resolving its path is an intentional read-only identity check; this PR does not claim zero filesystem touch of the live path.
  - Must-not-fire neighbours: prefix-named sibling of the live dir (`vault` vs `vault-copy`), trailing slash / `..` that still resolve to the allowed temp copy, and a symlink whose resolve is the allowed temp copy.
  - Subprocess: with `BRAIN_VAULT_DIR` unset, `python scripts/smoke_test.py` exits non-zero and does not import `scripts.config`.
  - Family tests run in both SymPy modes (natural and forced off). No QUEUE.md, loop-allowlist, harness, scorer, gate, pin, sealed-data, or live-vault edit. Do not add a new `test_all` suite id (frozen set); load tests via `measure_laptop_guard_tests` re-export.
- Measure: `python3 -m unittest scripts.smoke_vault_guard_tests` then `python3 -m unittest scripts.measure_laptop_guard_tests` (loads the re-export). Dataset hash: NONE (constructed temp dirs only).
- Sample-size note: one generated family of constructed paths. Shows those cases only; not a rate.

## 3. Smallest change that tests it
`scripts/smoke_vault_guard.py`, `scripts/smoke_vault_guard_tests.py`, smoke_test pre-config call sites, one re-export line in `scripts/measure_laptop_guard_tests.py`, this card, one ledger entry. Aim under 300 changed lines.

## 4. How it could fool us
- Lexical/`startswith` compare that misses a symlink or junction (DE-18).
- Importing `scripts.config` inside the guard, which binds `BRAIN_DIR` before the refuse.
- Treating a temp root of `/` or home as allowed.
- Claiming “zero touch” while resolve stats the live path.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
