# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-unmarked-and-equal-vault-openat2-a1a-1-v5
- Hypothesis name: H-unmarked-and-equal-vault-openat2-a1a-1-v5. This is **Part A1a-1**: the name-based import ban and the wheel exclusion. It adds no guard code.
  - Order: A1a-1, then A1a-2 (with A1a-3 if it splits), then A1b, A2 and B. Each part gets its own card, committed alone before code and after the previous part merges.
- Author bot: Brain Builder. Area: harness.
  - Claims are "supported" at most.
  - Probes and numbers I did not re-measure are UNVERIFIED. Sizes are FORECAST.
- Follows card 69bf49c1a6f0048db96a33f218586ddf67744ae8 (STOP upheld; card sha256 f97896046ca1ffe8499fe972b0254b2c6256469e486819fc2becf172b0a5f69e). It is not amended. Earlier cards 111294c8, a41508b8 and 34add828 are not amended either.
- Provenance: v4's first local commit 219485919b92e6d93d08e0be5b00dd5f918933df was amended 9 seconds later into 69bf49c1, one line of T11 text. The Overseer recorded this with no penalty (ruling d9b47f3f, lines 14-17).
- v5 is a single fresh commit from master 6ab91f7e, with no amend, reset or rebase. Its branch reflog is disclosed in the Builder report.
- Inputs. Each hash below was checked, and each report was read in full.
  - Ruling: /workspace/second-brain-specs/ruling-card-vault-a1a-v3-111294c8.md, sha256 1c54b2978d5d082c1f0dced03ca2663653e83328079c3a1d36bfedf8f964bac3. Called "Ruling-B" below.
  - Ruling on v4: /workspace/second-brain-specs/ruling-card-vault-a1a-1-v4-69bf49c1.md, sha256 d9b47f3fadb4260ffabaa3feda40dd4efbca69483061e104ea5f708809d3ad2c. Called "Ruling-C" below.
  - Red-team report on v4: redteam-card-vault-a1a-1-v4-69bf49c1.md, c33b93c60c19fb872640ff9c4a86892e378b8d732ade339d2683a16b7bc69acf. Its evidence file, redteam-card-69bf49c1-repro/SHA256SUMS.txt, is e218692e4c6505566fa3a4a191e327c4d5c155789d98ed1cb2bc083aadd5cba4, 16 of 16 OK.
  - Overseer reproduction: card-111294c8-overseer-repro/SHA256SUMS, f5d9bbcc1507893234ea0a4249658d3c5a3c91a33f3ecf5aae6cce189f9c461b. sha256sum -c gives 17 of 17 OK.
  - Red-team report: redteam-card-vault-a1a-v3-111294c8.md, 1bebde2a4a541e1b0a38bbf26d12d71a4436f0b5f2e55a9db828790f1f0b2d80. Its evidence file, redteam-card-111294c8-repro/SHA256SUMS.txt, is 292fd4b8f6c1360fac9b2e257faf92d4c45f77bfca5d228c62df099f65388ad6, 15 of 15 OK.
  - Still in force:
    - ruling 1ce7c9903be1035f1bf1f244cd79bc8fc1cb2e9670c909d7f6802fa8174e40be ("Ruling-A");
    - split ruling 04d141a3123272026f838df80dc7e979b215abb5ca98243ca025d1e89e09e0e4;
    - A1 ruling 4b5212e7a45d6b2768bf1dc3b6f3e5067ab18c21dca89d6f5062bc775811c89e.
- Prior attempts checked, on 6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0:
  - buildlog check: 93 entries, 0 problems.
  - search "vault guard": L-0034, L-0080, L-0091, L-0092, L-0093.
  - search "meta_path": L-0072, L-0073, L-0082, L-0083, L-0084, L-0090, L-0093.
  - DE-20's evidence names a meta_path bypass. PP-14 is the pattern followed here, and its limit (only code that actually runs is covered) is kept.
  - Re-read AGENTS-READ-FIRST.md, known-dead-ends.md (DE-20, DE-21, DE-23), proven-patterns.md (PP-04, PP-13, PP-14) and PLAN.md. PLAN.md has no vault-guard step, so this is a harness card outside the PLAN steps.
- #136 is unchanged by this card. It must be closed unmerged, with its FAILED row logged, before any PR for this card opens (gork routes this). Only one card PR is open at a time. Do not merge #136 or any of #153 to #174.
- **What this does not do.**
  - **No part of A1 protects the vault.** Until A2 merges, protection is exactly master's.
  - A1a makes no Windows note-save guarantee. T05 lands in A1b.
  - **A1a-1's no-importer claim covers name-based imports only.** No guard file exists yet, so A1a-1 cannot show resistance to path loads or renamed copies. That proof is DEFERRED to A1a-2 (section 4).

## 1. Hypothesis (one sentence)
If T08's fresh child process first proves that its own meta_path blocker is installed, fires and records (a canary shaped like M05), then imports every entry point and every module in scripts/, second_brain/ and tools/ with 0 blocker hits, and a planted M05-shaped import in a second child is recorded, then every name-based route to the guard fails CI by itself. That covers all 6 dead-blocker mutants (D1-D6), M01 to M09 and the 4 wheel/desktop mutants (19 in total), killed against a clean uv --frozen Linux baseline, with TREE-dunder shown equivalent in a fresh process.

## 2. Gates (fixed now; cannot be changed after code starts)
- **Red gates are reported first.** The PR fails if any of these hold:
  - any of the 5 ci.yml build-and-test jobs is red (windows-latest 3.11, macos-latest 3.11, ubuntu-latest 3.11/3.12/3.13, running `uv run --frozen python scripts/test_all.py --fail-fast --exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests`, ci.yml:132-133);
  - more than 300 counted PR lines;
  - any mutant survives;
  - mutants run is not exactly 19;
  - the mutant baseline is not clean;
  - a recorded result stands in for a run (DE-23).
- **T08, the name-based import ban (PP-14), on every OS.**
  - **Child process.** The child runs as `[sys.executable, "-I", child.py]`.
    - -I means the parent's _both() SymPy block, PYTHONPATH and user site are not inherited. The child always imports the real CI environment.
    - HOME, XDG_CONFIG_HOME, LOCALAPPDATA, USERPROFILE and BRAIN_VAULT_DIR all point into a temp dir.
  - **The blocker.**
    - It is installed at sys.meta_path[0] before any repo import.
    - It records every name whose last dotted part is smoke_vault_guard or smoke_vault_guard_mutants. That covers scripts.*, second_brain.scripts.* and the short alias through scripts/__init__.py:46.
    - It then raises its own ImportError subclass.
  - **Self-check, start and end (Ruling-B item 1).**
    - Right after install, the child runs `try: importlib.import_module("scripts.smoke_" + "vault_guard")` / `except ImportError: pass`.
    - It requires all three: exactly one recorded canary hit, the exception being the blocker's own subclass (a natural ModuleNotFoundError fails), and the blocker in position, checked as follows (Ruling-C):
      - "After each canary, the blocker instance is present in sys.meta_path, and its index is lower than the index of every path-based finder (importlib.machinery.PathFinder, and any finder whose find_spec loads from the filesystem). _PackageAliasFinder may come before it."
      - Why: the canary imports scripts, and master's scripts/__init__.py:50-51 inserts _PackageAliasFinder at sys.meta_path[0], so v4's "still at sys.meta_path[0]" failed the clean baseline. _PackageAliasFinder loads nothing from files itself; it re-imports scripts.<name> (line 46), which goes through the blocker.
      - Path-based finders are PathFinder itself, plus any meta_path entry that is not the blocker and is not an instance of scripts._PackageAliasFinder. Nothing else is excused.
    - The same canary runs again after all imports. Canary hits are kept separate from repo hits.
  - **Imports.**
    - Every *.py in scripts/, second_brain/ and tools/, except *_tests.py, *_canary.py, test_all.py, smoke_test.py, _hatch_build.py, __main__.py and the guard's own file names.
    - dashboard/app.py, through runpy.run_path with dashboard/ on sys.path.
    - chat_with_memory.py.
    - This includes the named entry points scripts.notes_store, second_brain.cli, tools.measure_laptop and every run_*.sh target.
  - **Planted M05 in CI (Ruling-B item 2).** T08 runs the child a second time with one extra module from a temp dir: `try: importlib.import_module("scripts.smoke_" + "vault_guard")` / `except ImportError: _G = None`, imported as part of the set. T08 requires that run to report exactly that 1 repo hit and to fail. So every CI run shows that a swallowed, split-string import is caught.
  - **Pass rule for the clean run.**
    - Both canaries pass, with 0 repo hits.
    - A *.py-only backstop scan (never __pycache__) of scripts/, second_brain/, dashboard/, tools/, plugins/ and bench/ finds 0 hits outside the guard's own files, test_all.py and system_safety_tests.py.
    - The child exits through os._exit within 120 s.
    - On Linux x86_64/aarch64 it also needs 0 import errors.
    - On Windows and macOS, import errors that don't come from the blocker are listed and tolerated, because those platforms are NOT MEASURED. The canaries and the planted run still apply there, so a dead blocker fails on every OS (Red-team flag 5).
  - **PP-14 limit.** T08 covers only code that runs at import time. Code inside an uncalled function, and child processes, escape it.
- **T11, TREE-dunder is equivalent (accepted by the Overseer, Ruling-B), on every OS.**
  - A temp tree holds a copy of scripts/__init__.py and a placeholder smoke_vault_guard.py that writes a marker file when it runs.
  - Fresh child A runs `G = getattr(__import__("scripts", fromlist=["x"]), "smoke_vault_" + "guard", None)` and must give G is None with no marker. That shows the expression is inert.
  - Neighbour child B imports the placeholder first and then runs the same expression, and must get the module back. That shows it only returns an import that already happened, and T08 catches that import.
  - Result: of the 7 TREE bypasses, 6 are killed (M02 TREE-split, M03 TREE-escape, M05 TREE-notes-split, M06 TREE-cli, M07 TREE-dashboard, M08 TREE-tools), and TREE-dunder is shown equivalent. M04 (the Overseer's __import__ split) is also killed.
- **T09, wheel exclusion and the desktop model, on every OS.**
  - **Wheel.** In a temp tree, scripts/ holds placeholders smoke_vault_guard.py, smoke_vault_guard_mutants.py and smoke_vault_guard_tests.py, plus the neighbour notes_store.py. T09 runs the real scripts/_hatch_build.py CustomBuildHook.initialize("standard", {}) on that root and lists force_include. The three guard files must be absent and notes_store.py present.
  - **Change.** _EXCLUDED_SCRIPT_NAMES gains "smoke_vault_guard.py" and "smoke_vault_guard_mutants.py"; the tests file is already excluded by its suffix. The desktop/package.json "backend/scripts" filter gains the same two "!" entries.
  - **UNVERIFIED (Overseer packaging.txt).** A real `uv build` with this edit took the wheel from 240 to 238 entries, with the guard and runner gone and notes_store kept. uv builds that wheel from the sdist by default; I did not confirm that.
  - **LIMIT, desktop extraResources (Ruling-B item 5).** T09 applies the package.json filter to the same names with a model of minimatch. A real electron-builder build is NOT MEASURED (electron-builder is not installed on the box). The model covers top-level scripts/ only, and scripts/ has no subfolders today.
  - **LIMIT, sdist (Ruling-B item 4).** The sdist still ships the guard, the runner and the tests file. Overseer measurement: 968 entries before and after. The Red-team counted 967 and the gap was not looked into; UNVERIFIED.
    - It is not excluded because the only switch is [tool.hatch.build.targets.sdist] in pyproject.toml. That file holds the pinned dependency set and counts as an engine surface for the reason-bench checker (reason_bench.py:3508). This card does not touch it.
    - The sdist is a source archive. It already ships every *_tests.py, test_all.py and smoke_test.py, and installs nothing by itself.
    - The Builder's measurement at the final sha lists both the sdist and the wheel from one `uv build`, so the LIMIT is shown, not assumed.
- **Clean baseline (Ruling-B item 3).**
  - The mutant runner must run under `uv run --frozen` on Linux x86_64. Before any mutant, it runs the unmutated suite and requires (3, 0) OK, with a child report of 0 import errors, 0 repo hits and both canaries OK. Otherwise it exits 2 and counts no kills.
  - A kill counts only if the mutated run fails for its expected reason: repo hit, scan hit, canary, planted run or wheel/desktop list. The import-error count must also equal the baseline's.
  - For reference only, the Red-team and Overseer saw 3 to 19 baseline errors in other interpreters (UNVERIFIED by me): SymPy blocked, sb-venv, system Python.
- **Counts are keyed on the runner.**
  - __main__ requires (ran, skipped) = (3, 0) on every OS and exits 0 only on that exact pair (DE-21).
  - The parent suite runs in both SymPy modes through _both(). T08's child runs without the block in both, by design.
- **Mutants.** scripts/smoke_vault_guard_mutants.py uses one throwaway `git worktree add --detach` checkout under the temp dir. It restores files after each mutant, runs both SymPy modes, and removes the checkout. It asserts exactly 19 run, 0 survived, and nothing recorded. A mutant that changes no file is an error.

| Id | Mutant | Killed by (in the CI-run test itself) |
|---|---|---|
| D1 | the blocker never fires (find_spec returns None) | T08 canary (no hit; natural ModuleNotFoundError) |
| D2 | the blocker raises but records nothing | T08 canary (no hit) |
| D3 | the blocker is not installed | T08 canary |
| D4 | the blocker is installed after the repo imports | T08 start canary |
| D5 | after install, the blocker is moved to just after importlib.machinery.PathFinder | T08 start canary (position check) |
| D6 | the blocker is removed from sys.meta_path right after the start canary passes | T08 end canary (presence check); with the guard absent, repo imports then raise a natural error, which the Linux clean-import rule also fails |
| M01 | new scripts/_m.py: `import smoke_vault_guard` | T08 hit, scan |
| M02 | new scripts/_m.py: split-string import_module (TREE-split) | T08 hit |
| M03 | "\x67" escape (TREE-escape) | T08 hit |
| M04 | `__import__("scripts.smoke_vault_" + "guard", fromlist=["x"])` | T08 hit |
| M05 | appended to notes_store.py: swallowed split-string import (TREE-notes-split) | T08 recorded hit; the class is also shown by the planted run in every CI job |
| M06 | appended to second_brain/cli.py: plain import | T08 hit, scan |
| M07 | appended to dashboard/app.py: plain import | T08 hit (run_path), scan |
| M08 | appended to tools/measure_laptop.py: plain import | T08 hit, scan |
| M09 | new plugins/_m.py: plain import, never run | T08 scan |
| M10 | "smoke_vault_guard.py" dropped from _EXCLUDED_SCRIPT_NAMES | T09 wheel |
| M11 | "smoke_vault_guard_mutants.py" dropped from it | T09 wheel |
| M12 | "!smoke_vault_guard.py" dropped from the package.json filter | T09 desktop model |
| M13 | "!smoke_vault_guard_mutants.py" dropped from it | T09 desktop model |

  TREE-dunder is equivalent, not counted, and shown by T11.
- **Wiring, pin and release.**
  - test_all.py gets `("smoke_vault_guard", "...", ("-m", "scripts.smoke_vault_guard_tests"))`, appended last.
  - system_safety_tests.py:2554-2600 is the 45-id test-registry pin, asserted at :2601. It gains `"smoke_vault_guard",` (L-0080 item 1). It is not a harness, gate, frozen-id, scorer or PINNED_HARNESS_SHA pin.
  - Probe, re-measured by me at 08:25 NZDT (UNVERIFIED, box, Python 3.12 uv venv, fake world): master's system_safety_tests ran 74 of 74 OK.
  - **LIMIT: release.yml verify-clean-tree is NOT MEASURED in CI.** It runs only on a tag or a dispatch.
    - A dispatch also runs publish-release, which creates a draft GitHub release. That is the owner's call, and the Builder does not run it.
    - The Builder runs the release.yml:88-89 command, with --json-output, on master and on the final sha in one fake world. Both must fail at reason_bench_tests only ("bwrap: execvp /venv/bin/python", per the Overseer; UNVERIFIED by me), with identical results.
    - It also runs once without --fail-fast, where the only difference allowed is the smoke_vault_guard PASS.
- **Expected per job**:

| Where | Result |
|---|---|
| All 5 ci.yml jobs | Ran 3, skipped 0 |
| release verify, if the owner dispatches it | Ran 3, skipped 0 |
| Builder box run | 19 mutants run, 0 survived (asserted). Mutants do not run in CI; the canaries and the planted run do. |

- **Measure**, on the FINAL sha, fake world only, every number UNVERIFIED:
  - `uv run --frozen python -m scripts.smoke_vault_guard_tests`
  - `uv run --frozen python scripts/smoke_vault_guard_mutants.py`
  - `test_all --only smoke_vault_guard system_safety_tests`
  - the release commands above
  - `uv build` with sdist and wheel listings

## 3. Smallest change and size
- **Files.**
  - scripts/smoke_vault_guard_tests.py (T08, T09, T11 and the child script inline)
  - scripts/smoke_vault_guard_mutants.py
  - test_all.py (4-5 lines)
  - system_safety_tests.py (1 line)
  - _hatch_build.py (2 lines)
  - desktop/package.json (2 lines)
  - There is no guard file, no keyword list and no corpus string.
- **PR FORECAST (counted lines; the cap applies to the PR under DE-20, and this card is also under 300 lines):**

| Part | Lines |
|---|---|
| tests (child, canaries and planted run 65-85; T09 25-35; T11 15-20; header, _both and __main__ 20-25) | 125-165 |
| runner (core, baseline and reason check 60-75; 19 mutants 22-33) | 82-108 |
| wiring | 10 |
| **total** | **217-283** |
  - v4 forecast 215-280, plus 2-3 lines for D5 and D6 in the runner. The position check replaces v4's "[0]" check and adds at most a line or two to the tests; that is inside the tests range above.

  - If the code sha counts over 300, stop and split again. Tests are not cut.
- **Probes, UNVERIFIED** (box, Python 3.12 uv venv, 08:22-08:23 NZDT): 126 modules imported with 0 failures in 1.6 s; dashboard/app.py ran in 1.4 s; 0 blocker hits.
  - The Red-team saw a clean baseline in uv 3.11, 3.12 and 3.13 with SymPy present: 128 imports, 0 errors (UNVERIFIED by me).

## 4. DEFERRED to A1a-2, by name (Ruling-B, A1a-2 direction)
- **Content identity**, landing in A1a-2 before or with the guard file, never after. A1a-2 identifies the guard by content hash, not by name:
  - a runtime spy on builtins.compile (or an "exec" audit hook) hashes the source compiled during T08's imports;
  - a static content-hash scan covers every *.py.
- **It must kill:**
  - all three path loads: spec_from_file_location under another name, SourceFileLoader.load_module, and SourceFileLoader plus exec_module;
  - both renamed copies: by name (scripts.guard_copy) and by path (helper_util.py);
  - the split-string child-process import.
- **Stated limits:** .pyc-only loads, and edited copies.
- **Not acceptable:** a check on sys.modules __file__ alone, because spec_from_file_location does not register the module.
- **A1a-2 also carries** the contract fixed in card 111294c8 section 3:
  - the guard rules;
  - nothing raises (unencodable path, a real EMFILE, an fstat error on a fake fd 0 with stdin closed);
  - the fd-leak fix (no lowest-free-fd rule; fds 0-2 noted before the call; a non-directory fd is never closed; a directory fd is always closed), with T10 thread churn and the racy-L regression mutant;
  - the T06 cases;
  - O-R4 killed by T01, T03, T07 and T10, not T06.
  - If its forecast is over 300, it splits into A1a-2 and A1a-3 before code.

## 5. Split conditions (split ruling 04d141a3, Ruling-A, Ruling-B)
- **Order:** A1a-1, A1a-2 (A1a-3), A1b, A2, B.
- **A1a stays unwired**, shown by T08 with its canaries and M02/M05. That check is name-based until A1a-2 adds the content check.
- **A1b merges before A2 and before any wiring.**
- **No Windows guarantee in A1a.** T05 lands in A1b before any wiring.
- **Moved to A1b, by name:**
  1. the mark rule: openat2(root, "disposable-copy.mark", O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_NOCTTY|O_CLOEXEC, 0), then fstat S_ISREG, then one read of up to 17 bytes that must equal b"disposable-copy\n", otherwise "unmarked";
  2. mark errors never raise;
  3. O_NOCTTY on the mark open, with a flags spy;
  4. T02, the mark family;
  5. the mark fake-success test;
  6. T05, the PP-14 note-save proof on every OS;
  7. the 9 mark mutants.
- **For A2** (unchanged):
  - X5 as the rule, with the 18 scenarios as tests;
  - one-level-climb and chain-clause mutants;
  - the named over-refusal (a copy on another mount of the vault's filesystem);
  - a required pointer argument, with a TypeError-or-refusal test;
  - ENOENT on the copy is "unreadable";
  - NO_XDEV on the mark open.

## 6. How it could fool us, and kill condition
- Ways it could fool us:
  - The name-based ban is beaten by path loads and copies once a guard file exists. That is why A1a-1 claims names only, and why A1a-2 must land the content check.
  - Windows and macOS tolerate non-blocker import errors.
  - The desktop list is a model.
  - The sdist ships the files (LIMIT).
  - release verify is NOT MEASURED.
- Kill condition: log FAILED and stop if, after 2 fix rounds, any of these still hold: a ci.yml job is red, a mutant survives, the run count is not 19, the baseline is unclean, or the size is over 300. A ledger entry is added either way. The Builder never merges.
