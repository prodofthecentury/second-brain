# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-vault-guard-v2
- Author bot: Cursor cloud agent (helper; new card after FAILED PR #95)
- Area: security
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on `cursor/ledger-95-failed-660b` (1fa22ad): 76 entries, 0 problems. `search vault guard`: L-0034 FAILED (DE-18), L-0040/L-0045 (measure_laptop resolve-both + `.sb-vault-copy` marker), L-0072/L-0073 FAILED (#66/#67, DE-20), **L-0076 FAILED (#95, Red-team Risk Gate binding STOP at 03ac110e)**. Dead-ends: DE-04, DE-17, DE-18, DE-20. This card meets L-0076's `do_not_retry_unless` (a)-(f) below. The fix-round budget restarts with this card: at most 2 rounds.

## 0. What failed in #95 (L-0076, Red-team findings at 03ac110e)
1. Live-vault identity (pointer location, installed default) and the accepted temp roots both came from env the run controls (`BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME`, `HOME`, `LOCALAPPDATA`, `TMPDIR`/`TEMP`/`TMP`). Red-team: `env BRAIN_SECURITY_STATE_DIR=/tmp/empty TMPDIR=~/Documents BRAIN_VAULT_DIR=~/Documents/MyVault python scripts/smoke_test.py` exits 0 and writes `MyVault/.sidecar/vector-rebuild.lock`.
2. A symlinked, unreadable (chmod 000) or two-line pointer read as "no pointer" (fail open).
3. No scratch-copy marker: a real `~/tmp/brain` passed with `TMPDIR=~/tmp`; Linux casefold matched `~/Tmp`; Windows default TEMP sits under home.
4. TOCTOU: the guard checked the resolved path, `scripts.config` kept the unresolved symlink.
5. Windows `path_key()` kept `\\?\`, so `\\?\C:\...` spellings passed.

## 1. Hypothesis (one sentence)
If `smoke_test.py` refuses (exit 2, `VAULT_GUARD: refused <code>`, before `scripts.config` is imported) unless `BRAIN_VAULT_DIR` resolves to a directory holding the `.sb-vault-copy` marker that is not equal to, inside or containing any live candidate (computed from the OS account record, not env) or the repo, refuses whenever the pointer location is env-overridden or the pointer exists but is not one regular non-link readable line, and pins the resolved path into `os.environ["BRAIN_VAULT_DIR"]` before import, then findings 1-5 each exit 2 while a marked fresh temp copy still reaches SMOKE_TEST_OK.

## 2. Gates (fixed now; cannot be changed after code starts)
- DE-20 choice: **DE-18 realpath on both sides is the gate. Zero filesystem touch of the live vault is NOT a gate** (resolving and reading the pointer is a read-only identity check).
- **Marker-file requirement:** the vault must contain a `.sb-vault-copy` file (same name and meaning as `tools/measure_laptop.py` `VAULT_COPY_MARKER` and loop-allowlist line 20). No new marker name. No temp-root allow rule; temp env vars play no part.
- Hard gates (any failure = FAILED): one failing-first test per finding, committed and shown FAILING before the guard commit: F1 each override var (`BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME`, `XDG_DATA_HOME`, `HOME`/`USERPROFILE`, `LOCALAPPDATA`) differing from the account value refuses, and the F1 command against a temp fake HOME exits 2 with no `.sidecar` created; F2 symlink / chmod-000 (POSIX, skipped as root) / two-line / NUL pointer refuses; F3 unmarked dir under any temp root refuses; F4 after the guard, `os.environ["BRAIN_VAULT_DIR"]` equals the resolved path and a symlink swap after the check cannot redirect `scripts.config.BRAIN_DIR`; F5 `\\?\` and `\\?\UNC\` spellings key equal to the plain spelling (pure-function test, all OSes). Generated must-not-fire family: marked fresh mkdtemp, marked prefix-sibling (`vault` vs `vault-copy`), trailing slash and `..` spellings, symlink resolving to a marked copy, Linux `~/Tmp` vs `~/tmp` kept distinct. Family runs in both SymPy modes with equal summaries. Casefold on Windows (and macOS, fail-closed side only); exact compare on Linux.
- No QUEUE.md, loop-allowlist, gate, harness pin, scorer, frozen id, sealed data or live-vault edit. No new `test_all` suite id. ≤300 changed lines excluding tests. 0 surviving mutants by a re-runnable command named in the code PR.
- Measure: `python3 -m unittest scripts.smoke_vault_guard_tests -v`; `python3 -m unittest scripts/measure_laptop_guard_tests.py`; `uv run --frozen python scripts/test_all.py`. Dataset: NONE (constructed temp dirs).
- Sample-size note: constructed cases only; proves those paths, not a rate.

## 3. Smallest change that tests it
`scripts/smoke_vault_guard.py` (new), `scripts/smoke_vault_guard_tests.py` (new), the pre-config call in `scripts/smoke_test.py`, one re-export line in `scripts/measure_laptop_guard_tests.py` (#92's content kept), and the CI step below.

## 4. THIS BET REQUIRES ONE CI WORKFLOW CHANGE (for the Overseer and Red-team to rule on)
CI's smoke run (`test_all.py` suite `smoke_test`, inherited env) uses `.github/workflows/ci.yml`, job `build-and-test`, step "Initialize isolated CI vault & run all Python unit, contract, doctor, scale & AppTest suites":
`export BRAIN_VAULT_DIR="${RUNNER_TEMP}/sb-ci-vault"` / `uv run --frozen second-brain install`. With the marker rule that vault is refused, so one line is needed right after the install: `: > "${BRAIN_VAULT_DIR}/.sb-vault-copy"`. `.github/workflows/release.yml` runs the same suites on `${RUNNER_TEMP}/sb-release-vault` and needs the same line, or a release run fails.
**Judgement: this touches the pinned harness, so this card STOPS BEFORE CODE.** `scripts/ci_fingerprint_check.sh` lists `.github/workflows/ci.yml` in `protected` and fails `hard-failure-fingerprint` on any byte change versus `PINNED_HARNESS_SHA` (also `bench/reasoning/README.md` bootstrap step 1). Landing it needs a pin move, a gork-only Risk Gate item, and AGENTS.md forbids builders editing the harness. Unblock options for a ruling: (i) Overseer + Risk Gate approve the ci.yml/release.yml line and gork moves the pin; or (ii) a NEW card where `test_all.py` gives the `smoke_test` suite its own marked throwaway vault via `extra_env`, as it already does for `doctor`, with no workflow edit. Option (ii) is not adopted here because gates are fixed before code.

## 5. How it could fool us / threat model / known limits
Threat model: accidental or env-driven misdirection by the same OS user; not a hostile same-user process (DE-05). Known limits: a marker copied along with a real vault is trusted, as in measure_laptop; an ancestor swap of the resolved real path between check and import (race) is not closed; a `meta_path`/`.pth` import hook can skip the guard. Fooling risks: tests that call the guard but never `smoke_test.py`; an override test that only sets the var to its own default.

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## Update B (Red-team Risk Gate binding STOP on #98 at 04a43420; fix round 1 of 2 for #98)
Sections 0, 5 (threat model) and 6 still stand. Sections 1-4 above are kept as written for the record and are **superseded before any code commit** (code commits so far: 0, so the "fixed before code" rule is not broken). STOP gist: #98 had no guard code; `smoke_test.py` and `ci.yml` were byte-identical to master, so findings 1-5 still got through and a plain `python scripts/smoke_test.py` still wrote `.sidecar` into the vault.

### B1. Dropped
- The `.sb-vault-copy` "marker anywhere" design. A marker no longer lets any path through; a marked path outside the temp root is refused.
- The CI line `: > "${BRAIN_VAULT_DIR}/.sb-vault-copy"` (run locally it would stamp the real vault for good). No ci.yml or release.yml edit is planned. CI's inherited `BRAIN_VAULT_DIR` is dropped for the `smoke_test` suite inside `scripts/test_all.py` (not a protected file), as `doctor` already gets its own env there.
- Section 4's stop-before-code judgement (it only applied to the marker line).

### B2. Hypothesis (one sentence)
If `scripts/smoke_vault_guard.py` is the first import of `smoke_test.py` and (i) refuses (exit 2, stderr `SMOKE_VAULT_GUARD: refused <code>`) when `scripts.config` or any other `scripts.*` vault module is already loaded, or when `BRAIN_VAULT_DIR` is set at all from outside, (ii) otherwise creates the vault itself with `tempfile.mkdtemp(prefix="sb-smoke-vault-")` directly under the resolved temp root (`realpath(tempfile.gettempdir())`, `\\?\` and `\\?\UNC\` stripped, casefold on Windows only), refusing a temp root that is a filesystem root or sits in or under a folder with the vault layout (`2-atoms` or `0-raw`), (iii) pins the real path plus `os.lstat` `st_dev`/`st_ino` and sets `os.environ["BRAIN_VAULT_DIR"]` to the real path, and (iv) re-checks `st_dev`/`st_ino`, the realpath and `scripts.config.BRAIN_DIR` before every smoke step and before removing the vault at exit, then findings 1-5, the parent-folder swap and the import-order bypass each refuse or write nothing outside the fresh temp vault, while a default run still reaches SMOKE_TEST_OK.

### B3. Gates (replace section 2; fixed now, before code)
- DE-20 choice unchanged: DE-18 realpath on both sides is the gate; zero filesystem touch is NOT a gate.
- Hard gates (any failure = FAILED). Each test below is committed and shown FAILING on the pre-guard code (`buildlog/measurements/smoke-vault-guard-v2-2026-12-09-failfirst.txt`) before the guard commit:
  - **F1** `env BRAIN_SECURITY_STATE_DIR=<tmp>/empty TMPDIR=<fake>/Documents BRAIN_VAULT_DIR=<fake>/Documents/MyVault python scripts/smoke_test.py` exits 2; MyVault's file list and bytes are unchanged and it has no `.sidecar`. `<fake>` is a throwaway folder made by the test under `$HOME` (outside the temp root) and deleted afterwards; never a real vault.
  - **Plain run** `python scripts/smoke_test.py` with only `BRAIN_VAULT_DIR=<fake>/MyVault` set exits 2 and writes nothing there.
  - **F2** pointer `vault-path.txt` aimed at `<fake>/MyVault` as one valid line, a symlink, two lines, and chmod 000 (POSIX, skipped as root): importing `scripts.smoke_test` binds `scripts.config.BRAIN_DIR` to a fresh child of the temp root, never MyVault, and MyVault is unchanged.
  - **F3** a non-temp folder WITH `.sb-vault-copy` is refused; `TMPDIR=<fake>/tmp BRAIN_VAULT_DIR=<fake>/tmp/brain` exits 2; an existing marked folder under the temp root passed as `BRAIN_VAULT_DIR` is refused; on Linux `path_key` keeps `~/Tmp` and `~/tmp` apart (pure); a temp root inside a vault-layout folder exits 2 (`TMPDIR=<fake>/MyVault`).
  - **F4** after the guard, `os.environ["BRAIN_VAULT_DIR"]` and `scripts.config.BRAIN_DIR` both equal the realpath even when `TMPDIR` is a symlink; `verify_config` refuses a `BRAIN_DIR` that spells the vault through a symlink.
  - **F5** `\\?\C:\...` and `\\?\UNC\srv\share\...` key equal to the plain spellings; case folds only in Windows mode (pure, all OSes).
  - **Parent swap** after pinning, (a) the vault replaced by a symlink, (b) its parent renamed and a look-alike parent put in its place, (c) its parent replaced by a symlink to a look-alike: each refuses with `pin-mismatch` (symlink cases skipped where symlinks cannot be made).
  - **Import order** `python -c "import scripts.config; import scripts.smoke_test"` exits 2; the guard's import and call are the first import and first statement after the module docstring in `smoke_test.py` (AST check).
  - **Must-not-fire** a default run (no `BRAIN_VAULT_DIR`, private `TMPDIR`) exits 0 with SMOKE_TEST_OK, used a fresh `sb-smoke-vault-*` child of that `TMPDIR`, and leaves nothing behind there (POSIX; on Windows a leftover may stay if a handle is still open).
  - **Generated family** (`generate_smoke_vault_family`, R5): must-fire `outside_marked`, `temp_root_itself`, `root_prefix_sibling` (`<base>/tmp2/v` against root `<base>/tmp`), `symlink_to_outside`, `layout_in_root`, `layout_in_ancestor`; must-not-fire `fresh_child`, `nested_child`, `name_prefix_neighbour` (`sb-smoke-vault-x` next to `sb-smoke-vault-x-copy`), `layout_lookalike` (`2-atoms-old` in the root). Run in natural and SymPy-blocked modes with equal summaries.
- Scope: no QUEUE.md, loop-allowlist, gate, harness pin, scorer, frozen id, sealed data, ci.yml, release.yml or live-vault edit. **New test_all suite id `smoke_vault_guard`** registered the normal way (supersedes "no new test_all suite id"; `system_safety_tests.py` expected-suite set updated to match). ≤300 changed lines excluding tests. 0 surviving mutants by `python3 scripts/smoke_vault_guard_mutants.py` (AST mutants of the guard run against the in-process tests).
- Measure: `uv run --frozen python -m unittest scripts/smoke_vault_guard_tests.py -v`; `uv run --frozen python scripts/test_all.py`; `python3 buildlog/tools/buildlog.py check`. Dataset: NONE (constructed temp dirs).

### B4. Known limits (replace the limits in section 5)
- Closed by this design: parent-folder swap between resolve and use (st_dev/st_ino plus realpath re-check before every step and before cleanup); import-order bypass (guard refuses when any `scripts.*` vault module is already loaded and is the first import of `smoke_test.py`).
- Still open: a swap inside the window between one check and the next write (a race, not a fixed-path bypass); a hostile same-user `meta_path`/`.pth` hook that fakes `scripts.config` itself (DE-05, out of threat model); `TMPDIR` pointed at a non-vault folder of the owner's still gets one new `sb-smoke-vault-*` subfolder there, removed at exit. Existing folders are never used as the vault.

### B5. Note added with the code commit (not a gate change)
- Inode reuse: if the guard's own vault folder is deleted and a new folder is made at the same path, the filesystem may hand out the same `st_ino` (seen on this box), so the pin cannot tell them apart. That only affects a folder that is itself new at the guard's temp path; an existing (owner) folder moved there keeps its own inode and is refused. The realpath re-check still catches any symlink on the path.
- Three redundant checks drafted during coding (direct-child after `check_vault_path`, the stat-follows-lstat compare, the under-root re-check in `verify_pinned`) were removed because no test or mutant could tell them apart from the remaining checks; the mutation runner reports each mutant and exits 0 only with 0 survivors.
