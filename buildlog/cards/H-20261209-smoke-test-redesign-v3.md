# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-test-redesign-v3
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: in this worktree of origin/master `ec4cacf931dd0089a9432f890d8465328a6bb8c8`, `python3 buildlog/tools/buildlog.py check` printed `76 entries, 0 problems`. `search vault guard` and `search smoke refusal`: L-0034 FAILED (DE-18), L-0040/L-0045 resolve-both, L-0053 smoke on a vault copy, L-0072/L-0073 FAILED (DE-20), L-0075 `VaultCopyRefusalFamilyTests` INCONCLUSIVE UNVERIFIED. Dead-ends read: DE-04, DE-05, DE-17, DE-18, DE-20. This card replaces closed #114. PR #114 stays closed. The v2 card `buildlog/cards/H-20261209-smoke-test-redesign-v2.md` at commit `bad5d3d388c772064854ec254381df7143e8bed3` (blob `833e1b59d9bb55d2e44639dd74ce353a0dad4c2e`) is not amended. Read only to cite what #114 replaced, at `050f01891185f3c6330e1cf34b27d3041ce4e862`: `buildlog/cards/H-20261209-smoke-vault-guard-v2.md` and `buildlog/cards/H-20261209-smoke-vault-guard-v2-update-b.md`. Those files are not edited. PR #98 is not reopened. `cursor/smoke-test-redesign-660b` at `e407e582` is a different card and is not edited. This card has no ledger id. The ledger entry for this replacement PR is not this commit. On this master, L-0076 is the Q-017 verified-wrong diagnosis (WORKED), a different entry. The smoke-guard sentences compared below are the `do_not_retry_unless` and `why` at `050f018` (the `why` was added in `1fa22ade3f34df8074137db27e1316d51de40aac`).

This file is committed alone and first. The merge slot is right after the #105 replacement, not at the front. `riskgate-98-050f0189.md` and `riskgate-114-bad5d3d3.md` and `pr114-bad5d3d-review.md` were missing from the git tree, GitHub code search, `/cursor/stores`, `/tmp`, and PR #114's files. PR #114's only comment is 7545622653 (2026-12-09 08:51:32Z, 21:51 NZDT). Criteria (a)-(f) below are verbatim from the v2 card's quote of `riskgate-98-050f0189.md`.

## 1. Hypothesis (one sentence)
If `smoke_test` refuses with exit 2 before any write unless the run meets criteria (a)-(f) and the tests in section 2, then every named refusal case exits 2 with no write on constructed temp fixtures, a temp copy that meets marker (a) still reaches SMOKE_TEST_OK, and `VaultCopyRefusalFamilyTests` does not get worse.

## 2. Gates (fixed now, copied from the Overseer; cannot be changed after code starts)
Red-team STOP at `bad5d3d3`, comment 7545622653, naming `riskgate-114-bad5d3d3.md` (file missing here; comment read): "the gate command uses pytest, which isn't in the pinned env; #95 finding 3 isn't covered; fail-first isn't required for the 18 pointer variants or for a vault used as TMPDIR/TEMP/TMP; and there's no stated CI path for the no-pointer case." Overseer ruling in that comment: committed cards are never amended, even unmerged ones. A fresh branch with a new card file replaces that PR.

Binding criteria, word for word, from the v2 card's quote of `riskgate-98-050f0189.md` (the v2 card wrote sha256 `83560fd2…8ebf8`; the riskgate file was missing, so these six lines are that card's quote):

(a) A random-token marker plus state kept outside the vault.
(b) After realpath, refuse a path that equals, is inside, or contains the live vault.
(c) A missing or malformed pointer refuses.
(d) The temp rule stays as an extra check, a strict child of the realpath temp root.
(e) Symlinks are refused, there's a re-check before each write, and a TOCTOU race test of 200 or more runs.
(f) The CI line stamps no arbitrary folder.

Wording comparison: those six sentences are not the smoke-guard `do_not_retry_unless` at `050f018`. The difference, letter by letter: that text's (a) is an env-proof pointer, not a random-token marker with state outside the vault; (b) is the existing `.sb-vault-copy` marker and temp roots not taken from the vault env, not realpath equal, inside, or contains; (c) is pinning `BRAIN_VAULT_DIR` before `scripts.config` is imported, not a missing or malformed pointer refusing; (d) is stripping `\\?\` and `\\?\UNC\` and casefolding on Windows only, not the temp rule as an extra check and a strict child of the realpath temp root; (e) is one failing-first test per finding 1-5 plus a generated family in both SymPy modes, not symlink refusal, a re-check before each write, and a TOCTOU race test of 200 or more runs; (f) is obeying DE-20, not the CI line stamping no arbitrary folder. Those sentences are not the criteria. The six sentences above are binding. Because the wording differs, both sources are not cited as the same list.

DE-20 pick, fixed before code: criterion (b) is the identity gate (DE-18 realpath on both sides). A whole-run zero-touch strace of a passing smoke is not that gate. Reading the pointer to resolve the live vault is allowed. The refusal path has its own hard gate: no write of any kind, including the tempfile probe, before a refusal. Threat model: same-user env misdirection, not a hostile same-user process (DE-05). Known limit: a `meta_path` or `.pth` hook that fakes `scripts.config` stays outside that threat model (DE-05).

Overseer 21:14 list, kept from the v2 card: no write of any kind before a refusal; mutants that kill deletion of the per-step `verify_pinned` and `verify_config`; embed-cache refused or declared. This card keeps the v2 choice: the embed-cache.sqlite3 write into the state folder is refused.

Tests this card requires (any failure = FAILED):

- The 18 pointer variants are 9 pointer states, each run with TMPDIR set to scratch and with TMPDIR set to the vault's parent: missing, empty, garbage, relative path, non-existent target, points to a file, two lines, symlink, chmod 000. Every one must refuse (fail closed) before any write. Fail-first is required for all 18.
- Extra pointer variants, also fail closed before any write: whitespace-only, trailing slash, case, a symlinked pointer file, and a pointer to a symlink to the vault.
- The bare-vault temp case: TMPDIR, TEMP or TMP set to a vault with no 2-atoms/ or 0-raw/ layout, and the same three variables set to a vault that has 2-atoms/ and 0-raw/. Cover the exact vault, a path inside it, and a symlink to it. Each must refuse, with zero vault syscalls, including tempfile's writability probe. Fail-first is required for a vault used as TMPDIR, TEMP or TMP, with and without 2-atoms/ and 0-raw/.
- Fail-first is required for the default no-env run: no `BRAIN_VAULT_DIR`, no pointer file, no env override.
- Per-step re-check mutants M17 and M18 survived in #98. This card's tests must kill them. No measurement sha for that survival was found in this repo.
- The embed-cache.sqlite3 write into the state folder is refused.
- Realpath containment against the pointer-resolved live vault, failing closed on an unreadable or malformed pointer.
- No write of any kind, including the tempfile probe, before a refusal.
- Refusal of TMPDIR, TEMP and TMP at, inside or containing the live vault, with or without 2-atoms/ or 0-raw/.
- Mutants that kill deletion of the per-step `verify_pinned` and `verify_config`.
- Generated family, must-not-fire neighbours included, both SymPy modes, equal summaries (R5, DE-04). A temp copy that meets marker (a) reaches SMOKE_TEST_OK.
- Criterion (f) stands: the CI line stamps no arbitrary folder. The code PR does not edit `ci.yml` or `release.yml` to stamp a folder.
- Scope is `smoke_test` only. No QUEUE, allowlist, AGENTS.md, harness pin, scorer, frozen id, sealed data, or ledger edit in the code PR. At most 300 changed lines excluding tests. 0 surviving mutants, including M17, M18, and the `verify_pinned` / `verify_config` deletions.

Marker (a) is mandatory for every accepted run. A run is accepted only when that random-token marker is present and the state kept outside the vault verifies it. Tests refuse: an empty touch, a forged token, a copied marker, replayed or stale state, and missing state. `resolve_vault_copy` on this master (`tools/measure_laptop.py` lines 480-482 at `ec4cacf`) currently accepts an empty `.sb-vault-copy` touch: it returns the directory when `marker.is_file()` and the marker is not a symlink, and it does not read the marker bytes. This card does not use that empty-touch acceptance.

Pointer redirection via `BRAIN_SECURITY_STATE_DIR`, `XDG_STATE_HOME` or `HOME` is a gate, not a declared limit. `pr114-bad5d3d-review.md` was missing and comment 7545622653 does not declare that limit, so the limit is not taken. `scripts/config.py` lines 124-136 on this master: `security_state_dir()` returns `BRAIN_SECURITY_STATE_DIR` when set, otherwise `XDG_STATE_HOME` or `HOME/.local/state` joined with `SecondBrain/security`, and `vault_path_config_file()` is that directory plus `vault-path.txt`. Redirecting the pointer through any of those three variables refuses unless marker (a) is present and verified. Plus this test: a fake pointer plus TMPDIR set to a bare vault refuses with 0 writes.

Any fake-pointer or env override is accepted only if forge-proof marker (a) is present and verified; otherwise it refuses. A test covers the #95 finding 1 route. The smoke-guard `why` at `050f018` says: `(1) live-vault identity and the accepted temp roots both come from env the run controls: BRAIN_SECURITY_STATE_DIR, XDG_STATE_HOME=/tmp/empty or HOME=/tmp/other on Linux, LOCALAPPDATA in _pointer_file() on Windows, plus TMPDIR/TEMP/TMP`. The relayed command in that `why` is `env BRAIN_SECURITY_STATE_DIR=/tmp/empty TMPDIR=~/Documents BRAIN_VAULT_DIR=~/Documents/MyVault python scripts/smoke_test.py`. The test must show that route exits 2 with no write unless marker (a) is present and verified. This commit does not run that command.

#95 finding 3 is a declared limit. The review file was missing. Comment 7545622653 says "#95 finding 3 isn't covered" and does not pick a test, so this card declares the limit in the finding's words from that same `why`: `(3) no scratch-copy marker: a real ~/tmp/brain not named by the pointer passes with TMPDIR=~/tmp, Linux casefold lets ~/Tmp/brain match ~/tmp, and Windows default TEMP is %LOCALAPPDATA%\Temp under home`. That sentence is not closed by a new test in this bet.

The 16 outside spellings are a required re-test at 0 vault syscalls. No measurement sha was found. This commit does not run them. Result on this commit: NOT MEASURED. 213/213 TOCTOU refusals stay UNVERIFIED / NOT MEASURED; no sha is invented. #95 fixes 1, 2, 4 and 5 stay ledger text from that `why`, not a measurement: env-controlled pointer location and temp roots; a symlinked, unreadable, or two-line pointer failing open; the guard checking the resolved path while `scripts.config` keeps the unresolved symlink; Windows `path_key` keeping the extended-length prefix. Finding 1 is the route test above. Finding 3 is the declared limit above.

No-pointer CI path: `scripts/test_all.py` line 282 on this master (blob `5bfe531ca999876a43cae2aeb282f91f0244f100`) is:

```
        "smoke_test",
```

Line 284 is `(str(SCRIPTS_DIR / "smoke_test.py"),),` with no pointer argument. Line 401 sets `extra_env` only when `suite_id == "doctor"`, so this suite gets no env override and no `BRAIN_VAULT_DIR`. That entry is the no-pointer path. It stamps no folder (criterion f). The code PR does not edit `scripts/test_all.py` to inject a pointer. A missing pointer refuses (criterion c). This commit does not run `scripts/test_all.py`.

Allowlist line 54 on this master (blob `115eb4d97ab274e9ecf4ccf9896ed6ad18187306`), quoted exactly:

```
  Run with BRAIN_VAULT_DIR set to a COPY of the vault in a temp folder outside the repo; never the owner's original vault, never commit vault data.
```

`pr114-bad5d3d-review.md` was missing and comment 7545622653 does not rule on that line, so this card rules: Allowlist line 54, "Run with BRAIN_VAULT_DIR set to a COPY of the vault in a temp folder outside the repo; never the owner's original vault, never commit vault data.", is accepted only when marker (a) is present and verified and the realpath is a copy that is not the live vault; otherwise it refuses. This commit does not edit `buildlog/loop-allowlist.txt` and does not run allowlist line 53 (`    python scripts/smoke_test.py`).

Pinned-env gate, unittest, aimed at the smoke-guard tests, not the measure_laptop family. Exact commands, no pytest, no placeholders. The code PR commits to these module paths (`scripts/smoke_vault_guard_tests.py` and `scripts/smoke_vault_guard_mutants.py`, the smoke-guard names on `050f018`; they are not on this master):

```
python -m unittest scripts.smoke_vault_guard_tests -v
python -m unittest scripts.smoke_vault_guard_mutants
```

The first command is the refusal tests. The second kills M17, M18, and deletion of `verify_pinned` and `verify_config`, and exits 0 only with 0 survivors. Run both in both SymPy modes, equal summaries. Not `python -m pytest`. Not `scripts.measure_laptop_guard_tests`. Dataset: NONE (constructed temp dirs).

Sample-size note: these cases prove those cases only. 0 errors on n items only shows the error rate is below about 3/n at 95% (H5). Criterion (e) requires a TOCTOU race test of 200 or more runs; 0 misses in 200 runs only bounds the miss rate under about 1.5%.

## 3. Smallest change that tests it
A pre-config refusal call in `scripts/smoke_test.py`, one module used only by `smoke_test`, and the tests named above, committed fail-first before the guard. It may import `refuse_vault_relations` and `resolve_vault_copy` from `tools/measure_laptop.py`. That family's tests are #92, head `ab1849c420474d56b31016d0fbea824e48ec12ee`, ledger L-0075, UNVERIFIED, 27 cases (18 must-fire, 9 must-not-fire). This is its own card and its own PR. `tools/measure_laptop.py` is not edited. No new marker name inside the vault: criterion (a) is a random-token marker plus state kept outside the vault.

The merge slot is right after the #105 replacement, not at the front. This commit is the card alone and first. `scripts/smoke_test.py` and `scripts/config.py` and the allowlist stay as on this master.

## 4. How it could fool us
A test that calls `refuse_vault_relations` and never `smoke_test`. A tempfile probe or `embed-cache.sqlite3` created and then deleted before the assertion. A mutant run that never deletes the per-step `verify_pinned` and `verify_config`. Copying the nine pointer labels into the engine as item-specific strings. A CI line that stamps whatever folder `BRAIN_VAULT_DIR` already names. Treating 16 outside spellings or 213/213 as a measured result. A pytest command, or a gate aimed at `scripts.measure_laptop_guard_tests`. An empty `.sb-vault-copy` touch, a forged token, a copied marker, or replayed state counted as marker (a). A fake pointer or env override accepted with no verified marker (a). Calling finding 3 closed when this card declares it a limit.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. This card has no ledger id. The ledger entry for this replacement PR is written with that later PR, not with this commit. This replaces closed #114.
