# Hypothesis card A1-0b-1b v2: table-mutant kills, extra guard-mutant kills X1/X2/X3/X5/X6/X7, and the two LOW fixes (write BEFORE any code)

- Card id: H-20261218-note-origin-a1-0b-1b (**v2**)
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- **v2 supersedes v1**: v1 is commit 465a71d7a806ae30bd578afd1ece1709ffc43876 (card sha256 77ebfda0601987dcd33bc5dedcc8e7dfeaa86f39f3f718ebb131f27fa485644a, 117 lines), which received a Red-team pre-code **STOP**: /workspace/second-brain-specs/redteam-card-0b-1b-465a71d7.md, sha256 fc2ffa3fae7da5fa24b00f541cbf9d03ab7aae0e0e00945b6b88feea9a27a48a, with repro folder redteam-card-0b-1b-465a71d7-repro/ (SHA256SUMS.txt checks OK; templates-0b-1b.json sha256 f87c7f04b7760def4bce37c5930fcd5ba76e89d5aa86824cfe7d4112b222c14b). The report names no file, so v2 updates this same card file in place; the v1 text stays in git at 465a71d7. v2 is committed alone on top of 465a71d7. No code exists yet, so this costs no fix round.
- Status: card only. No code, no push, no pull request, no merge, no ledger entry in this PR. Not a merge licence. Base: master bfabfe5ce1d9610a90abc1996473e73d7dd7e367 (#185 = 0b-1a merged). Branch builder/note-origin-a1-0b-1b.
- Authority: ruling 52cd9d69 (1) (0b-1b lands immediately next, with its own short pre-code card committed alone first from post-0b-1a master), carried by card v5 section 2; ruling 36934541 (fail-closed union of incoming BRAIN_VAULT_DIR with no exists() gate, resolve_active_brain_dir() and `<repo>/brain`; all 7 DE-20 survivors killed before 0b-1 is complete; disclosures blocking FINAL); ruling 0fb91546 (v4 STOP upheld; V4-BV0 safe-TMP fix; count lines from the direct run); Overseer FINAL verdict on #185 makes the Red-team MED and both LOW findings mandatory 0b-1b gates.
- Prior attempts checked (fresh fake-world env): buildlog.py check "103 entries, 0 problems" at 465a71d7. v1 searches: L-0100, L-0101, L-0103 (Q-051 stays BLOCKED until 0b-1b merges). Dead ends DE-04, DE-12, DE-14, DE-17, DE-18, DE-20, DE-21, DE-22, DE-23, DE-24 and patterns PP-04, PP-06, PP-07, PP-09, PP-10 apply. PLAN.md has no note-origin step; no gate is invented or loosened.

## 0. Inputs (sha256)

| Ref | File | sha256 |
|---|---|---|
| card v5 (0b-1a, merged) | buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v5.md | c2c47f275f9e2269600f588b53ce921cc308b63f1cdddc92966538cdf63d7359 |
| 52cd9d69 (split approved; novault path; M23 equivalent) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560.md | 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5 |
| 36934541 (STOP upheld on #183; fail-closed union) | /workspace/second-brain-specs/ruling-pr183-d10eea6c-redteam-stop.md | 369345414fcdb9668d77f442b43940072fb03604aa602f799dd92b5bc704b899 |
| 0fb91546 (STOP upheld on v4; V4-BV0 fix) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560-stop.md | 0fb91546d2b6d8299100dd429eb6dc70c14c97abf0c92fdda9a8c707a8d9ea2d |
| Overseer FINAL WORKED on #185 at 3da5e43d | /workspace/second-brain-specs/pr185-3da5e43-final-worked.md | 09b0a29efd9239416cf07933a36bf9868813b40e5ad24ea44cc3c3008a2a4f3d |
| Red-team extra guard mutants X1-X7 | /workspace/second-brain-specs/redteam-pr185-3da5e43d-repro/extra_mutants.py | 8d208e1b792db79e92867085e9243eb214e560a61d7729db517a1b999eea434b |
| Red-team 30 table mutants | /workspace/second-brain-specs/redteam-card-note-origin-a1-0b-v4-b0f9c560-repro/mutants.json | 4686c968d1eebc945d4ab89162bc8764a36af229aee70b92f3381db83a989194 |
| Red-team review of #185 (MED + 2 LOW) | /workspace/second-brain-specs/redteam-pr185-3da5e43d.md | ed94e8527237c0630c4c6c8ca83232d9713b6b05cca4eed62e89fc75723258bc |
| Red-team card STOP on v1 465a71d7 | /workspace/second-brain-specs/redteam-card-0b-1b-465a71d7.md | fc2ffa3fae7da5fa24b00f541cbf9d03ab7aae0e0e00945b6b88feea9a27a48a |

Grounding on bfabfe5c (unchanged from v1): TABLE_SHA256 f587bff71791562da9ed254dd5ac0192af2c9b39e8ddb1862a8c9a498ecd6d16 (121 lines, unchanged by 0b-1b); SELF_SHA256 739deb5868908af5e11a8e6a26692b749aa4d75a8bda756725fe700b768f0e96 (161 lines); counts 77 / 16 / 6. M12 and M13 re-anchored as in v1: M12 `(both(bv) if bv.strip() else [])` -> `[]`; M13 = the G4 anchor -> `pass`.
Naming: **X2 = active-vault realpath dropped**, **X3 = `<repo>/brain` root dropped** (extra_mutants.py ids).

## 1. What v2 changes (Red-team STOP findings)

| Finding | v2 closure |
|---|---|
| 1 HIGH: V5-X3, V5-X6, V5-X6n do not pin TEMP/TMP; with the case TMPDIR nonexistent, gettempdir() falls back to /tmp, /var/tmp or cwd. Red-team literal sim, suite temp under /tmp: real guard refused V5-X6n ("temp dir /tmp overlaps vault /tmp/rtcard1b/brain"); X3 refused for the wrong reason ("temp dir /tmp overlaps vault .../ptr-vault") and X6 likewise ("temp dir /tmp overlaps vault /tmp/rtcard1b/brain"), so both SURVIVED as kills-by-wrong-reason only in the loose check, and the suite failed on the must-not-fire case. With TEMP=TMP=`<d>/safe` pinned, no wrong case and all six X killed for the intended reason | V5-X3, V5-X6 and V5-X6n set **TEMP=TMP=`<d>/safe`** (existing dir). Every refuse case must match its **exact expected Fail message** (section 4). Section 3. |
| 2 MED: junction fallback never runs on windows-latest (it has symlink privilege), and v1 triggered on any OSError on nt | Forced junction check runs on every platform by simulating the nt branch; trigger narrowed to `os.name == "nt"` and `winerror == 1314`. Section 5. |
| 3 MED: V5-PROFILE optional ("96 (or 95)"); drop-defaults mutant "reported, not a gate count" | V5-PROFILE mandatory and counted; profile mutant P1 mandatory and counted. One fixed set of counts. Sections 6 and 7. |
| 4 LOW: right() treats any Fail as the intended refusal (`r is None`) | guard_env returns the Fail text; right() compares it with the case's expected message, for the new X cases and the existing 0b-1a refuse cases. Section 4. |
| 5 LOW: v5 disclosure (8) dropped from the PR-body list; 36934541 and 0fb91546 not cited by id | Disclosure (8) kept; both rulings cited by id (header and section 0). Section 9. |

Everything else in v1 stays as written.

## 2. Hypothesis (one sentence)
If scripts/note_origin_0b_tests.py gains the 11 table cases of card v5 section 5, message-checked guard kill cases for X1, X2, X3, X5, X6 and X7 with TEMP/TMP pinned, a forced-tested Windows junction fallback that triggers only on winerror 1314, and hermetic no-pointer fixtures with a counted profile mutant, then at the final sha the suite exits 0 with GENERATED_CASES 96, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 13 SURVIVED 0 in both SymPy modes, the Red-team 30 give 29 behavioural kills + M23 equivalent, extra_mutants.py reports all 7 killed, and the counted diff stays <= 300.

## 3. Open items from 0b-1a: M04, M05, M16, M17, M19, M20 and V4-EXP (unchanged from v1)

No table change: every closure is a new test case in CASES, run by test_6.

| Case | Mutant | Input | Expected on real table | Kill proof |
|---|---|---|---|---|
| V4-M04 | M04 search0 dropped from changed | candidate search0 owner_note -> owner_import, --expect changed=1,down=0,families=86 | rc 0 | mutant rc 1 |
| V4-M05 | M05 w0 writes counted | candidate w0 = ["origin: unknown"], --expect changed=1,down=0,families=86 | rc 0 | mutant rc 1 |
| V4-M16a / V4-M16b | M16 err1/err2 check removed | candidate err1 = "boom"; base err2 = "x" | rc 1 and **no RESULT line** (col "load") | mutant rc 1 but prints RESULT |
| V4-M17a/b/c | M17 meta err counts ignored | meta err_values=1 on file 4; edit_errors=2 on file 2; err_values="0" on file 3 | rc 1 and no RESULT line | load-failure assertion |
| V4-M19 | M19 --expect-limit ignored | --expect-limit 21=9,30=9,103=9 on unchanged files | rc 1 | mutant rc 0 |
| V4-M19n | must-not-fire neighbour | --expect-limit 21=0,30=0,103=0 on unchanged synthetic files | rc 0 | catches always-fail limits |
| V4-M20 | M20 families fixed at 86 | 1,132 shapes g{i%77}_hid{i} + outside_a..d = 81 families, --expect changed=0,down=0,families=86 | rc 1 and prints families=81 | mutant passes |
| V4-EXP | item 4 malformed --expect | --expect changed0,down=0,families=86 | rc 1, stdout starts "FAIL ", no RESULT | exercises the 0b-1a ValueError fix |

Support code as in v1: make() names parameter, files() FAM81 for col "families81", case() "usage" and "families81" branches.

## 4. Guard cases, message checks (findings 1 and 4) and extra mutants

Each X is added to GUARD with its extra_mutants.py anchor and replacement; test_9 runs it. Guard cases run in test_8. `<d>` is the fresh guard-case dir; `<d>/safe` exists.

**Message check (finding 4).** guard_env returns `"REFUSED " + str(Fail)` on refusal (instead of None) and the fake BRAIN_VAULT_DIR on allow. right() accepts a refuse case only if that text **equals** the case's expected message, built as `"REFUSED refused: temp dir " + A(t) + " overlaps vault " + A(v)` with `A = os.path.abspath` (normcase is identity on POSIX; on Windows the expected text is built with the same normcase the guard applies). Allow cases must not start with "REFUSED".

| Case | Env (BRAIN_VAULT_DIR unset unless named) | Real guard | Expected refusal message names |
|---|---|---|---|
| V5-X1 | TMPDIR=TEMP=TMP=`<d>/safe`; resolver patched to raise OSError | refuse | exactly `refused: cannot resolve the active vault (OSError)` |
| V5-X2 | `<d>/rp/pv/in`; `<d>/alias-a` -> `<d>/rp`; pointer in `<d>/state2` = `<d>/alias-a/pv`; XDG_STATE_HOME = LOCALAPPDATA = `<d>/state2`; TMPDIR=`<d>/rp/pv/in`, TEMP=TMP=`<d>/safe` | refuse | t = `<d>/rp/pv/in`, v = `<d>/rp/pv` |
| V5-X3 | pointer to `<d>/ptr-vault` (state `<d>/state`); TMPDIR = `<repo>/brain/x3-probe` (string only, nothing created or listed there); **TEMP=TMP=`<d>/safe`** | refuse | t = `<repo>/brain/x3-probe`, v = `<repo>/brain` |
| V5-X5 | `<d>/alias-b` -> `<d>/vault`; BRAIN_VAULT_DIR = `<d>/alias-b`; TMPDIR=`<d>/vault/in`, TEMP=TMP=`<d>/safe` | refuse | t = `<d>/vault/in`, v = `<d>/vault` |
| V5-X6 | BRAIN_VAULT_DIR = `<d>/vault`; TMPDIR = swapcase(`<d>/vault`); **TEMP=TMP=`<d>/safe`**; normcase patched to lower(abspath) | refuse | t = v = lower(`<d>/vault`) |
| V5-X6n | as V5-X6, TMPDIR = swapcase(`<d>/safe`); **TEMP=TMP=`<d>/safe`** | allow (must-not-fire) | none |
| V5-X7 | as K4-clean | allow; dirname(fake BRAIN_VAULT_DIR) == `<repo>` | none |
| V5-PROFILE | TMPDIR=`<d>/ptr-vault/in`, TEMP=TMP=`<d>/safe`; outer HOME = USERPROFILE = `<d>/fh`, outer LOCALAPPDATA = `<d>/fh/state`, with a pointer to `<d>/ptr-vault` planted in both `<d>/fh/state/SecondBrain/security` (Windows) and `<d>/fh/.local/state/SecondBrain/security` (POSIX) | allow (must-not-fire: the outer profile must not leak) | none |

Why pinning TEMP/TMP closes the hole: `<repo>/brain/x3-probe` and the swapcase paths do not exist on a case-sensitive file system, so with TEMP and TMP cleared gettempdir() returns the system temp dir; if that is an ancestor of the clone (any /tmp clone, CI ubuntu) the guard refuses because of /tmp, not because of the rule under test, and V5-X6n is refused. `<d>/safe` exists, so gettempdir() returns it and overlaps no root.

Existing 0b-1a refuse cases also get exact messages: TMPDIR/TEMP/TMP-equal: t = v = `<d>/vault`; -inside, K2, K3a, K3b: t = `<d>/vault/in`, v = `<d>/vault`; -ancestor: t = `<d>`, v = `<d>/vault`; V4-PTR, V4-PTRLINK: t = `<d>/ptr-vault/in`, v = `<d>/ptr-vault`; V4-BV0: t = `<d>/safe-tmp`, v = `<d>/safe-tmp/absent-vault`. **V4-M08 exception:** t = gettempdir() with TMPDIR/TEMP/TMP unset, but the vault named in the message is gettempdir() itself, or `<repo>/brain` when the clone is under gettempdir() (measured on a /tmp clone: "temp dir /tmp overlaps vault /tmp/<clone>/brain"). So V4-M08 requires the message to start with `refused: temp dir <gettempdir()> overlaps vault `.

X6 honesty: the simulated case proves the guard calls normcase; real Windows letter-case is NOT MEASURED directly.

## 5. Windows symlink privilege (WinError 1314), finding 2

Helper link(target, name): os.symlink; if it raises OSError, fall back to `_winapi.CreateJunction(target, name)` **only if os.name == "nt" and `getattr(e, "winerror", None) == 1314`**; otherwise re-raise. If the junction fails, the error propagates (rc 1). K2, V4-PTRLINK, V5-X2 and V5-X5 links use link(). No skip.

**Forced junction check (runs on every platform, inside test_9, not a generated case):** replace the suite module's `os` with a proxy whose `name` is "nt", put a fake `_winapi` in sys.modules whose CreateJunction records the call and creates a real symlink, and make os.symlink raise OSError with winerror 1314 (set explicitly, because on POSIX OSError has no winerror attribute). Assert:
1. the junction path was taken (the fake CreateJunction was called) and realpath(link) == realpath(target);
2. K2, V4-PTRLINK, V5-X2 and V5-X5 still refuse with their expected messages;
3. os.symlink raising OSError with winerror 5, and OSError(13) with no winerror, both propagate and the fake CreateJunction is not called.
On real Windows the same check exercises the real nt branch through the proxy. Disclosure: the fallback on a real Windows machine without symlink privilege stays NOT MEASURED until a laptop run (Q-051); windows-latest CI does not exercise it.

## 6. Hermetic no-pointer fixtures (gate 3), finding 3

Add LOCALAPPDATA, HOME and USERPROFILE to CLEARED, and set all three to the empty `<suite TMP>/noprofile` before the case env is applied. Clearing HOME alone is not hermetic (Path.home() falls back to the password-database home).
**V5-PROFILE is mandatory and counted** (section 4). **Profile mutant P1 is mandatory and counted** in test_9: the suite's own source with the CLEARED line restored to the 0b-1a form (without LOCALAPPDATA, HOME, USERPROFILE) and the fake-profile defaults line replaced by `fake = {}`, matched as whole stripped lines. P1 must make V5-PROFILE refuse (the outer pointer is read), so P1 is killed. Measured on the prototype: dropping only CLEARED or only the defaults leaves V5-PROFILE correct; dropping both makes only V5-PROFILE wrong. P1 mutates test code, not the table, so the mutant suite is loaded from its own source text.

## 7. Fixed counts (one number each)
- testsRun **9**; no skip, expected failure or unexpected success.
- **GENERATED_CASES 96** = 77 + 11 table cases (section 3) + 8 guard cases V5-X1, V5-X2, V5-X3, V5-X5, V5-X6, V5-X6n, V5-X7, V5-PROFILE.
- **WRONG_TABLE_RUNS 16 SURVIVED 0**.
- **GUARD_MUTANT_RUNS 13 SURVIVED 0** = G1-G6 (6) + X1, X2, X3, X5, X6, X7 (6) + P1 (1).
- The forced junction check is an assertion in test_9, not counted in GENERATED_CASES or GUARD_MUTANT_RUNS.

## 8. Line budget (FORECAST from a scratch prototype, UNVERIFIED for any PR)

Counted = git --no-replace-objects diff --numstat bfabfe5c...HEAD, added + deleted, excluding buildlog/cards/*, buildlog/ledger/entries.jsonl and buildlog/LEDGER.md. Editing an existing line counts 2.

v2 scratch prototype (outside the repo, /workspace/brain-builder-scratch/note-origin-0b-1b-v2, an export of bfabfe5c, pins not updated), git diff --no-index --numstat against the bfabfe5c suite: scripts/note_origin_0b_tests.py **+101 / -11 = 112**; SELF_SHA256 +1 / -1 = 2; scripts/test_all.py description +1 / -1 = 2. **Total forecast 116 <= 300.** The prototype is deliberately plain, not compacted; a tighter coding stays within this. No split is proposed. Files: scripts/note_origin_0b_tests.py and the test_all.py description only; table, .gitattributes and system_safety_tests.py unchanged; suite pin stays 49.
Prototype result (only the stale self-pin fails): GENERATED_CASES 96, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 13 SURVIVED 0 on clones under /tmp, /var/tmp and /workspace; guard baseline 0 wrong cases and G1-G6, X1-X7 each killed by its listed case on /tmp, /var/tmp and /workspace clones, posix and simulated nt; forced junction check passed; Red-team 30: 29 killed + M23 survived (equivalent). UNVERIFIED.
If the coded PR exceeds 300, stop and report; never trim or weaken a case to fit.

## 9. Gates (fixed now), final sha, repo root
Fresh fake-world env for every command (FW under /workspace/brain-builder-scratch/fw, HOME, XDG_CONFIG_HOME, XDG_STATE_HOME, LOCALAPPDATA, USERPROFILE, BRAIN_VAULT_DIR, TMPDIR under FW, GIT_CONFIG_NOSYSTEM=1, PYTHONDONTWRITEBYTECODE=1, TEMP and TMP unset; TMPDIR a sibling whose name does not start with the clone name). Never list or open the live vault.
- git --no-replace-objects diff --stat bfabfe5c -- scripts/ second_brain/ buildlog/measurements/: only scripts/note_origin_0b_tests.py and scripts/test_all.py.
- uv run --frozen python scripts/note_origin_0b_tests.py (direct gate run; source of the count lines): rc 0, Ran 9 tests, OK, GENERATED_CASES 96, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 13 SURVIVED 0.
- Same direct run with SymPy blocked in-process: same result.
- uv run --frozen python scripts/test_all.py --only note_origin_0b_tests note_origin_harness_tests system_safety_tests ledger_integrity_tests: all PASS.
- uv run --frozen python scripts/ledger_integrity_tests.py; uv run --frozen python scripts/measure_laptop_guard_tests.py: rc 0.
- python3 buildlog/tools/buildlog.py check: 0 problems.
- note-origin-corpus.py --check; note-origin-outcomes.py sympy/off --expect; external recompute da0f550d...5d84 and 2d18d677...588c (L-0100).
- Red-team 30 behavioural run: 29 behavioural kills + M23 equivalent; M16 killed by the no-RESULT assertion.
- extra_mutants.py posix and nt: X1-X7 all KILLED.
- Direct run on a /tmp/<clone> checkout, a /var/tmp clone and a /workspace clone; core.autocrlf=true clone gives LF; Python 3.11, 3.12, 3.13.
- Size: counted numstat <= 300.
- windows-latest CI must pass; real Windows junction fallback and real letter-case otherwise NOT MEASURED.

Pins: TABLE_SHA256 unchanged. SELF_SHA256 updated to the new suite (blanked value, CRLF normalised). .gitattributes LF rules already cover both files.

## 10. Prohibitions, disclosures, non-claims
- Never touch gates, frozen ids, the harness, the scorer, the pinned env, sealed data, pyproject.toml, ci.yml, or the table's guard rules; never weaken the union guard or re-add an exists() gate.
- No keyword blocklists, corpus strings or item-specific rules. No skip to pass Windows.
- PR body keeps **all** card v5 section 6 disclosures (1)-(9), including **(8): the count lines come from the direct gate run, and Windows is NOT MEASURED** (finding 5), plus the X6 simulation limit, the junction fallback status and the hermetic-fixture change.
- No claim of DE-20 on the Red-team 30 or "0b-1 complete" until every gate above passes at the final sha and on CI and is reproduced by a different bot. 0b-2, A1a-1 and Q-051 stay blocked until 0b-1b merges.
- No ledger entry in this card PR. All local numbers are UNVERIFIED.

## 11. Kill condition
After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
