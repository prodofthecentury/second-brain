# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-smoke-temp-vault-guard
- Author bot: Cursor cloud agent
- Area: security
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` at 6bed9320: 67 entries, 0 problems. `search vault` / `search BRAIN_VAULT_DIR` / `search smoke_test` hit L-0028, L-0029, L-0031, L-0032, L-0034, L-0037, L-0039, L-0040, L-0045, L-0052, L-0053, L-0057, L-0058, L-0062, L-0063, L-0065, L-0066, L-0067. Dead-ends checked: DE-04 (family test plus must-not-fire neighbours), DE-17 (do not run a queue task at the live vault; this card is the code guard, not a queue run), DE-18 (compare realpath on both sides; this is smoke_test, not tools/measure_laptop.py). L-0034's pin condition stays unmet and is not reopened. L-0045 fixed measure_laptop only. L-0053 and later smoke_test entries measured a temp copy; their "do not retry unless smoke_test.py changes" applies to re-citing those runs, not to this guard.

## 1. Hypothesis (one sentence)
If `python scripts/smoke_test.py` resolves the vault the way `resolve_active_brain_dir` does and exits non-zero before importing `scripts.config` unless that realpath is strictly inside `tempfile.gettempdir()`'s realpath and is not equal to or inside the persisted pointer, then an unattended run cannot resolve `BRAIN_DIR` to the owner's vault, and a fresh temp copy still passes the guard.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Allow only when `realpath(resolved BRAIN_DIR)` is strictly inside `realpath(tempfile.gettempdir())` AND, if `read_persisted_vault_dir` would return a path, the resolved realpath is not equal to and not strictly inside that pointer's realpath. Compare with `normcase` (case-insensitive on Windows). A shared string prefix is not containment (`vault` vs `vault-copy`).
  - Refuse: env missing with a pointer; env missing with an installed default (no `pyproject.toml`); env missing in a checkout (repo `brain/`, the old CI allow); path equal to the pointer even inside temp; path inside the pointer; path set to the repo root; symlink whose realpath is the pointer.
  - Must-not-fire (allow): fresh temp copy; sibling prefix inside temp; POSIX case-different distinct paths; a temp directory that contains the pointer as a child (that is not "inside" the pointer). A symlink is judged by realpath, so a symlink to a fresh temp copy is allowed.
  - Subprocess: fake pointer, `BRAIN_VAULT_DIR` unset, exit non-zero before `scripts.config` is imported (`scripts.config` not in `sys.modules`), pointer-vault mtime and listing unchanged, one stderr line, vault path not printed.
  - Same allow/refuse strings in both SymPy modes (natural, and import of `sympy` forced to fail).
  - CI already sets `BRAIN_VAULT_DIR` to `${RUNNER_TEMP}/sb-ci-vault`. This change does not edit `.github/`. A temp root is accepted only when it is an absolute existing directory and is not `/`, a drive root, a home directory, the repo, the main checkout, or the saved vault or an ancestor of it. No QUEUE.md, loop-allowlist, harness, gate, scorer, pin, or sealed-data edit.
- Measure: `python3 -m unittest scripts.smoke_vault_guard_tests -v`. Dataset hash: NONE (temp dirs only).
- Sample-size note: 12 constructed cases. That shows those cases only. It does not estimate a rate of vault incidents.

## 3. Smallest change that tests it
`scripts/smoke_vault_guard.py` (no `scripts.config` import), a preamble call in `scripts/smoke_test.py` before the config import, `scripts/smoke_vault_guard_tests.py`, one `test_all.py` suite line, this card, one ledger entry. No workflow edit. Aim under 300 changed lines. No keyword blocklists.

## 4. How it could fool us
Comparing unresolved paths (DE-18). Importing `scripts.config` before the exit. `startswith` treating `vault2` as inside `vault`. Trusting `RUNNER_TEMP=/` or a home directory as a temp root. A test that writes the real home pointer.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
