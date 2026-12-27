# Hypothesis Card: H-20261228-ci-windows-shard-scripts-pr2a-v4 (CI Speed-Up PR 2a — Scripts Only)

- Date: Mon 28 Dec 2026 (NZDT, UTC+13). Author: Brain Test-Acceleration Engineer.
- Status: **PROPOSED ADVISORY DRAFT** (no repo edits, commits, pushes, or official measurements). Supersedes `v1` (`81ddb201`), `v2` (`0b1ee979`), and `v3` (`1911d2e4`, all left untouched) to close **every** finding from Skeptic `ed9f7989` (**B1, B2, B6, B7, B8**), Red-team `b1d0d990` (**HIGH #2, MEDIUM #3, LOW #5**), and Red-team `2abb5f3c` (**HIGH #1, MEDIUM #2, LOW #3/#4/#5**).
- Scope: **Scripts only — zero `.github/workflows/ci.yml` edits**, zero `PINNED_HARNESS_SHA` movement (unblocked while Overseer rules on B3/B4 for PR 2b), zero speed claim on its own. Default CLI behaviour stays identical to `28ecb9de` (the sole default-path change is `ignore_cleanup_errors=True` on `test_all.py`'s doctor `TemporaryDirectory`, which alters behaviour only when Windows directory cleanup raises, covered by the default-path check).
- Pinned base hashes (`origin/master` `28ecb9ded78498cb4d91c9a38aae986bc03c1002` + merged CI PR 1 `f05fb88e572319844c7f7f788e86e1656f3ff568`; Builder matches by symbol/text because line anchors shift `+1` after PR 1 — Red-team LOW #3):
  - `scripts/test_all.py`: `28ecb9de` `caf8e98bf69dcfd2d50848de133800dfa317c40a0d56c00582031344d19e4866` (494L, 51 `SUITES`, doctor temp dir `:420`, count check `:454`); merged PR 1 `f05fb88e` `0de7876f71f7...` (495L, **52** `SUITES`, doctor `:421`, count check `:455`; CI excludes 3 -> **49**, excluding `0b` + `wiring` -> **47**).
  - `scripts/note_origin_0b_tests.py`: `a21e237ffb799619825f656a411cd78e7ff5e04344d302af9377ad4d773c6329` (389L; `SELF_SHA256 = "fd8129d5703472cc06a76629b45d0f31fec0158f3d3dc4e2775358b72542d738"`, `HARNESS_SHA256 = "8d41e7e969ff4ab5d9eba72c515053007868b5570fe92897378504ce216d70d0"`, `result.testsRun == 15` `:388`, `N` check `:389`).
  - `scripts/note_origin_wiring_tests.py`: `07b348d7a54ac6fffe463b1c77660ac501acf98113b789776a6bf522ab6f2690` (233L, **11** test methods `test_w01`..`test_w11`, `test_w10` `:217-231`, `unittest.main()` `:233`).
  - `scripts/system_safety_tests.py`: `28ecb9de` `3e76d2b2003023e83b2522d885871188603d25f587ce96484d52eda2e5385a42` (2925L, `expected_suites :2554-2607`); `f05fb88e` `ea0bb19e1382...` (2926L, ends `:2608`).
- Decoupling note: `test_all.py --jobs 3` (subprocess-only suite workers, default `--jobs 1` with no timeout killing clean unsharded runs, and per-suite timeout `>= 3600s` when `--jobs > 1` so unsharded `note_origin_wiring_tests` at ~2,170–2,291s is never killed — Red-team `b1d0d990` LOW #5) stays cleanly decoupled in Overseer-GO `ci-parallel-test-runner-v3` (`88e8d001` / standalone `PR 2a-2`) so PR 2a stays comfortably `<= 285` counted lines.

## 1. `scripts/note_origin_0b_tests.py` — Work-Item Sharding, `testsRun == 15` Rule & Subprocess Workers (Closes B6, Red-team HIGH #1 & LOW #5)
- **CLI & defaults:** opt-in `--shard K/N` (1-indexed, default `1/1`) and `--workers W` (`NOTE_ORIGIN_0B_WORKERS`, default `1`, `auto` = `min(4, max(1, os.cpu_count() or 1))`, hard-capped at `os.cpu_count()`).
- **Exact canonical work-item catalogue derived directly from source tables (every `N` counter unit accounted for):**
  1. **70 `CASES` executions** (`68` unique `CASES` IDs, with `C14` and `C15` explicitly tagged as `(test_4, C14)`, `(test_4, C15)` and `(test_6, C14)`, `(test_6, C15)` so all 70 executions are preserved) — contributes `cases += 1` each (`70`).
  2. **26 `guard_cases` items** from `guard_cases()` (`test_8`: 9 `TMPDIR`/`TEMP`/`TMP` grid + 17 named cases) — contributes `cases += 1` each (`70 + 26 = 96` `cases`, matching `:389` exactly).
  3. **16 `(tid, mode)` `WRONG` pairs** (`sorted(WRONG) x sorted(PRE)`) — contributes `wrong += 1` each (`16`).
  4. **13 `guard_mutants`** (`12 GUARD + P1`, `test_9`) — contributes `guard += 1` each (`13`).
  5. **6 `HMUT` items** (`test_12`) — contributes `hcheck += 1` each (`6`).
  6. **8 `fixture_runs`** (`test_13`) — contributes `hfix += 1` each (`8`).
  7. **1 `harness_guard_sweep`** (`test_11`, normal + `winsim`) — contributes `hguard = 26`, `hmutants = 12`.
  8. **1 `pin_layout`** (`test_1`) + **1 `harness_pins`** (`test_10`) + **1 `spy_and_backstop`** (`test_14` + `test_15`, kept together so `"S-COMPUTED"` is never split or double-counted).
- **`result.testsRun == 15` (`:388`) & independent unsharded recount (Closes Red-team `2abb5f3c` HIGH #1):**
  - **Default unsharded path (`1/1`, `W=1`):** runs the existing `unittest` runner unchanged and keeps BOTH existing exit gates at `:388-389`: `result.testsRun == 15` **and** `N == FULL_N` (`{"cases": 96, "wrong": 16, "guard": 13, "hguard": 26, "hmutants": 12, "hcheck": 6, "hfix": 8}`).
  - **Sharded / multi-worker path (`N > 1` or `W > 1`):** dispatches work items directly below method level (so `result.testsRun == 15` is replaced by the stricter work-item completeness gate): before partitioning, assert the source-table-derived catalogue sums to fixed `FULL_N` AND maps onto all **15** unittest method groups (`test_1`..`test_15`); partition round-robin `idx % N == K - 1` (fail closed exit 1 on bad `K/N` or empty shard); assert `executed_ids == assigned_ids` (exact-once), `N_actual == E(K, N)`, all `*_survived == 0`, and `0` errors/skips.
  - **Independent recount:** `ci_windows_shard_tests.py` verifies the catalogue against the actual unsharded `note_origin_0b_tests.py` run / source inspection (`testsRun == 15`, 70 `CASES` executions, 26 `guard_cases`, `FULL_N`), so a catalogue omitting an item cannot self-agree.
- **Subprocess-only workers & strict merge (Closes Red-team `2abb5f3c` LOW #5):**
  - Workers are **subprocesses** (`subprocess.run([sys.executable, ...])`, `1800s` per-worker timeout + tree kill), **never threads** (`guard_env2` clears `os.environ` & `tempfile.tempdir = None`; `winsim` patches `os.path.normcase`/`realpath`).
  - Each worker gets its own `TMP/<shard>-<worker_id>` root; repo-root `.note-origin-0b-novault-*` checks (`G4`/`X7`, `tearDownModule :177`) run in a non-overlapping phase or unique per-worker suffix.
  - **Fail-closed worker merge:** require every child worker's real `returncode == 0` AND collect each worker's `executed_item_ids`; assert `Counter(all_executed_ids) == Counter(assigned_ids)` (every assigned item executed **exact-once** — zero omissions, zero duplicates) before checking merged counters `== E(K, N)`. A worker printing matching JSON counters with non-zero exit code, or omitting/duplicating any item, fails the shard.
- **Pin hygiene:** recompute `SELF_SHA256` (stated explicitly in PR body); keep `HARNESS_SHA256` (`8d41e7e9...`) unchanged; keep `P1` anchors (`:92-94`) occurring once each (`:374`).

## 2. `scripts/note_origin_wiring_tests.py` — `--shard K/N`, `-m unittest` Behaviour & Unsharded `test_w10` (Closes B7, Red-team MEDIUM #2)
- **Two entry points, both explicitly verified:**
  - **Default via `test_all.py:319` (`python -m unittest scripts.note_origin_wiring_tests`, skipping `__main__`):** unchanged — runs all 11 tests (`Ran 11`) with no shard flags. Passing `--shard K/N` through `-m unittest` **fails closed** (non-zero exit from `unittest`'s CLI parser; never silently ignored).
  - **Direct execution (`python scripts/note_origin_wiring_tests.py [--shard K/N]`):** `__main__` parses and **strips** `--shard K/N` from `sys.argv` **before** `unittest.main()` (`:233`). Default `1/1` runs all 11 tests (`Ran 11`) so `note-origin-mutants.py` `kill()` (`ran == ["11"]`) is 100% preserved.
- Partition the sorted 11 test methods (`test_w01`..`test_w11`) via `idx % N == K - 1`; assert `len(all_methods) == 11` and `executed == assigned` (fail closed on bad `K/N` or empty shard).
- **`test_w10_sympy_off_subprocess` (`:217-231`):** force the inner subprocess to run **unsharded** (pass no `--shard`, clear any shard env var) so it still asserts `Ran 11`, `OK (skipped=2)`, and `skipped == ["test_w09_sympy_on", "test_w10_sympy_off_subprocess"]`.

## 3. Counted-Diff Budget Forecast (`<= 285` lines, Closes B2 & Red-team LOW #4)
- `scripts/note_origin_0b_tests.py`: 95–110 lines (FORECAST)
- `scripts/note_origin_wiring_tests.py`: 25–30 lines (FORECAST)
- `scripts/ci_windows_shard_tests.py`: 105–120 lines (FORECAST)
- `scripts/test_all.py`: **6 lines** (`5L` `SUITES` entry matching `:316-320` + `1L` `ignore_cleanup_errors=True` at doctor temp dir)
- `scripts/system_safety_tests.py`: 1 line (`"ci_windows_shard_tests"` in `expected_suites`)
- **Total PR 2a FORECAST: 232–267 / 285 counted lines** (exact arithmetic sum: 232 min, 267 max).

## 4. Tests, Killer Mutants & H5 Equivalence Gate (Closes B8, Red-team HIGH #1, MEDIUM #2, LOW #5)
- `scripts/ci_windows_shard_tests.py`: **15 tests (`T01`–`T15`)** + **7 killer mutants (`M01`–`M07`, 0 surviving, both SymPy modes)** covering: independent recount against unsharded `0b` (`testsRun == 15`, `70 + 26 = 96`, `FULL_N`); disjoint union bijection for `0b` (`N=1,4,6`) and `wiring` (`N=1,2,3`); `sum_K E(K, N) == FULL_N`; fail-closed bad `K/N`; child `rc != 0` & omitted/duplicate item rejection; subprocess `TMP/<shard>-<w>` + `novault` isolation; `wiring` default `-m unittest` unchanged + `-m unittest --shard` fail-closed + direct `--shard` stripping + unsharded `test_w10`; `test_all.py` default-path parity; and `SELF_SHA256`/`HARNESS_SHA256`/`P1` integrity.
- **H5 Equivalence Bar (Measurer on unseen PR sha):** deterministic bijection proof (`union == full`, `0` duplicates, `sum_K E(K, N) == FULL_N`, `executed == assigned`, all child `rc == 0`) **plus** 3-repeat paired run (`n >= 468` items -> Wilson 95% LB `>= 0.9918 > 0.99` at 100% agreement).
