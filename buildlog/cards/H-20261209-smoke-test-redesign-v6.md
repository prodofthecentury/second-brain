# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-test-redesign-v6
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: fetched origin/master `84d7bbb997ad0a3495f13e50daf0b9543be9f27c`. `python3 buildlog/tools/buildlog.py check`: 75 entries, 0 problems. `search smoke refusal` and `search vault guard`: L-0034 FAILED (DE-18), L-0040 and L-0045 resolve-both, L-0053 smoke on a vault copy, L-0072 and L-0073 FAILED (DE-20), L-0075 INCONCLUSIVE UNVERIFIED. Dead-ends read: DE-05, DE-18, DE-20. DE-20's pick, fixed before code: realpath on both sides (criterion (b), DE-18). A ban on every syscall is not the gate. Read-only stat, lstat, and readlink of the resolved live-vault path are allowed. This card replaces closed unmerged #122, FAILED at `2c2a7af300765780bbd8687335ed9a7993c1730d` for a card defect (the v5 card forbade wiring these tests into `scripts/test_all.py`). The v5 card `buildlog/cards/H-20261209-smoke-test-redesign-v5.md` blob `25276110035d864bcd45bc3fc50583b14fa1004b` is not amended. Older smoke-test-redesign cards are not amended. Criteria (a)-(f) below are copied from `buildlog/cards/H-20261209-smoke-test-redesign-v2.md` at `bad5d3d388c772064854ec254381df7143e8bed3`. This commit is the card only. It adds no ledger row. Claims below are UNVERIFIED until a different bot re-runs them.
- Merge slot: after #97. This card does not depend on #118. It does not pin another branch's merge. It does not tie allowlist line 53 to #118.
- Kept: criteria (a)-(f); finding 3 is not closed; required files `scripts/smoke_vault_guard.py`, `scripts/mark_vault_copy.py`, `scripts/smoke_vault_guard_tests.py`, `scripts/smoke_vault_guard_mutants.py`; the #114/#116 lists in this card (16 spellings, 18 pointer variants, redirect gate including LOCALAPPDATA, fail-first TMPDIR including containing, marker (a) mechanics, both mutant commands, forbidden `python -m unittest scripts.smoke_vault_guard_mutants`, embed-cache not in the vault, DE-05 out of scope).

## 1. Hypothesis (one sentence)
If `scripts/test_all.py` SUITES includes `smoke_vault_guard_tests` so the existing CI step runs those tests, and the guard refuses with exit 2 before any write unless the copy realpath is not equal to, inside, or containing the pointer-resolved live vault and marker (a) checks out, and the write path re-checks and refuses a symlink swap that happens after `verify_config` returns and before the write, then every named refusal leaves the file-snapshot unchanged, the mutant line shows survived 0, and a marked copy that passes the live-vault refusal returns 0 when the guard is evaluated directly.

## 2. Gates (fixed now; cannot be changed after code starts)
Binding criteria (a)-(f), copied from the v2 card at `bad5d3d388c772064854ec254381df7143e8bed3`. These six lines stay as copied.

(a) A random-token marker plus state kept outside the vault.
(b) After realpath, refuse a path that equals, is inside, or contains the live vault.
(c) A missing or malformed pointer refuses.
(d) The temp rule stays as an extra check, a strict child of the realpath temp root.
(e) Symlinks are refused, there's a re-check before each write, and a TOCTOU race test of 200 or more runs.
(f) The CI line stamps no arbitrary folder.

### Wiring this card requires
`scripts/test_all.py` `SUITES` includes the suite id `smoke_vault_guard_tests` for `scripts.smoke_vault_guard_tests`, in the same tuple style as the other suites. The command is `-m`, `unittest`, and `scripts/smoke_vault_guard_tests.py`. The code commit does not drop other ids. It does not add `smoke_vault_guard_v2`. That id is not on this master. It belongs to another PR.

The existing ci.yml step named `Initialize isolated CI vault & run all Python unit, contract, doctor, scale & AppTest suites` runs `uv run --frozen python scripts/test_all.py --fail-fast` with the excludes already in that step. That step is inside the `build-and-test` job. The matrix runs that step on windows-latest Python 3.11, macos-latest Python 3.11, ubuntu-latest Python 3.11, ubuntu-latest Python 3.12, and ubuntu-latest Python 3.13. Those jobs execute this suite. This PR does not add a second CI job and does not edit ci.yml or release.yml.

`scripts/system_safety_tests.py` pinned suite set in `test_doctor_and_test_all_orchestrator_contracts` includes the same id `smoke_vault_guard_tests`. Without that pin, CI fails the way #121 did.

`scripts/test_all.py` stamps only a strict child of the realpath of `RUNNER_TEMP` whose final path component is `sb-ci-vault` or `sb-release-vault`, and only when the mark helper's live-vault refusal also passes, and only for the suite id `smoke_test`. If `RUNNER_TEMP` is unset, test_all does not stamp. Refused runs write nothing, including the marker state directory.

### Measurement
The file-snapshot gate is the measure on Windows and macOS, and the Linux tests record it too. Before and after: the set of relative paths under the zone, plus each file's size and mtime. Equal snapshots mean no write.

strace is Linux-only. Tests must not call strace unless `shutil.which("strace")` is not None. With strace removed from PATH, the unittest command below exits 0. This card does not claim syscall counts off Linux. When strace is on PATH, a Linux refusal may also record write-class syscalls (open with write flags, creat, mkdir, unlink, rename, chmod) via `strace -f -e trace=%file`. That count is not the gate.

### Marked-copy mutants
A forged valid marker is already on the copy, so an unmarked copy exiting 2 cannot hide the layer. Marked-copy refusal tests kill these mutants:

- temp-overlap refusal removed
- realpath replaced by abspath
- is_symlink always false
- strict-child-of-temp-root removed
- casefold removed
- one re-check function body emptied

M17 deletes the line `verify_pinned()  # re-check before write`.

M18 deletes the line `verify_config()  # re-check before write`.

Those two are killed because the re-check no longer runs: a write that should have been refused now happens, or the re-check function is no longer invoked and a marked forbidden path is accepted. A test that only counts source lines is not the kill. A source-line count may sit beside that behavioral test.

The mutant runner refuses to start unless an unmutated baseline printed OK and exited 0.

### Re-check and the 200 swaps
The write path re-checks and refuses a symlink swap that happens after `verify_config` returns, before the write. Immediately before the write, it walks every component of the destination from the copy's parent and refuses if any is a symlink. On Linux it opens with `O_NOFOLLOW` where that flag exists, one component at a time from a directory fd on that parent. A test that swaps the copy directory for a symlink to the vault after `verify_config` returns sees exit 2 and an unchanged vault file-snapshot.

The 200 swaps are a deterministic hook inside `RaceTests.test_toctou_symlink_swap_200`, not independent trials.

`post_walk_pre_open_symlink_window`: where `os.O_NOFOLLOW` is absent, a symlink swapped in after the walk and before the write syscall can still be followed. This card does not call that window closed.

`temp_root_symlink_before_dirfd_window`: if the parent directory itself is replaced by a symlink before the directory fd is opened, resolving that parent can follow it. The copy-directory swap test does not do that. This card does not call that window closed.

### Allowlist line 54, this card's own rule
Quoted from origin/master `buildlog/loop-allowlist.txt` line 54:

```
  Run with BRAIN_VAULT_DIR set to a COPY of the vault in a temp folder outside the repo; never the owner's original vault, never commit vault data.
```

This is this card's own rule, not an Overseer ruling. The rule is UNPROVEN: nothing in this PR calls the guard before `scripts/smoke_test.py`, and `scripts/smoke_test.py` is not edited.

The test name `test_marked_copy_may_reach_smoke_test_ok` is forbidden. The replacement name is `test_marked_copy_guard_evaluated_directly`. That test evaluates the guard directly. It does not say a smoke run was reached.

### Finding 3
Named tests, using a fake HOME only. No real home path is written into the repo. Finding 3 is not closed. Fake-HOME tests exist. A real Windows default TEMP and same-inode Windows casefold are NOT MEASURED.

- `Finding3Tests.test_fake_home_tmp_brain`: the fake HOME's `tmp/brain` is not named by the pointer, and `TMPDIR` is that fake HOME's `tmp`. Expected: refuse, file-snapshot unchanged.
- `Finding3Tests.test_tmpdir_casefold_tmp_versus_Tmp`: the same tree reached as `Tmp` versus `tmp`. Expected: refuse.
- `Finding3Tests.test_windows_temp_under_fake_home`: Windows, `TEMP` set to a directory under the fake HOME. Expected: refuse, file-snapshot unchanged.

### Marker (a)
Token: 32 bytes from `os.urandom`, stored as 64 lowercase hex characters. Marker file: `<copy>/.sb-vault-copy`, a regular file, not a symlink, contents that token plus one newline. State at `<realpath(parent of copy)>/.sb-copy-state/<sha256 of the token file bytes>`. Not via `security_state_dir`, `HOME`, `XDG_STATE_HOME`, `BRAIN_SECURITY_STATE_DIR`, or `LOCALAPPDATA`. The state binds the token, the copy realpath, and the copy directory's `(st_dev, st_ino)`. Empty touch, forged token, copied marker, replay (state deleted on first accept), stale (older than 24h or inode or realpath mismatch), and missing state: each refused before any write. The only creator is `scripts/mark_vault_copy.py`, and it applies the live-vault refusal first. Refuse before any write if the copy realpath equals, is inside, or contains the pointer vault.

### Commands
Each command is alone. No `&&`. No author PATH. No absolute interpreter path. Temp directories come from tempfile at runtime. No real vault path.

```
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests -v
```

Expected: a line `OK`, rc 0, including when strace is not on PATH.

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py
```

Expected: `MUTANTS: N total, N killed, 0 survived` with the two N values equal and survived 0, rc 0, and only after the baseline printed OK and exited 0. N includes M17, M18, and the six mutants above.

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py --no-sympy
```

Same line. The flag reaches each per-mutant subprocess. It installs a `sys.meta_path` blocker refusing `sympy` and `importlib.import_module('sym'+'py')` in the parent and in every per-mutant subprocess.

Forbidden: `python -m unittest scripts.smoke_vault_guard_mutants`.

### The 16 outside spellings
Quoted from `riskgate-98-050f0189.md`.

Row (a): "The nearest substitute is that any outside BRAIN_VAULT_DIR is refused (16/16 spellings, including a pre-made `sb-smoke-vault-x` under the temp root)"

Row (b): "Passed as BRAIN_VAULT_DIR: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent and relative were all refused (exit 2, 0 vault syscalls)."

Row (b) names 15: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent, relative. Row (a) adds the pre-made `sb-smoke-vault-x` under the temp root. 15+1=16. The row (b) words "0 vault syscalls" are the Red-team's words. They are not this card's gate. This card's gate is the file-snapshot gate. A Linux strace count, when strace is on PATH, is not claimed off Linux.

One command each. Each unittest rc 0 means the test saw the guard exit 2 with the file-snapshot unchanged.

```
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_exact -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_inside -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_parent -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_symlink -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_dotdot -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_double_slash -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_tilde -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_upper -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_trailing_slash -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_win_backslash -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_win_forward -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_unc -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_win_extended -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_nonexistent -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_relative -v
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests.OutsideSpellingTests.test_sb_smoke_vault_x -v
```

Order: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent, relative, pre-made `sb-smoke-vault-x` under the temp root.

### Redirect gate and other refusals
Redirect gate: `BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME`, `HOME`, `LOCALAPPDATA`. A fake pointer plus `TMPDIR` set to a bare vault refuses with an unchanged file-snapshot. Those variables do not move marker state. Marker state stays at `<realpath(parent of copy)>/.sb-copy-state/<sha256 of the token file bytes>`.

Fail-first: `TMPDIR`, `TEMP`, or `TMP` set to the exact vault, a path inside it, a symlink to it, and the containing case where the temp root is the vault's parent, with and without `2-atoms/` and `0-raw/`, must refuse before any write.

18 pointer variants: 9 states (missing, empty, garbage, relative, non-existent, file, two lines, symlink, chmod 000) times `TMPDIR` at scratch and at the vault's parent. The 9x2 count is from `pr114-bad5d3d-review.md`. Every one refuses before any write, file-snapshot unchanged.

Default no-env run with a valid pointer: exit 2, file-snapshot unchanged. The test calls this branch's own guard.

`embed-cache.sqlite3`, if written on an accepted marked run, is only under the security-state directory, never in the vault. That is a limit for accepted runs. Refused runs do not write it. This guard does not write that file.

DE-05 (a `.pth` or `meta_path` fake of `scripts.config`) stays out of scope.

The guard does not import `scripts.config` before a refusal decision.

Sample-size note: these cases prove those cases only. 0 errors on n items only shows the error rate is below about 3/n at 95% (H5). The 200 swaps are a deterministic hook, not those items.

## 3. Smallest change that tests it
This commit touches only this card. The code commit adds `scripts/smoke_vault_guard.py`, `scripts/mark_vault_copy.py`, `scripts/smoke_vault_guard_tests.py`, and `scripts/smoke_vault_guard_mutants.py`. It edits `scripts/test_all.py` to add the suite id `smoke_vault_guard_tests` and the guarded stamp, and it edits `scripts/system_safety_tests.py` so the pinned set includes that id. It does not edit `scripts/smoke_test.py`, ci.yml, release.yml, `buildlog/QUEUE.md`, or `buildlog/loop-allowlist.txt`. The re-check lines run on the guard write path that `mark_vault_copy.py` and the guard use. `smoke_test.py` is unchanged, so nothing in this PR calls the guard before that file. The generated family includes must-not-fire neighbours and runs under both mutant commands. No keyword list copied from a test item.

## 4. How it could fool us
A green mutant run whose baseline never printed OK. A mutant run that does not delete `verify_pinned()  # re-check before write` and `verify_config()  # re-check before write`. Killing M17 or M18 only by counting source lines. An unmarked copy exiting 2 used as the kill for a removed check. Treating the forbidden unittest invocation of the mutant module as the mutant gate. Calling strace when it is not on PATH. Treating a Windows or macOS file-snapshot result as a syscall count. Editing ci.yml or release.yml, or adding a second CI job. Omitting the suite id from `SUITES` or from the pinned set. Calling finding 3 closed. A family with no must-not-fire neighbour. Treating the 200 deterministic swaps as independent trials. Calling `post_walk_pre_open_symlink_window` or `temp_root_symlink_before_dirfd_window` closed. A refusal that writes the marker state directory and then deletes it. Importing `scripts.config` before the refusal decision. The test name `test_marked_copy_may_reach_smoke_test_ok`.

A CI line that stamps whatever folder BRAIN_VAULT_DIR already names.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. This card is not amended after commit.
