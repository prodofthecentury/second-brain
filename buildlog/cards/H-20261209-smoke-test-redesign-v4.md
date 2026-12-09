# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-test-redesign-v4
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: read, not re-run. Base is origin/master `1ffb0187d8a6cb5096c612c334ba7c66ab96dec5`. This card replaces closed #116 (Overseer FAILED, card defect, round 1 of 2, at `6ba2d61ed501461a7b924a26468e979407576a6d`) and closed #114 (Red-team STOP at `bad5d3d388c772064854ec254381df7143e8bed3`). The v3 card `buildlog/cards/H-20261209-smoke-test-redesign-v3.md` blob `0f97f85dd7b5861ea475752ed1f709692beb6f2e` is not amended. The v2 card at `bad5d3d388c772064854ec254381df7143e8bed3` is the source of criteria (a)-(f) below. #98 at `050f01891185f3c6330e1cf34b27d3041ce4e862` is cited only for the mutant-runner limit (that runner mutates `scripts/smoke_vault_guard.py` only). Dead-ends named by those cards and kept here: DE-05, DE-18, DE-20. This commit is the card only. The ledger entry for this replacement PR is not in this commit. This card carries no ledger id.
- Merge slot: after #118. Order position stays where #116 was: after #97.

## 1. Hypothesis (one sentence)
If smoke_test keeps the #118 entry refusal and also requires a forge-proof marker plus realpath containment, then a plain or unmarked smoke_test cannot write `.sidecar/`, `vector-rebuild.lock`, or embed-cache into the vault the pointer names.

## 2. Gates (fixed now; cannot be changed after code starts)
Binding criteria (a)-(f), byte for byte from `buildlog/cards/H-20261209-smoke-test-redesign-v2.md` at `bad5d3d388c772064854ec254381df7143e8bed3`:

(a) A random-token marker plus state kept outside the vault.
(b) After realpath, refuse a path that equals, is inside, or contains the live vault.
(c) A missing or malformed pointer refuses.
(d) The temp rule stays as an extra check, a strict child of the realpath temp root.
(e) Symlinks are refused, there's a re-check before each write, and a TOCTOU race test of 200 or more runs.
(f) The CI line stamps no arbitrary folder.

### #118 lands first
#118 head `98fa722740e2e5ad514fe1edad174b019cbb8617` lands first. Its diff on `scripts/smoke_test.py` adds `plain_default_would_write_pointer_vault`: unset or blank `BRAIN_VAULT_DIR` raises `SystemExit(2)` and writes `VAULT_GUARD: refused plain-default-no-env` before `from scripts.config import` (that import is line 59 on that head). A non-blank `BRAIN_VAULT_DIR` is not that refusal. #118 does not edit allowlist line 53. It adds `scripts/smoke_default_vault_guard_tests.py` and its own card. Later code for this card is written on top of #118 and does not remove that entry refusal. This card does not weaken that check. Allowlist line 53 stays #118's.

### Write-class gate (Overseer #116 red 2), the DE-20 correction
The Red-team wrote, in riskgate-98-050f0189.md row (b), the phrase "0 vault syscalls". That phrase is what the Red-team wrote. It is not this card's requirement. Realpath containment necessarily lstats the vault path, so a write-class ban is the gate, not a ban on every syscall. The gate, stated as the DE-18 pick: 0 write-class syscalls (create, open-for-write, mkdir, unlink, rename, chmod) on the vault and the state dir; read-only stat/lstat/readlink of the pointer-resolved live-vault path allowed (DE-18 pick). No write of any kind before a refusal, including tempfile's writability probe. On every refused run, `embed-cache.sqlite3` is not written. On an accepted marked run, embed-cache may be written only inside the sibling `.sb-copy-state` directory defined under marker (a), never inside the vault and never via `security_state_dir()`.

### The 16 outside spellings
Source, verbatim, riskgate-98-050f0189.md.

(a) row: "The nearest substitute is that any outside BRAIN_VAULT_DIR is refused (16/16 spellings, including a pre-made `sb-smoke-vault-x` under the temp root)"

(b) row: "Passed as BRAIN_VAULT_DIR: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent and relative were all refused (exit 2, 0 vault syscalls)."

Count: row (b) names 15 (exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent, relative). Row (a) adds the pre-made `sb-smoke-vault-x` under the temp root. 15+1=16, matching the source's 16/16. Nothing is added or dropped.

One command per spelling. Each unittest expects rc 0 because the test asserts that the guard itself exits 2 with 0 write-class syscalls (create, open-for-write, mkdir, unlink, rename, chmod) on the vault and the state dir; read-only stat/lstat/readlink of the pointer-resolved live-vault path allowed (DE-18 pick).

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

Mapping, in that order: exact, inside, parent, symlink, `..`, `//`, `~`, UPPER case, trailing `/`, `C:\`, `C:/`, UNC, `\\?\`, non-existent, relative, pre-made `sb-smoke-vault-x` under the temp root.

### Pinned-env commands
pytest is not in the pinned env. The runner is unittest.

```
uv run --frozen python -m unittest scripts.smoke_vault_guard_tests -v
```

Expected: a line `OK`, exit rc 0.

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py
```

This script mutates both `scripts/smoke_vault_guard.py` and `scripts/smoke_test.py`. The 050f018 runner only mutates `scripts/smoke_vault_guard.py`. M17 and M18 are deletions of lines in `scripts/smoke_test.py`. M17 and M18 count as killed only when those `smoke_test.py` deletions fail the tests. SymPy import is allowed on this command. Expected: a line of the form `MUTANTS: N total, N killed, 0 survived` where the two N values are equal and survived is 0, exit rc 0. rc 0 only in that case.

No SymPy-mode selector exists in the repo. This card pre-registers the flag:

```
uv run --frozen python scripts/smoke_vault_guard_mutants.py --no-sympy
```

`--no-sympy` installs a `sys.meta_path` blocker that refuses `sympy` and `importlib.import_module('sym'+'py')` before the modules under test are imported. Same expected `MUTANTS: N total, N killed, 0 survived` line, with the two N values equal and survived 0, exit rc 0.

Forbidden: `python -m unittest scripts.smoke_vault_guard_mutants`. That file has no TestCase and exits 5 with 0 tests on Python 3.12.

The generated family, including must-not-fire neighbours, runs under both commands above. Claims in the ledger entry for this replacement PR stay UNVERIFIED until a different bot re-runs them.

### Marker (a), each clause a pre-registered test
Marker (a) is mandatory for every accepted run, including the five refusals below, before any write. `resolve_vault_copy` accepting an empty `.sb-vault-copy` touch is necessary-path history, not sufficient. Acceptance additionally requires this marker check. The word verified applies only to this marker check.

- Token: 32 bytes from `os.urandom`, stored as 64 lowercase hex characters. An empty file is not a token.
- Marker file: `<copy>/.sb-vault-copy`, a regular file, not a symlink, whose entire contents are that token plus a single trailing newline.
- Outside state path: sibling of the copy, `<realpath(parent of the copy)>/.sb-copy-state/<sha256 hex of the token file bytes>`. Derived only from the copy's parent realpath. The checker and the helper must not call `security_state_dir()` and must not read `BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME`, `HOME`, or `LOCALAPPDATA` to find this state. That is why those redirects cannot move it.
- The helper refuses to write that state if its realpath equals, is inside, or contains the live vault, or is inside the copy.
- State file binds: the token, the realpath of the copy directory, and the `(st_dev, st_ino)` of the copy directory from `os.stat` at mark time.
- Empty touch: file exists but contents are not a 64-hex token with a matching state file. Refuse.
- Forged token: token text with no state file. Refuse.
- Copied marker: same token bytes in a different directory, so realpath or `(st_dev, st_ino)` differs. Refuse.
- Replayed: state file is deleted on the first accepted run (one-use). A second run with the same token has missing state. Refuse.
- Stale: state older than 24 hours from its recorded UTC timestamp, or `(st_dev, st_ino)` or realpath no longer match. Refuse.
- Missing state: no state file. Refuse.
- The one supported way to create a marked copy, so allowlist line 54 can be followed: `uv run --frozen python scripts/mark_vault_copy.py <copy-path>`. It writes the marker file and the sibling state. No other creator is accepted.

### CI path and marker (a)
Fact: `run_suite` does `env = os.environ.copy()` (`scripts/test_all.py:312`). `ci.yml:123` exports `BRAIN_VAULT_DIR="${RUNNER_TEMP}/sb-ci-vault"` and `release.yml:83` exports `BRAIN_VAULT_DIR="${RUNNER_TEMP}/sb-release-vault"` before `uv run --frozen python scripts/test_all.py --fail-fast`. CI `smoke_test` therefore inherits an unmarked `BRAIN_VAULT_DIR`. `passed = returncode == 0` (`scripts/test_all.py:327`). An exit 2 fails the job under `--fail-fast`.

Criterion (f), in-scope fix, and marker (a): those yaml lines keep exporting that same `RUNNER_TEMP` path. They do not stamp an arbitrary folder and they do not point at the live vault. The only file this card allows to change for the positive CI case is `scripts/test_all.py`: when the suite id is `smoke_test` and `BRAIN_VAULT_DIR` is set, `test_all` calls `uv run --frozen python scripts/mark_vault_copy.py` on that directory before it starts `smoke_test`, then runs `smoke_test`. That marks the folder CI already created, which is marker (a). It does not edit `ci.yml` or `release.yml`. It does not edit allowlist line 53.

Required test: `BRAIN_VAULT_DIR` set to an unmarked folder (the CI shape, no marker file) exits 2. The unmarked inherited CI vault makes the guard exit 2. Positive test: after `mark_vault_copy.py` on that same folder, `smoke_test` exits 0 and prints `SMOKE_TEST_OK`.

### Fail-first
Fail-first: TMPDIR, TEMP, or TMP set to the exact vault, a path inside it, a symlink to it, and the containing case where the temp root is the vault's parent, with and without `2-atoms/` and `0-raw/`, must refuse before any write, and this test fails on the pre-guard tree.

Also fail-first the 18 pointer variants. The 9×2 count comes from the ledger draft's description of the 18, and is not the 16 spellings. The 9 states are missing, empty, garbage, relative, non-existent, file, two lines, symlink, chmod 000, each with TMPDIR at scratch and at the vault's parent. Empty and chmod 000 are in that source list.

Also fail-first the named test "pointer present, valid, live vault, clean TMPDIR, no marker": the guard exits 2; 0 write-class syscalls under the vault (no `.sidecar/`, no `vector-rebuild.lock`) and 0 writes of `embed-cache.sqlite3` in the state dir. #118 already exits 2 before `scripts.config` is imported whenever `BRAIN_VAULT_DIR` is unset or blank. This card does not weaken that check. The new test still requires 0 write-class syscalls when a valid pointer names the vault.

Extra pointer variants, also fail-first: whitespace-only, trailing slash, the case variants defined below, a symlinked pointer file, and a pointer whose target is a symlink to the vault.

### Allowlist line 54
Quoted from origin/master `buildlog/loop-allowlist.txt` line 54:

```
  Run with BRAIN_VAULT_DIR set to a COPY of the vault in a temp folder outside the repo; never the owner's original vault, never commit vault data.
```

Interim ruling, verbatim: line 54 exiting 2 is acceptable while #105's replacement is pending. The interim ruling lasts until #118 has merged. Lasting ruling: line 54 is accepted only when marker (a) as defined here is present and verified and the realpath is a copy that is not the live vault; otherwise it refuses. The creation path is `scripts/mark_vault_copy.py`.

### Redirect gate, finding 3, case variants
Redirect gate, together: `BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME`, `HOME`, and `LOCALAPPDATA` (`scripts/config.py:128-130`). Test: a fake pointer plus TMPDIR set to a bare vault refuses with 0 write-class syscalls.

#95 finding 3 is a real home temp such as `~/tmp/brain` not named by the pointer, Linux casefold `~/Tmp`, and Windows default TEMP under home. Finding 3 is closed by mandatory marker (a). An unmarked path is refused. It is not an accepting limit.

Case variants: pointer text that differs only by ASCII case; the Linux casefold pair `~/tmp` and `~/Tmp`; trailing slash is a separate variant, not a case variant.

### Limits
DE-05 (a `.pth` or `meta_path` fake of `scripts.config`) is declared out of scope. It is a declared limit, not a gate this card claims to close.

## 3. Smallest change that tests it
This commit touches only this card. After #118 has merged, the code that tests the hypothesis is written on top of #118 and does not remove the unset-or-blank `BRAIN_VAULT_DIR` exit 2. Files that later code may change: `scripts/smoke_test.py` (keep the #118 refusal), a guard module the smoke test calls, `scripts/mark_vault_copy.py`, `scripts/smoke_vault_guard_tests.py` (including `OutsideSpellingTests` and the fail-first cases), `scripts/smoke_vault_guard_mutants.py` (must mutate both `scripts/smoke_vault_guard.py` and `scripts/smoke_test.py`), and `scripts/test_all.py` only for the marker (a) call before suite id `smoke_test`. `ci.yml`, `release.yml`, and allowlist lines 53 and 54 are not edited. No keyword list copied from a test item. The generated family includes must-not-fire neighbours and is run by both mutant commands in section 2.

## 4. How it could fool us
A green mutant run that never mutates `scripts/smoke_test.py`, so M17 and M18 stay untested. Treating `python -m unittest scripts.smoke_vault_guard_mutants` (exit 5, 0 tests) as the mutant gate. Counting an empty `.sb-vault-copy` touch as marker (a). Making the Red-team's "0 vault syscalls" sentence the requirement, which a realpath lstat would fail. Removing #118's unset-or-blank exit 2. Editing `ci.yml` or `release.yml` so the CI line stamps a different folder. Calling finding 3 an accepting limit. Running pytest, which is not in the pinned env. A family with no must-not-fire neighbour, or only one of the two mutant commands.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. The ledger entry for this replacement PR records that outcome. This card is not amended after commit.
