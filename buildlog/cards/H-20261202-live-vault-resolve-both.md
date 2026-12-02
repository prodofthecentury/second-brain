# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-live-vault-resolve-both
- Author bot: Cursor cloud agent (follow-up to FAILED PR #14; new branch from 1f10220, does not push to antigravity/laptop-measure)
- Area: laptop
- Prior attempts checked: `buildlog.py search vault` -> L-0028, L-0029, L-0031, L-0032, L-0034; `search guard` -> L-0005, L-0034; `search symlink` -> L-0031 (Q-005 copy wording, different PR; not this guard); `search measure_laptop` -> L-0032, L-0033 FAILED (do not pin at f0c8be35), L-0034 INCONCLUSIVE. `buildlog.py check` at 1f10220: 34 entries, 0 problems. Dead-ends checked: DE-04 (this card ships a family test plus a must-not-fire neighbour), DE-14 (a direct run that prints NO TESTS RAN is a bar that is not enforced), DE-16 (not this change; no rerank, no laptop re-run). L-0034's `do_not_retry_unless` is still unmet for a pin (no Overseer pass, no >=3 laptop re-runs). This card does not pin the script and does not re-run the laptop. It only closes the three defects the Overseer named on 66cada27. L-0034's measured command names `tests/test_measure_laptop_guards.py` via pytest; the file on this head is `scripts/measure_laptop_guard_tests.py`, run as unittest.

## 1. Hypothesis (one sentence)
If both sides of the live-vault comparison resolve symlinks and junctions before the existing case-fold, the import-closure sha256 is recomputed, and `scripts/system_safety_tests.py` loads its own tests when run as a file, then a copy reached through a symlinked folder is refused, a live-vault env path that is a symlink is refused when the copy is the real directory, a sibling marked copy is allowed, the recorded closure hash matches the file bytes, and a direct run reports a non-zero test count.

## 2. Gates (fixed now, copied from the Overseer's review of 66cada27; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Resolve both sides with `realpath` / `Path.resolve(strict=False)` plus the existing case-insensitive normalisation. Refuse when `--vault-copy` is a symlink to the live vault. Refuse when the live-vault env path is a symlink and the copy is the real directory. Allow a genuine sibling copy that has a `.sb-vault-copy` marker.
  - The new unittest lives in `scripts/measure_laptop_guard_tests.py`. Symlink creation skips cleanly where the OS forbids it, and it runs on Linux CI. Tests use temp dirs only. No real vault.
  - Recompute the import-closure sha256. `tools/measure_laptop.py` will no longer be `63b681c4ffe0d80a462300cec55c288a9460a11625c16059b7fbf5dd37d16501`. The allowlist recorded value and `test_import_closure_matches_allowlist` agree.
  - Closure hashing (Overseer note after this card; not a gate change): sha256 of the file bytes after CRLF->LF. It applies only to text (.py) files in the closure, never to binaries. The closure sha is `765afac2c489fd2869a4f6c7837488f8962771052376b2f0f9c2b04e80a4394d`.
  - `python3 scripts/system_safety_tests.py` executes its tests and prints a non-zero count (today, at 1f10220: `Ran 0 tests` / `NO TESTS RAN`, exit 5). `scripts/test_all.py` and CI already launch that file via `python -m unittest` and must still execute it. CI on the final head is green.
- Measure: `python3 -m unittest scripts.measure_laptop_guard_tests` and `python3 scripts/system_safety_tests.py`, then `python3 scripts/test_all.py --only system_safety_tests measure_laptop_guards`. Dataset hash: NONE (no vault corpus; temp dirs only).
- Sample-size note: three constructed path cases (two must-refuse, one must-allow). That shows those cases only. It does not estimate a rate of vault incidents.

## 3. Smallest change that tests it
`tools/measure_laptop.py` (path key used by `same_path` / `path_contains`), `scripts/measure_laptop_guard_tests.py` (one family test), the one `tools/measure_laptop.py` line in `buildlog/loop-allowlist.txt`, and the direct-run entry point in `scripts/system_safety_tests.py`. One ledger entry via `buildlog.py add` (no hand-edit), noting L-0034's command path. No gates, frozen ids, harness, ci.yml, scorer, pinned env, PINNED_HARNESS_SHA, tags, or sealed data. Aim under 300 changed lines. No keyword blocklists.

## 4. How it could fool us
- Resolving only `--vault-copy` (already done) while the test stores the live path pre-resolved, so the live-side hole stays open.
- `skipTest` on Linux, where symlink creation must succeed.
- Writing a new hash by hand that `discover_import_closure` does not recompute.
- A direct run that prints a count from an empty module, while `python -m unittest` (what test_all and CI use) is the only path that loads the tests.
- Treating a laptop timing from PR #14 as re-measured. Those numbers stay NOT MEASURED here.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
