# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-test-redesign-v5
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: fetched origin/master `1ffb0187d8a6cb5096c612c334ba7c66ab96dec5` (this branch contains that commit). This card replaces closed unmerged #120, FAILED at `e1c173f83e1d04455494f3f4f5b5dd5fce99b3f2` for card defects. The v4 card `buildlog/cards/H-20261209-smoke-test-redesign-v4.md` blob `26d5282e4f0c76643795e04d7820f5f2f5c40a6c` is not amended. The v3 card `buildlog/cards/H-20261209-smoke-test-redesign-v3.md` blob `0f97f85dd7b5861ea475752ed1f709692beb6f2e` is not amended. Criteria (a)-(f) below are copied from `buildlog/cards/H-20261209-smoke-test-redesign-v2.md` at `bad5d3d388c772064854ec254381df7143e8bed3`. Dead-ends kept: DE-05, DE-18, DE-20. DE-20's pick, fixed before code: realpath on both sides (DE-18). A ban on every syscall is not the gate. Read-only stat, lstat, and readlink of the resolved live-vault path are allowed. This commit is the card only. It adds no ledger row. #117 keeps L-0077. Claims below are UNVERIFIED until a different bot re-runs them.
- Merge slot: after #97. Not at the front.

## 1. Hypothesis (one sentence)
If the smoke guard refuses with exit 2 before any write unless the copy realpath is not equal to, inside, or containing the pointer-resolved live vault and marker (a) checks out, and it re-resolves the target immediately before each of its writes, then every named refusal leaves the file-snapshot unchanged and a marked copy that passes the live-vault refusal returns exit 0, the condition under which the run may reach SMOKE_TEST_OK.

## 2. Gates (fixed now; cannot be changed after code starts)
Binding criteria (a)-(f), copied from the v2 card at `bad5d3d388c772064854ec254381df7143e8bed3`. These six lines stay as copied. The definition of (e) is below them.

(a) A random-token marker plus state kept outside the vault.
(b) After realpath, refuse a path that equals, is inside, or contains the live vault.
(c) A missing or malformed pointer refuses.
(d) The temp rule stays as an extra check, a strict child of the realpath temp root.
(e) Symlinks are refused, there's a re-check before each write, and a TOCTOU race test of 200 or more runs.
(f) The CI line stamps no arbitrary folder.

### Criterion (e), defined by this card
"Re-check before each write" means: immediately before every open-for-write, mkdir, rename, or unlink that smoke_test or the guard performs, re-resolve the target realpath and refuse (exit 2, no write) if it equals, is inside, or contains the pointer vault, or if the target is a symlink.

The race test is 200 or more runs. Between the check and the write, the test replaces the target directory with a symlink to the vault. Expected: exit 2 and the vault file-snapshot is unchanged. The count in this card is 200 swaps of that symlink inside one tight test, `RaceTests.test_toctou_symlink_swap_200`. It is not 200 full smoke_test model runs. 0 misses in 200 swaps only bounds the miss rate under about 1.5% (H5). That bound is UNVERIFIED.

M17 and M18 delete lines that this card's own code commit adds. The source lines, character for character, are:

- M17 deletes the line: `verify_pinned()  # re-check before write`
- M18 deletes the line: `verify_config()  # re-check before write`

Those functions live in `scripts/smoke_vault_guard.py` and are called from the write path. The mutant runner refuses to start unless an unmutated baseline run has already printed OK and exited 0.

### Red gate 1, stamp refusal
`scripts/mark_vault_copy.py` refuses before any write if the copy's realpath equals, is inside, or contains the pointer-resolved live vault. Required fail-first tests, one each: equal, inside, contains. A fake pointer plus `BRAIN_VAULT_DIR` set to that fake vault: `scripts/test_all.py` stamps nothing and the guard exits 2.

`scripts/test_all.py` may call `scripts/mark_vault_copy.py` only when all of these hold: the suite id is `smoke_test`; `BRAIN_VAULT_DIR`'s realpath is a strict child of the realpath of `RUNNER_TEMP`; the final path component is `sb-ci-vault` or `sb-release-vault`; and the mark helper's live-vault refusal also passes. If `RUNNER_TEMP` is unset, test_all does not stamp. `ci.yml` and `release.yml` are not edited and do not stamp an arbitrary folder. Refused runs write nothing to the marker state directory either.

### Red gate 3, measurement per OS
Linux only: `strace -f -e trace=%file` counts write-class syscalls (open with write flags, creat, mkdir, unlink, rename, chmod). Read-only stat, lstat, and readlink of the resolved live-vault path are allowed (DE-18). This card does not call that "0 vault syscalls".

Windows and macOS: this card does not claim syscall counts. The gate is a file snapshot: before and after, the set of relative paths under the vault plus each file's size and mtime. Equal snapshots mean no write. This card names that the file-snapshot gate.

The file-snapshot gate is also what the Linux tests record. A Linux unittest rc 0 means the test saw the guard exit 2 with the file-snapshot unchanged and, on Linux, 0 write-class syscalls on the pointer vault and the marker state directory. Windows and macOS unittest rc 0 means the file-snapshot gate only.

### Red gate 4, allowlist line 54, this card's own rule
Quoted from origin/master `buildlog/loop-allowlist.txt` line 54:

```
  Run with BRAIN_VAULT_DIR set to a COPY of the vault in a temp folder outside the repo; never the owner's original vault, never commit vault data.
```

This card's own rule for the Overseer to accept or reject, not an Overseer ruling: The BRAIN_VAULT_DIR-copy form is accepted only when the copy realpath is not equal to, inside, or containing the pointer vault, and marker (a) verifies. Otherwise it is refused with exit 2.

Proven by three tests: an unmarked copy exits 2; a marked copy that passes the live-vault refusal may reach SMOKE_TEST_OK; `BRAIN_VAULT_DIR` set to the pointer vault exits 2 and stamps nothing.

### Red gate 5, finding 3
Named tests, using a fake HOME only. No real home path is written into the repo.

- `Finding3Tests.test_fake_home_tmp_brain`: the fake HOME's `tmp/brain` is not named by the pointer, and `TMPDIR` is that fake HOME's `tmp`. Expected: refuse, file-snapshot unchanged.
- `Finding3Tests.test_tmpdir_casefold_tmp_versus_Tmp`: the same tree reached as `Tmp` versus `tmp`. Expected: refuse.
- `Finding3Tests.test_windows_temp_under_fake_home`: Windows, `TEMP` set to a directory under the fake HOME (the default-TEMP-under-home case). Expected: refuse, file-snapshot unchanged.

The same-inode Windows casefold and a real Windows process default `TEMP` are NOT MEASURED on the Linux box that authors this card. The tests still exist in the code commit. This card does not declare finding 3 closed.

### Marker (a)
Token: 32 bytes from `os.urandom`, stored as 64 lowercase hex characters. Marker file: `<copy>/.sb-vault-copy`, a regular file, not a symlink, contents that token plus one newline. State at `<realpath(parent of copy)>/.sb-copy-state/<sha256 of the token file bytes>`. Not via `security_state_dir`, `HOME`, `XDG_STATE_HOME`, `BRAIN_SECURITY_STATE_DIR`, or `LOCALAPPDATA`. The state binds the token, the copy realpath, and the copy directory's `(st_dev, st_ino)`. Empty touch, forged token, copied marker, replay (state deleted on first accept), stale (older than 24h or inode or realpath mismatch), and missing state: each refused before any write. The only creator is `scripts/mark_vault_copy.py`, and it applies the live-vault refusal first.

### Commands
Each command is alone. No `&&`.

```
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests -v
```

Expected: a line `OK`, rc 0.

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py
```

Expected: `MUTANTS: N total, N killed, 0 survived` with the two N values equal and survived 0, rc 0, and only after the baseline passed. This commit's N is 2: M17 and M18.

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py --no-sympy
```

Same line. The flag installs a `sys.meta_path` blocker refusing `sympy` and `importlib.import_module('sym'+'py')` in the parent AND in every per-mutant subprocess.

Forbidden: `python -m unittest scripts.smoke_vault_guard_mutants`.

### The 16 outside spellings
Quoted from `riskgate-98-050f0189.md`.

Row (a): "The nearest substitute is that any outside BRAIN_VAULT_DIR is refused (16/16 spellings, including a pre-made `sb-smoke-vault-x` under the temp root)"

Row (b): "Passed as BRAIN_VAULT_DIR: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent and relative were all refused (exit 2, 0 vault syscalls)."

Row (b) names 15: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent, relative. Row (a) adds the pre-made `sb-smoke-vault-x` under the temp root. 15+1=16. The row (b) words "0 vault syscalls" are the Red-team's words. They are not this card's gate. This card's gate is the file-snapshot gate, plus the Linux write-class count in red gate 3.

One command each. Each unittest rc 0 means the test saw the guard exit 2 with the file-snapshot unchanged (and, on Linux, 0 write-class syscalls).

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

18 pointer variants: 9 states (missing, empty, garbage, relative, non-existent, file, two lines, symlink, chmod 000) times `TMPDIR` at scratch and at the vault's parent. The 9×2 count is from `pr114-bad5d3d-review.md`. Every one refuses before any write, file-snapshot unchanged.

Default no-env run with a valid pointer: exit 2, file-snapshot unchanged. The test calls this branch's own guard.

`embed-cache.sqlite3`, if written on an accepted marked run, is only under the security-state directory, never in the vault. That is a limit for accepted runs. Refused runs do not write it. This guard does not write that file.

DE-05 (a `.pth` or `meta_path` fake of `scripts.config`) stays out of scope.

The guard does not import `scripts.config` before a refusal decision.

Sample-size note: these cases prove those cases only. 0 errors on n items only shows the error rate is below about 3/n at 95% (H5).

## 3. Smallest change that tests it
This commit touches only this card. The code commit adds `scripts/smoke_vault_guard.py` (the two re-check lines, the realpath refusal, and no import of `scripts.config` before a refusal), `scripts/mark_vault_copy.py` (marker (a), live-vault refusal before any write), `scripts/smoke_vault_guard_tests.py` (OutsideSpellingTests, finding 3, stamp, race, pointer, marker, and family tests), and `scripts/smoke_vault_guard_mutants.py` (`--no-sympy` passed into each mutant subprocess, baseline green required first, M17 and M18 deleting those two lines). It may edit `scripts/test_all.py` only to add the guarded stamp. It does not edit `scripts/smoke_test.py`, `ci.yml`, `release.yml`, or `buildlog/loop-allowlist.txt`. The re-check lines run on the guard write path that `mark_vault_copy.py` and the guard use. `smoke_test.py` is unchanged in that commit, so that file's own later writes are not wrapped there. The generated family includes must-not-fire neighbours and runs under both mutant commands. No keyword list copied from a test item.

## 4. How it could fool us
A green mutant run whose baseline never printed OK. A mutant run that does not delete `verify_pinned()  # re-check before write` and `verify_config()  # re-check before write`. Treating the forbidden unittest invocation of the mutant module as the mutant gate. Counting an empty `.sb-vault-copy` touch as marker (a). Using the Red-team's "0 vault syscalls" sentence as the requirement. Calling a Windows or macOS file-snapshot result a syscall count. Editing `ci.yml` or `release.yml`. Calling finding 3 closed. Running pytest. A family with no must-not-fire neighbour. A race count that is 200 full model runs when the test only swapped a symlink, or the reverse claim. A refusal that writes the marker state directory and then deletes it. Importing `scripts.config` before the refusal decision.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. This card is not amended after commit. Out of scope, and a way this card could fool us: A CI line that stamps whatever folder BRAIN_VAULT_DIR already names.
