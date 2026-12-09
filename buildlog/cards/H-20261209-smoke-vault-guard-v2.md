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
