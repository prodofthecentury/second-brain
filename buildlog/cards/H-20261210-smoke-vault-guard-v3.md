# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261210-smoke-vault-guard-v3
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on origin/master `6b86aabb25852b7d9bdf65792a3aba67e8f4eb1a` (84 entries, 0 problems). `search smoke vault guard` and `search pointer refusal` hit L-0072, L-0073, L-0080, L-0081, L-0082, L-0083 and L-0034. Dead-ends: DE-18, DE-20. This card replaces closed PR #121 (FAILED at 619ca19a, Overseer review pr121-619ca19-review.md blob 8d017339, repro 08d28baa). Those two review files were not in this checkout or on GitHub. The gates below are the owner's required gaps and the round-1/round-2 items named in the task. DE-20: one gate, chosen before code. The gate is an unchanged file snapshot (0 new or changed paths) under each named fake vault. Realpath decides whether a path is inside that vault. A strace zero-touch proof is not a gate. A post-check race and a meta_path bypass are known limits, not this gate. `buildlog/loop-allowlist.txt` and `buildlog/QUEUE.md` are not edited.

## 1. Hypothesis (one sentence)
If `scripts/smoke_test.py` refuses before any vault write when a pointer file at any candidate location exists but is bad, or when `TMPDIR`/`TEMP`/`TMP` realpaths onto the pointer vault (the root or any subdirectory, including a spelling that only looks outside), and the guard tests plus `scripts/test_all.py` put scratch outside that vault by the same realpath rule, then faked-HOME, XDG-elsewhere, redirected-custom-dir, and `TMPDIR=<vault>/notes` each leave 0 new or changed paths in the fake vault.

## 2. Gates (fixed now; cannot be changed after this card is committed)
- Hard: faked-HOME, XDG-elsewhere, and redirected-custom-dir each exit 2 with 0 snapshot writes. Measure each route on its own. Name anything still written. Pass is 0 on each route, including when `BRAIN_VAULT_DIR` realpaths to the same vault.
- Hard: `TMPDIR`, `TEMP`, or `TMP` at the vault root or any subdirectory (including `<vault>/notes`), and a path whose spelling is outside but whose realpath is inside, exit 2 with 0 snapshot writes. The guard suite and `python3 scripts/test_all.py --only smoke_vault_guard_v3` also write 0 paths into that vault.
- Hard: a pointer that exists but is malformed, a symlink (including a dangling symlink), unreadable, or not a directory fails closed (exit 2, 0 writes) at every candidate location, not only `BRAIN_SECURITY_STATE_DIR`. The check uses `os.path.lexists`. A missing pointer is a different case and is measured, not folded into this gate.
- Hard: `BRAIN_VAULT_DIR` realpath equal to the pointer vault, with the temp dir on that vault, is closed (exit 2, 0 writes). It is not left open.
- Hard: the mutants named in the test module are re-run and killed. The baseline asserts the exact test count measured on this suite, not `>0`. `LOCALAPPDATA` has its own function; deleting that branch fails its test. Fixture lines only: bare `test_all.py` and `SMOKE_~1.PY` count as invoking smoke_test; `test_all_extra.py` and `mytest_all.py` do not. `U+3164` and `nil` are refused as temp names when they resolve onto the pointer vault. `BRAIN_VAULT_DIR` is realpath'd.
- Hard: generated families with must-not-fire neighbours, both SymPy modes. No keyword list copied from a corpus. No hard-coded `/tmp`. Temp dirs come from `tempfile` and are removed in `finally`. Fake worlds only. Every vault-pointing env var is overridden inside the fake world.
- Not a gate: strace zero-touch, the live vault, macOS case-folding, a post-check race, a meta_path bypass.
- Ledger row is INCONCLUSIVE / UNVERIFIED. The id `buildlog.py` assigns is provisional (this PR sits after #97 and before #125; #97 already carries provisional L-0085 and L-0086). Do not renumber.
- CI 12/12 on the final head, including macOS. A macOS job cancelled because the runner was not acquired is reported and not retriggered by an empty commit.

## 3. Smallest change that tests it
Commit 1 is this card alone. Later commits add `scripts/smoke_vault_guard_v3.py` and `scripts/smoke_vault_guard_v3_tests.py`, call the guard from `scripts/smoke_test.py` before `scripts.config` is imported and again at the start of `main()`, and register the suite in `scripts/test_all.py` and the expected suite set. No allowlist edit. No QUEUE edit.

## 4. How it could fool us
Scratch created in the parent of `<vault>/notes` and counted as outside. `lexists` replaced by `exists` while every symlink test has a live target. A rejected-pointer check that only reads `BRAIN_SECURITY_STATE_DIR` while tests plant the bad file only there. Copying PR #121's write counts instead of measuring this head. Editing the allowlist. Treating a missing pointer as the same case as a bad pointer.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not edit this card after commit 1.
