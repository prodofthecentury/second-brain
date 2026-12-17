# Hypothesis card A1-0b-1b: table-mutant kills, extra guard-mutant kills X1/X2/X3/X5/X6/X7, and the two LOW fixes (write BEFORE any code)

- Card id: H-20261218-note-origin-a1-0b-1b
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- Status: card only. No code, no push, no pull request, no merge, no ledger entry in this PR. Not a merge licence. Base: master bfabfe5ce1d9610a90abc1996473e73d7dd7e367 (#185 = 0b-1a merged). Branch builder/note-origin-a1-0b-1b.
- Authority: ruling 52cd9d69 (1) (0b-1b lands immediately next, with its own short pre-code card committed alone first from post-0b-1a master), carried by card v5 section 2; Overseer FINAL verdict on #185 makes the Red-team MED and both LOW findings mandatory 0b-1b gates.
- Prior attempts checked (fresh fake-world env, bfabfe5c): buildlog.py check "103 entries, 0 problems". Search "note-origin": L-0100 (later note-origin gates must rerun outcomes --expect in both SymPy modes and recompute rows/counts hashes). Search "0b-1b": L-0103 (Q-051 stays BLOCKED until 0b-1b merges). Search "WinError": L-0101 (ledger hardening; do not weaken its M17). Search "mutant": L-0070 and others, none about this suite. Dead ends DE-04, DE-12, DE-14, DE-17, DE-18, DE-20, DE-21, DE-22, DE-23, DE-24 and patterns PP-04, PP-06, PP-07, PP-09, PP-10 apply.
- PLAN.md (buildlog/PLAN.md) has no note-origin step; the gates below come from the rulings and card v5, and none is invented or loosened.

## 0. Inputs (sha256, checked on the box before writing)

| Ref | File | sha256 |
|---|---|---|
| card v5 (0b-1a, merged) | buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v5.md | c2c47f275f9e2269600f588b53ce921cc308b63f1cdddc92966538cdf63d7359 |
| 52cd9d69 (split approved; novault path; M23 equivalent) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560.md | 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5 |
| Overseer FINAL WORKED on #185 at 3da5e43d, binding 0b-1b conditions | /workspace/second-brain-specs/pr185-3da5e43-final-worked.md | 09b0a29efd9239416cf07933a36bf9868813b40e5ad24ea44cc3c3008a2a4f3d |
| Red-team extra guard mutants X1-X7 | /workspace/second-brain-specs/redteam-pr185-3da5e43d-repro/extra_mutants.py | 8d208e1b792db79e92867085e9243eb214e560a61d7729db517a1b999eea434b |
| Red-team 30 table mutants | /workspace/second-brain-specs/redteam-card-note-origin-a1-0b-v4-b0f9c560-repro/mutants.json | 4686c968d1eebc945d4ab89162bc8764a36af229aee70b92f3381db83a989194 |
| Red-team review of #185 (MED + 2 LOW) | /workspace/second-brain-specs/redteam-pr185-3da5e43d.md | ed94e8527237c0630c4c6c8ca83232d9713b6b05cca4eed62e89fc75723258bc |

Grounding on bfabfe5c (recomputed): table TABLE_SHA256 f587bff71791562da9ed254dd5ac0192af2c9b39e8ddb1862a8c9a498ecd6d16 (121 lines, unchanged by 0b-1b); suite SELF_SHA256 739deb5868908af5e11a8e6a26692b749aa4d75a8bda756725fe700b768f0e96 (161 lines); suite counts 77 / 16 / 6; test_all description says "0b-1a ... 77 generated cases". All 30 mutants.json anchors occur once on the bfabfe5c table except M12 and M13, whose anchors changed with the union guard; they are re-anchored with the same meaning: M12 = rule-1 env-vault term removed, `(both(bv) if bv.strip() else [])` -> `[]`; M13 = fake novault not set, the G4 anchor -> `pass`. Baseline direct suite run on a scratch export of bfabfe5c: rc 0, Ran 9 OK, 77, 16/0, 6/0.

Naming note: the task text swaps X2 and X3. This card uses the ids exactly as extra_mutants.py and the Overseer verdict define them: **X2 = active-vault realpath dropped**, **X3 = `<repo>/brain` root dropped**.

## 1. Hypothesis (one sentence)
If scripts/note_origin_0b_tests.py gains the 11 table cases of card v5 section 5, behavioural guard kill cases for X1, X2, X3, X5, X6 and X7, a Windows junction fallback for denied symlinks, and hermetic no-pointer fixtures, then at the final sha the suite exits 0 with GENERATED_CASES 96, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 12 SURVIVED 0 in both SymPy modes, the Red-team 30 give 29 behavioural kills + M23 equivalent, extra_mutants.py reports all 7 killed, and the counted diff stays <= 300.

## 2. Open items from 0b-1a: M04, M05, M16, M17, M19, M20 and V4-EXP (card v5 section 5, unchanged)

No table change: every closure is a new test case in CASES, run by test_6.

| Case | Mutant (anchor -> replacement) | Input | Expected on real table | Kill proof |
|---|---|---|---|---|
| V4-M04 | M04 `cols = ("w0", "w1", "w2") + REC + ATOM` -> `cols = ("w0", "w1", "w2", "rec0", "rec1", "rec2") + ATOM` | candidate search0 owner_note -> owner_import, --expect changed=1,down=0,families=86 | rc 0 | mutant counts changed=0, rc 1 |
| V4-M05 | M05 `for k in ("w1", "w2"):` -> `for k in ("w0", "w1", "w2"):` | candidate w0 = ["origin: unknown"], --expect changed=1,down=0,families=86 | rc 0 | mutant adds unknown_writes, rc 1 |
| V4-M16a | M16 `any(r.get(k) is not None for r in rows.values() for k in ("err1", "err2"))` -> `False` | candidate err1 = "boom" | rc 1 and **no RESULT line** (col "load") | mutant rc 1 but prints RESULT; an rc-only check would not kill it |
| V4-M16b | M16 | base err2 = "x" | rc 1 and no RESULT line | same |
| V4-M17a/b/c | M17 `meta.get("err_values") or meta.get("edit_errors") or ` -> `` | meta err_values=1 on file 4; edit_errors=2 on file 2; err_values="0" on file 3 | rc 1 and no RESULT line | load-failure assertion |
| V4-M19 | M19 `bad_lim = [...]` -> `bad_lim = []` | --expect-limit 21=9,30=9,103=9 on unchanged files | rc 1 | mutant passes, rc 0 |
| V4-M19n | must-not-fire neighbour | --expect-limit 21=0,30=0,103=0 on unchanged synthetic files | rc 0 | catches a table that always fails limits |
| V4-M20 | M20 `t["families"] = len({fam(n) for n in D[0]})` -> `t["families"] = 86` | 1,132 shapes g{i%77}_hid{i} + outside_a..d = 81 families (FAM81), --expect changed=0,down=0,families=86 | rc 1 and prints families=81 | mutant prints families=86 and passes |
| V4-EXP | item 4, malformed --expect | --expect changed0,down=0,families=86 | rc 1, stdout starts "FAIL ", no RESULT (col "usage") | the 0b-1a ValueError fix is exercised |

Support code as in the v5 0b-1b forecast: make() gains a names parameter, files() passes FAM81 for col "families81", and case() gains the "usage" and "families81" branches.

## 3. Mandatory gate 1: extra guard-mutant survivors (Overseer FINAL, binding)

Each X is added to the suite's GUARD dict with its extra_mutants.py anchor and replacement, so test_9 runs it and GUARD_MUTANT_RUNS becomes 12. The kill is behavioural: the mutant guard gives the wrong result on its case. New guard cases use new V5- names and run in test_8.

| Id | Mutant | Why it survived 0b-1a | New case | Real guard | Must-not-fire neighbour |
|---|---|---|---|---|---|
| X1 | `raise Fail(f"refused: cannot resolve the active vault ({type(e).__name__})")` -> `return str(ROOT / "brain")` | no case makes the resolver raise | V5-X1: safe TMPDIR/TEMP/TMP, BRAIN_VAULT_DIR unset, `scripts.config.resolve_active_brain_dir` patched to raise OSError during guard() | refuse (fail closed, rule 2) | K4-clean / V4-PTR-CLEAN allow without the patch |
| X2 | ` + both(active_vault(env))` -> ` + [norm(active_vault(env))]` | V4-PTRLINK links the temp side, not the vault side; config rejects a pointer whose target is itself a link | V5-X2: `<d>/rp/pv/in` created; `<d>/alias-a` -> `<d>/rp` (symlinked parent); pointer `<d>/state2/SecondBrain/security/vault-path.txt` = `<d>/alias-a/pv`; XDG_STATE_HOME = LOCALAPPDATA = `<d>/state2`; BRAIN_VAULT_DIR unset; TMPDIR = `<d>/rp/pv/in` | refuse (realpath of the active vault) | V4-PTR-CLEAN |
| X3 | `vaults = both(ROOT / "brain") + ` -> `vaults = ` | with no pointer the resolver returns `<repo>/brain` anyway | V5-X3: pointer to `<d>/ptr-vault` (XDG_STATE_HOME = LOCALAPPDATA = `<d>/state`), BRAIN_VAULT_DIR unset, TMPDIR = `<repo>/brain/x3-probe` (string only; nothing is created, listed or opened there) | refuse (rule 3, always) | V4-PTR-CLEAN |
| X5 | `(both(bv) if bv.strip() else [])` -> `([norm(bv)] if bv.strip() else [])` | K2 links the temp side only | V5-X5: `<d>/alias-b` -> `<d>/vault`; BRAIN_VAULT_DIR = `<d>/alias-b`; TMPDIR = `<d>/vault/in` | refuse (realpath of BRAIN_VAULT_DIR) | K4-clean |
| X6 | `norm = lambda p: os.path.normcase(os.path.abspath(p))` -> `norm = lambda p: os.path.abspath(p)` | equivalent on POSIX; Windows letter-case NOT MEASURED | V5-X6: BRAIN_VAULT_DIR = `<d>/vault`, TMPDIR = swapcase of it, with os.path.normcase patched to `abspath(p).lower()` (simulated case-insensitive compare) for this case only | refuse | V5-X6n: TMPDIR = swapcase of `<d>/safe`, same BRAIN_VAULT_DIR and patch: allow |
| X7 | `os.path.join(str(ROOT), ".note-origin-0b-novault-"` -> `os.path.join(tempfile.gettempdir(), ".note-origin-0b-novault-"` | clean cases only check that the fake path is not a vault and does not exist | V5-X7: same env as K4-clean; must allow, and the fake BRAIN_VAULT_DIR's parent must equal `<repo>` | allow, parent = repo | itself is the allow case |

X6 honesty: the simulated case proves the guard calls normcase; real Windows letter-case is proven only if windows-latest CI passes, and the CI log shows PASS only. The PR body says "X6 killed under simulated case-insensitive normcase; real Windows letter-case NOT MEASURED directly".

Required at the final sha, both SymPy modes: 0 survivors over wrong tables T1-T8 (16 runs), G1-G6 and X1, X2, X3, X5, X6, X7 (12 runs); extra_mutants.py posix and nt: X1-X7 all "KILLED"; baseline guard wrong cases = 0.

## 4. Mandatory gate 2: Windows symlink privilege (WinError 1314)

Today guard_cases calls os.symlink for K2 and V4-PTRLINK; denied (WinError 1314) it raises, test_8/test_9 ERROR, suite rc 1 (Red-team symlink_fault.py). Fail closed, but it blocks a laptop without Developer Mode.

Fix: a helper link(target, name) that calls os.symlink and, only if that raises OSError **and** os.name == "nt", creates a directory junction with `_winapi.CreateJunction(target, name)` (junctions need no symlink privilege). If the junction also fails, the error propagates and the suite fails (rc 1). Both os.symlink calls in guard_cases, and the new links of V5-X2/V5-X5, use link(). No skip, no expected failure, no case removed; a junction is a reparse point that realpath resolves, so K2, V4-PTRLINK, V5-X2 and V5-X5 keep their meaning. On POSIX any symlink error still raises.
Disclosure in the PR body: the fallback is NOT MEASURED on real Windows from the box; a Linux fault injection of OSError 1314 still fails closed (the nt branch is not taken). Gate: windows-latest CI must pass, and the body reports whether the junction path was exercised only if a log shows it.

## 5. Mandatory gate 3: hermetic no-pointer fixtures

Today CLEARED = TMPDIR, TEMP, TMP, BRAIN_VAULT_DIR, XDG_STATE_HOME, BRAIN_SECURITY_STATE_DIR, so non-pointer guard cases resolve the runner's real pointer through LOCALAPPDATA (Windows) or HOME/.local/state (POSIX).
Fix: add LOCALAPPDATA, HOME and USERPROFILE to CLEARED, **and** set all three to a fresh empty fake profile dir `<suite TMP>/noprofile` in guard_env, before the case env is applied (a case that sets them, e.g. V4-PTR or V5-X2, still wins). Reason: measured on the box, with HOME unset Path.home() falls back to the password-database home (/home/box), so clearing HOME alone is not hermetic; the same risk applies to USERPROFILE on Windows. BRAIN_SECURITY_STATE_DIR and XDG_STATE_HOME stay cleared.
Proof: with an outer fake HOME/USERPROFILE/LOCALAPPDATA whose profile holds a pointer to a fake vault that is an ancestor of the suite temp dir, the suite still passes with the exact counts; a mutant that drops the fake profile defaults makes that run fail (reported, not a gate count).

## 6. Line budget (FORECAST from a scratch prototype, UNVERIFIED for any PR)

Counted = git --no-replace-objects diff --numstat bfabfe5c...HEAD, added + deleted, excluding buildlog/cards/*, buildlog/ledger/entries.jsonl and buildlog/LEDGER.md. Editing an existing line counts 2.

A scratch prototype (outside the repo, an export of bfabfe5c under /workspace/brain-builder-scratch/note-origin-0b-1b, pins not updated) was measured with git diff --no-index --numstat:
- table cases + support (section 2): +16 / -4 = 20 (v5 forecast 22; the traceback check for V4-EXP is dropped because run() captures stdout only)
- extra guard mutants, X cases, hermetic fixtures, junction helper (sections 3-5): +36 / -6 = 42
- SELF_SHA256 line: +1 / -1 = 2
- scripts/test_all.py description text: +1 / -1 = 2
- **Total forecast 66 <= 300.** No split is proposed. Files: scripts/note_origin_0b_tests.py and the test_all.py description only; table, .gitattributes, system_safety_tests.py unchanged; no new suite, pin stays 49.
- Prototype result (pins stale, so only test_1 fails): GENERATED_CASES 96, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 12 SURVIVED 0; extra mutants posix and nt all killed, baseline 0 wrong; Red-team 30: 29 killed + M23 survived (equivalent). UNVERIFIED.
- GENERATED_CASES 96 = 77 + 11 table cases + V5-X1, V5-X2, V5-X3, V5-X5, V5-X6, V5-X6n, V5-X7 (7) + V5-PROFILE (1, optional profile-pointer case in the prototype; may be dropped, then 95 and the constant must match).
- If the coded PR exceeds 300, stop and report; never trim or weaken a case to fit.

## 7. Gates (fixed now; no result recorded), final sha, repo root

Fresh fake-world env for every command: FW=$(mktemp -d /workspace/brain-builder-scratch/fw/run.XXXXXX), HOME, XDG_CONFIG_HOME, XDG_STATE_HOME, LOCALAPPDATA, USERPROFILE, BRAIN_VAULT_DIR and TMPDIR under $FW, GIT_CONFIG_NOSYSTEM=1, PYTHONDONTWRITEBYTECODE=1, TEMP and TMP unset; TMPDIR a sibling whose name does not start with the clone name. Never list or open the live vault.
- git --no-replace-objects diff --stat bfabfe5c -- scripts/ second_brain/ buildlog/measurements/: only scripts/note_origin_0b_tests.py and scripts/test_all.py.
- uv run --frozen python scripts/note_origin_0b_tests.py (direct gate run; source of the count lines): rc 0, Ran 9 tests, OK, GENERATED_CASES 96 (or 95), WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 12 SURVIVED 0; no skip, expected failure or unexpected success.
- SymPy blocked in-process: same command under a sys.meta_path blocker installed before imports, printing SYMPY-BLOCKED: same result.
- uv run --frozen python scripts/test_all.py --only note_origin_0b_tests note_origin_harness_tests system_safety_tests ledger_integrity_tests: all PASS.
- uv run --frozen python scripts/ledger_integrity_tests.py and uv run --frozen python scripts/measure_laptop_guard_tests.py: rc 0.
- python3 buildlog/tools/buildlog.py check: 0 problems.
- uv run --frozen python buildlog/measurements/note-origin-corpus.py --check; note-origin-outcomes.py sympy/off with --expect; external recompute da0f550d...5d84 and 2d18d677...588c (L-0100).
- Red-team 30 behavioural run (section 0 anchors, M12/M13 re-anchored): 29 behavioural kills + M23 equivalent; M16 killed by the no-RESULT assertion.
- extra_mutants.py posix and nt (Red-team repro): X1-X7 all KILLED.
- Direct run on a /tmp/<clone> checkout and a /workspace clone; git clone -c core.autocrlf=true gives LF in the changed files; Python 3.11, 3.12, 3.13.
- Size: the counted numstat above <= 300.
- Windows: windows-latest CI must pass; Windows junction fallback and real letter-case otherwise NOT MEASURED.

Pins: TABLE_SHA256 unchanged (table unchanged). SELF_SHA256 updated to the new suite (sha256 of the file with the SELF_SHA256 value blanked, CRLF normalised). .gitattributes already has LF rules for both files.

## 8. Prohibitions, disclosures, non-claims
- Never touch gates, frozen ids, the harness, the scorer, the pinned env, sealed data, pyproject.toml, ci.yml, or the table's guard rules; never weaken the union guard or re-add an exists() gate.
- No keyword blocklists, corpus strings or item-specific rules. No skip to pass Windows.
- PR body keeps card v5 section 6 disclosures (1)-(5) and (9), states the X6 simulation limit, the junction fallback status, and the hermetic-fixture change.
- No claim of DE-20 on the Red-team 30 or "0b-1 complete" until every gate above passes at the final sha and on CI and is reproduced by a different bot. 0b-2, A1a-1 and Q-051 stay blocked until 0b-1b merges.
- No ledger entry in this card PR. All local numbers are UNVERIFIED.

## 9. Kill condition
After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
