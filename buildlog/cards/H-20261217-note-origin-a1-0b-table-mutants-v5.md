# Hypothesis card A1-0b-1 v5: note-origin family table, union vault guard and the 7 surviving mutants (measurement only; write BEFORE any code)

- Card id: H-20261217-note-origin-a1-0b-table-mutants-v5
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- Status: card only. No code, no push, no pull request, no merge. Not a merge licence. Base: master cd3eac918847b1add699949b65e103e9ba522d56 (#182 merged). Branch builder/note-origin-a1-0b-v5. To be sent to Brain Red-team for pre-code review before any code (ruling 0fb91546).
- **Supersedes card v4** buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v4.md (b0f9c560dd645e1b40e88bd62125593684e95248, sha256 c40d633e1e4b00ffa4d916c2d04a2edde24797fffd6f709351ac41fa0e0bd66d), which received a Red-team pre-code STOP, upheld by the Overseer. v4 and branch builder/note-origin-a1-0b-v4 are untouched and stay STOPPED; no code is written on b0f9c560. v4 superseded v3 (e76e7818) and PR #183 (head d10eea6c, closed as superseded); v3 and builder/note-origin-a1-0b-v3 are untouched.
- Why v5: Overseer STOP ruling /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560-stop.md, sha256 0fb91546d2b6d8299100dd429eb6dc70c14c97abf0c92fdda9a8c707a8d9ea2d, upholding Red-team report /workspace/second-brain-specs/redteam-card-note-origin-a1-0b-v4-b0f9c560.md, sha256 43063f131678fefaee7054875ad64f5838eb549df66919f58baa98b25c1a6951, and carrying the approvals of the earlier conditional GO /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560.md, sha256 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5. All three read in full; all three hashes re-checked before writing. Two later Overseer-approved details relayed by gork are applied: (a) for the novault path, testing that no `.note-origin-0b-novault-*` is created is enough, no .gitignore line; (b) if 0b-1a is over 290 without risky joins, V4-EXP or V4-PTRLINK may move to 0b-1b, while 0b-1a must keep V4-PTR, V4-BV0, V4-M08 and G1-G6, and v5 must state the exact GENERATED_CASES split.
- Prior attempts checked: buildlog.py check "101 entries, 0 problems" on cd3eac91. Search "note-origin": L-0100, L-0101. Prior 0b cards v1 fc2704f5, v2 c5001310, v3 e76e7818, v4 b0f9c560: all STOPPED. DE-04, DE-05, DE-12, DE-17, DE-20, DE-21, DE-22, DE-23, DE-24; PP-04, PP-06, PP-08, PP-09 apply.
- Declared split, approved by dd8af69e (unchanged): this card is 0b-1 (family table + generated CI suite). 0b-2 (mutant harness, runtime spy, AST backstop, --self-check, harness vault guard) gets its own card. 0b-1 claims no M25, runtime-spy or mutant-harness gate; A1a-1 and later parts wait for 0b-2.

## 0. Rulings on this subject (sha256, all in /workspace/second-brain-specs/)

| Ref | File | sha256 |
|---|---|---|
| 0fb91546 (STOP upheld on v4, requires v5) | ruling-card-note-origin-a1-0b-v4-b0f9c560-stop.md | 0fb91546d2b6d8299100dd429eb6dc70c14c97abf0c92fdda9a8c707a8d9ea2d |
| 43063f13 (Red-team pre-code STOP on v4) | redteam-card-note-origin-a1-0b-v4-b0f9c560.md | 43063f131678fefaee7054875ad64f5838eb549df66919f58baa98b25c1a6951 |
| 52cd9d69 (conditional GO on v4, approvals carried forward) | ruling-card-note-origin-a1-0b-v4-b0f9c560.md | 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5 |
| 36934541 (STOP upheld on #183, requires v4) | ruling-pr183-d10eea6c-redteam-stop.md | 369345414fcdb9668d77f442b43940072fb03604aa602f799dd92b5bc704b899 |
| 9110a994 (Red-team STOP on #183) | redteam-pr183-d10eea6c.md | 9110a994ac95c7b4722563ab39b6b17ac5f0d256fa3ad807967b13474f2d4931 |
| dd8af69e (STOP upheld on v2) | ruling-card-note-origin-a1-0b-v2-c5001310.md | dd8af69e3fe90539c6563b69e58ab38293b3567f0bcb87451812c9a60c922204 |
| 19b795d7 (Red-team STOP on v2) | redteam-card-note-origin-a1-0b-v2-c5001310.md | 19b795d752b526b8aaec9865a733c13f535682bcd25e4e33c1a379092befb505 |
| a34f5327 (STOP upheld on v1) | ruling-card-note-origin-a1-0b-fc2704f5.md | a34f532703f7650e0949cf95f979aff96696401c94103343d501cd3f4d19f0c7 |
| 5bc05bd1 (Red-team STOP on v1) | redteam-card-note-origin-a1-0b-fc2704f5.md | 5bc05bd1ab96b66833e89c642597b6b63250d81dab6f7536ff53facbaee54a57 |
| 69c29e5b | ruling-card-note-origin-a1-0a-e0bcea59.md | 69c29e5ba0d927b08d7d4490d2e2736cecaa3d75fa855fbb6f6e3b47c1eaeea9 |
| 1e949a23 | ruling-card-note-origin-a1-0a-v2-5141d4b3-calls.md | 1e949a23356d116ff42b63b58cd03e11d3a76780f107bdbc8b31bae0018ea63d |
| bddbb4be | ruling-pr179-818a16a2-pre-mergeup.md | bddbb4bebd79fcb927f5aa83348daff609c847057edc4a79794885bcc230f5e1 |
| 06d758a2 | ruling-pr179-818a16a2-redteam-stop.md | 06d758a2aa4428a90bfe3df64be140de2206565b30b339bb6284eccf043db88e |
| 49bc0545 | ruling-note-origin-a1a2-limit-counts.md | 49bc05459d117e7b15abe8e3672198d4be95ec96db0e7e98f7cd43be5a7f1150 |
| 4d356f90 | ruling-note-origin-0b-m25-precheck.md | 4d356f90a0e5846e69bcdb12773c30ec32293d460fb17877b88a05f602fd4783 |
| e4803605 (split) | ruling-note-origin-a1-split-draft-reader-rule.md | e4803605eeb0acfb617c249bfac0cbd7b249d00b2ced0a06d100c319bb3c26eb |

Suite allowance unchanged: a34f5327 section 3 approves wiring into test_all (+5), pin 48 -> 49 (+1) and .gitattributes (+1) for DE-23; the 300 cap counts those files.

## 1. What v5 changes against v4 (each STOP item and lower item, and where v5 closes it)

| Item | v5 closure |
|---|---|
| 43063f13 finding 1 / 0fb91546 fix 1 (STOP): V4-BV0 does not kill G5 on a /tmp clone, because its TMPDIR `<d>/absent-vault/in` does not exist and gettempdir() falls back to /tmp | V4-BV0 rewritten: an existing, created `<d>/safe-tmp` is set as TMPDIR, TEMP and TMP, and BRAIN_VAULT_DIR is its nonexistent child `<d>/safe-tmp/absent-vault`. Section 4. |
| 43063f13 finding 2 / 0fb91546 note 2: 0b-1a prototype 301 > 300, target <= 290, without weakening checks | 0b-1a forecast 288 (margin 12 under 300, 2 under 290), reached by moving V4-EXP and the M20-only support code to 0b-1b and by removing docstrings and one comment. No statement joining across any mutant anchor; no check weakened. Section 2. |
| 43063f13 finding 3 / 0fb91546 note 2: M16 kill depends on asserting the load failure | V4-M16a and V4-M16b use col "load", and case() asserts rc 1 **and** that no `RESULT` line was printed, i.e. the table stopped in load. rc 1 alone does not count. Section 5. |
| 43063f13 finding 4 / 0fb91546 note 2: fake novault path not gitignored | The suite asserts at the end of the run (tearDownModule) that no `<repo>/.note-origin-0b-novault-*` exists. No .gitignore line (detail (a)). Counted: 0 extra lines. Section 4. |
| 43063f13 finding 5: CI logs show only PASS; Windows NOT MEASURED | Count lines come from the direct gate run; Windows is NOT MEASURED. Section 6. |
| 52cd9d69 (1)(2)(3) | Carried forward unchanged: the 0b-1a/0b-1b split and its conditions; the novault path with G4/M13/M12 re-anchoring; M23 equivalent. Section 2. |

Carried from v4 unchanged unless this card says otherwise: the union guard rule, the pointer cases, portable V4-M08, the 7 kill cases, item 4 (row key-set LIMIT; malformed --expect fixed by adding ValueError, 0 extra lines), item 5 (sibling temp dir whose name does not start with the clone name, e.g. /tmp/rt-tmp-<name>), new V4- names only, and the PR body disclosures. Unchanged from v3: sections 1 (15 vacuous-pass routes), 3 (family table semantics), 5 (9 test methods, pins, self-pin, layout check, skip-fails entrypoint, wrong tables T1-T8), 7, 8, 9, 10 of v3 apply as written there, except where v4 or this card says otherwise.

## 2. Files, honest line forecast, and the approved split (FORECASTS, not results)

Counted = git diff --numstat <base>...HEAD, excluding only buildlog/cards/*, buildlog/ledger/entries.jsonl, buildlog/LEDGER.md.

Scratch prototypes (outside the repo, not committed, pins blank) were derived from the v4 prototype (proto_table.py 126 lines, proto_tests.py 176 lines) and measured with wc -l and difflib. Line counts below are prototype measurements for the forecast, UNVERIFIED for any PR. On the 0b-1a prototype every one of the 30 Red-team mutant anchors (M12/M13 with the v4 re-anchoring) still occurs exactly once.

Why v4's 0b-1a was over 300: .gitattributes 1 + family-table 126 + tests + system_safety 1 + test_all 5. v4 said tests 168 (176 minus "8 lines" of 0b-1b cases) = 301. Measured again, the 10 0b-1b cases occupy 7 lines, so the v4 0b-1a tests subset is 169 lines and the total 302. Either way it is over 300.

v5 changes to reach 288, each measured:
- Move V4-EXP (and its "usage" assertion branch) from 0b-1a to 0b-1b: -1 case line, -1 branch line. Allowed by detail (b). V4-PTRLINK stays in 0b-1a.
- Move the M20-only support to 0b-1b: FAM81 list (-1), the names parameter of make() (same line count), the files() line split (-1), the "families81" branch (-1). 0b-1a has no case that uses them.
- Remove both module docstrings (table 4 lines, tests 4 lines) and the one "# v4: pointer vault..." comment (-1). Documentation only.
- active_vault(): `saved = env.pop("BRAIN_VAULT_DIR", None)` replaces `saved = env.get(...)` plus `env.pop(...)`: -1, same behaviour (pop returns the old value or None).
- V4-BV0 fix: one new line `ST = os.path.join(d, "safe-tmp"); os.makedirs(ST)`: +1.
- Novault assertion: appended to the existing tearDownModule line with ";": 0 extra lines.

| File | v4 0b-1a (as measured now) | v5 0b-1a | v5 0b-1b (delta on merged 0b-1a) |
|---|---|---|---|
| .gitattributes | 1 | 1 | 0 |
| buildlog/measurements/note-origin-family-table.py | 126 | 121 | 0 |
| scripts/note_origin_0b_tests.py | 169 | 160 | +17 / -5 = 22, plus self-pin +1 / -1 = 2 |
| scripts/system_safety_tests.py | 1 | 1 | 0 |
| scripts/test_all.py | 5 | 5 | +1 / -1 = 2 (description text) |
| Total | 302 | **288** | **26** |

0b-1b delta detail: tests +17/-5 = 22 (8 case lines added: the 7 lines of the 10 v4 0b-1b cases plus V4-EXP; N13 line reopened +1/-1; make() 2 lines +2/-2; FAM81 +1; files() +2/-1; usage and families81 branches +2; count constant +1/-1), plus self-pin +1/-1, plus test_all description +1/-1 = 26. Far below 300.

- 0b-1a: 1 + 121 + 160 + 1 + 5 = **288** <= 289. No check removed: every v3 case, all wrong tables, G1-G6, V4-PTR, V4-PTRLINK, V4-PTR-CLEAN, V4-BV0 and V4-M08 stay in 0b-1a.
- A single PR is not proposed: it would carry the 0b-1b content too and would be larger than 0b-1a.
- If the coded 0b-1a exceeds 289, stop and report; never trim gates to fit.

### Split inside 0b-1 (approved by 52cd9d69 (1), carried forward by 0fb91546 (3); no LIMIT waiver)

Under 36934541 (b), "all 7 survivors killed in 0b-1" means before 0b-1 is complete, i.e. before 0b-1b merges, with zero waivers.

- **0b-1a: union guard + table core + guard kills.** Table with the union guard, fake novault path and ValueError fix. Suite with all 72 v3 cases plus V4-PTR, V4-PTRLINK, V4-PTR-CLEAN, V4-BV0 (fixed), V4-M08, and guard mutants G1-G6, plus the novault assertion. Wiring as v3 (test_all +5, pin 48 -> 49, .gitattributes +1). **Change from 52cd9d69's list:** V4-EXP moves to 0b-1b (detail (b)). The malformed --expect fix itself is in the 0b-1a table but is not tested until 0b-1b.
  - Counts: GENERATED_CASES **77**, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 6 SURVIVED 0, testsRun 9.
  - Must stay <= 300 (target <= 290; forecast 288). Must **not** claim DE-20 on the Red-team 30-mutant set or "0b-1 complete". Its PR body must state that M04, M05, M16, M17, M19, M20 remain open until 0b-1b, and that V4-EXP (malformed --expect) is tested only in 0b-1b, alongside all section 6 disclosures.
- **0b-1b: table-mutant kills.** Adds V4-M04, V4-M05, V4-M16a, V4-M16b, V4-M17a, V4-M17b, V4-M17c, V4-M19, V4-M19n, V4-M20 **and V4-EXP**, with the M20 support code and the usage branch; updates the self-pin, the GENERATED_CASES constant 77 -> 88 and the test_all description. No new suite: pin stays 49. Forecast 26.
  - Counts: GENERATED_CASES **88**, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 6 SURVIVED 0.
  - Lands immediately next, with its own short pre-code card committed alone first from post-0b-1a master (referencing this card's sections 2 and 5). Must pass the behavioural Red-team 30-mutant gate: 29/29 non-equivalent behavioural kills + M23 equivalent = 0 survivors, with the table pin updated to each mutant so pin failures alone do not count as kills.
  - Claims allowed: all 7 survivors killed; Red-team 30 at 0 non-equivalent behavioural survivors; 0b-1 complete.
- **Hard sequencing gate:** neither 0b-2 nor A1a-1 may start (no card, no code) until 0b-1b is merged.

## 3. Family table

Unchanged from v3 section 3, with two changes:
- Malformed --expect (item 4): an --expect or --expect-limit value without "=" must exit 1 with a FAIL line and no traceback. Fix: add ValueError to main()'s except tuple (0 extra lines). Case V4-EXP (in 0b-1b).
- Row key sets (item 4): NOT checked. Declared LIMIT: a candidate row with the err1 or err2 key deleted passes (3 of 260 Red-team tampers). The PR body must not claim a "row shape" check.

## 4. Fake world and live-vault temp refusal: union guard rule

Grounding on master cd3eac91, scripts/config.py: resolve_active_brain_dir() (line 196) returns, in order: BRAIN_VAULT_DIR if set and non-empty (stripped); else read_persisted_vault_dir() from vault_path_config_file() = security_state_dir() / "vault-path.txt" (the Desktop/CLI pointer; security_state_dir() is BRAIN_SECURITY_STATE_DIR, else on POSIX XDG_STATE_HOME or ~/.local/state, + SecondBrain/security); else _default_installed_vault() (None in an editable checkout with pyproject.toml, else the per-OS installed vault); else <ROOT_DIR>/brain. resolve_module_vault_path falls back to it.

Rule. Before creating any temp path, the table and scripts/note_origin_0b_tests.py read the incoming BRAIN_VAULT_DIR, then refuse, rc 1, before creating anything, if any of TMPDIR, TEMP, TMP (each by name), tempfile.gettempdir(), or their realpaths, is equal to, inside, or an ancestor of any root in this union, or its realpath:
1. the incoming BRAIN_VAULT_DIR whenever it is set and non-empty (stripped), **with no os.path.exists() gate**: a nonexistent path is still protected;
2. scripts.config.resolve_active_brain_dir() evaluated with BRAIN_VAULT_DIR removed from the environment (then restored), which returns the saved Desktop pointer vault, the installed vault, or <repo>/brain. If this call raises, refuse (fail closed);
3. <repo>/brain, always.
Roots are computed without listing or opening any vault directory. The pointer file is read only through config's own resolver. Comparison uses normcase(abspath) and realpath, as in v3. No path is hard-coded to /tmp. Evaluating (2) with BRAIN_VAULT_DIR unset matters: otherwise the fake BRAIN_VAULT_DIR that the harness sets under TMPDIR would make the guard refuse itself.

**Fake BRAIN_VAULT_DIR after the check (design consequence, found in the prototype).** v3 set BRAIN_VAULT_DIR to a fresh nonexistent path under a new temp dir made by mkdtemp, and ignored it later only because it did not exist. Under rule 1 that nonexistent path is protected, and it lies inside TMPDIR, so the next guard call in the same process or in a child (the suite calls guard() in setUpModule and again through FT.main) refuses. Prototype run 1 showed exactly this: "refused: temp dir .../tmp overlaps vault .../tmp/note-origin-0b-.../no-vault". v4 therefore sets BRAIN_VAULT_DIR to a fresh nonexistent path directly under <repo>, <repo>/.note-origin-0b-novault-<random>, without creating it. It creates no directory. It overlaps a temp dir only when that temp dir is <repo> or an ancestor of <repo>, which already overlaps <repo>/brain, or when the temp dir is inside that nonexistent path, which cannot exist. If a stray file or directory appears at that path, it is harmless and is not removed. **v5 check (43063f13 finding 4, detail (a)):** tearDownModule, which runs after every test, asserts `not any(FT.ROOT.glob(".note-origin-0b-novault-*"))`, so the suite fails if the suite or table ever created that path. No .gitignore line is added. The assertion is appended to the existing tearDownModule line, so it adds 0 lines. G4 and Red-team M13 are re-anchored to this line (same meaning: the fake is not set).

Temp-dir naming for review and gates (item 5): use a sibling temp dir whose name does not start with the clone directory name, e.g. /tmp/rt-tmp-<name>, not /tmp/<clone>-tmp, because wheel_packaging_tests checks assertNotIn(REPO_ROOT, doctor stdout) and REPO_ROOT is a string prefix of /tmp/<clone>-tmp. The strict ancestor rule for /tmp checkouts stays.

Guard cases (method 8) and guard mutants (method 9):
- v3 cases unchanged: TMPDIR/TEMP/TMP x equal/inside/ancestor (9), K2, K3a, K3b, K4-clean.
- V4-PTR (pointer-vault kill, 9110a994 finding 1 repro): fake XDG_STATE_HOME = <d>/state with <d>/state/SecondBrain/security/vault-path.txt containing a fake vault <d>/ptr-vault; BRAIN_VAULT_DIR unset; BRAIN_SECURITY_STATE_DIR unset; TMPDIR = <d>/ptr-vault/in. Must refuse. v3 allowed it.
- V4-PTRLINK: same pointer, TMPDIR = a symlink to <d>/ptr-vault/in. Must refuse (realpath of the pointer root).
- V4-PTR-CLEAN (must-not-fire neighbour): same pointer, TMPDIR = TEMP = TMP = a safe scratch dir outside every root. Must allow, and the subprocess must see a nonexistent fake BRAIN_VAULT_DIR.
- V4-BV0 (v5 fix, 0fb91546 fix 1): create `ST = <d>/safe-tmp` with os.makedirs, where <d> is the fresh guard-case dir under the suite temp dir. ST must lie outside <repo>/brain and outside any pointer vault (it is a sibling of <d>/ptr-vault and of the v3 vault <d>/vault). Set TMPDIR = TEMP = TMP = ST (ST exists), and BRAIN_VAULT_DIR = `<d>/safe-tmp/absent-vault`, a child that is never created. Must refuse (no exists() gate).
  - Why this kills G5 on both /tmp and /workspace clones: ST exists, so tempfile.gettempdir() returns ST and never falls back to /tmp; the result no longer depends on where the checkout lives. Under the real union guard, the nonexistent BRAIN_VAULT_DIR is protected (rule 1, no exists() gate) and lies inside TMPDIR = ST, so the guard refuses, as the case requires. Under G5 (exists() gate put back) the nonexistent BRAIN_VAULT_DIR is ignored; the remaining roots are <repo>/brain and resolve_active_brain_dir() with BRAIN_VAULT_DIR unset, and ST overlaps none of them, so G5 allows and is counted as killed. The v4 form failed on /tmp clones because its TMPDIR did not exist, gettempdir() returned /tmp, and /tmp is an ancestor of /tmp/<clone>/brain, so G5 refused anyway.
  - Gate: the 0b-1a review must run the suite on a /tmp/<clone> checkout and on a /workspace clone, with the outer TMP a sibling whose name does not start with the clone name, and see GUARD_MUTANT_RUNS 6 SURVIVED 0 on both.
- V4-M08 (portable M08 kill): TMPDIR, TEMP and TMP unset; BRAIN_VAULT_DIR = tempfile.gettempdir() computed with those unset. Must refuse, because gettempdir() equals the vault. M08 removes gettempdir() from temps, leaving no temp to compare, so it allows and is killed. Works whether the checkout is under /tmp or /workspace, because it does not depend on the clone path. The Red-team's E1 depends on a /tmp clone.
- Guard mutants, GUARD_MUTANT_RUNS 6: G1 ancestor (TMPDIR-ancestor), G2 realpath (K2), G3 by-name TEMP/TMP (K3a, K3b), G4 fake not set (K4-clean), G5 re-adds the exists() gate on BRAIN_VAULT_DIR (V4-BV0), G6 drops resolve_active_brain_dir() from the union (V4-PTR, V4-PTRLINK).
- The installed vault is covered by root 2 whenever config returns it (wheel install without pointer). On an editable checkout config never returns it, so no separate case is written; stated here, not claimed as tested.

## 5. Generated test, new named cases and exact counts

All v3 cases keep their names and meaning. New cases use new V4- names. Table cases run in method 6; guard cases in method 8.

| New case | Input | Expected on real table | Kills | Part |
|---|---|---|---|---|
| V4-M04 | candidate search0 owner_note -> owner_import (owner swap), --expect changed=1,down=0,families=86 | rc 0 | M04 search0 dropped from changed | 0b-1b |
| V4-M05 | candidate w0 = ["origin: unknown"] only, --expect changed=1,down=0,families=86 | rc 0 | M05 w0 writes counted | 0b-1b |
| V4-M16a | candidate err1 = "boom" | rc 1 **and load failure asserted** (no RESULT line) | M16 err1/err2 check removed | 0b-1b |
| V4-M16b | base err2 = "x" | rc 1 **and load failure asserted** (no RESULT line) | M16 | 0b-1b |
| V4-M17a | meta err_values = 1 on file 4 (off candidate) | rc 1, load failure | M17 meta err counts ignored | 0b-1b |
| V4-M17b | meta edit_errors = 2 on file 2 (off base) | rc 1, load failure | M17 | 0b-1b |
| V4-M17c | meta err_values = "0" (string) on file 3 | rc 1, load failure | M17 | 0b-1b |
| V4-M19 | --expect-limit 21=9,30=9,103=9 on unchanged files | rc 1 | M19 --expect-limit ignored | 0b-1b |
| V4-M19n | neighbour: --expect-limit 21=0,30=0,103=0 on unchanged synthetic files | rc 0 | must-not-fire for the LIMIT check | 0b-1b |
| V4-M20 | 1,136 shapes named g{i%77}_hid{i} + outside_a..d = 81 families (checked with Python), --expect changed=0,down=0,families=86 | rc 1, prints families=81 | M20 families fixed at 86 | 0b-1b |
| V4-EXP | --expect changed0,down=0,families=86 (no "=") | rc 1, FAIL line, no traceback | item 4 malformed --expect | **0b-1b (moved from 0b-1a)** |
| V4-M08 | see section 4 | refuse | M08 gettempdir() dropped | 0b-1a |
| V4-PTR | see section 4 | refuse | guard without resolve_active_brain_dir (pointer vault) | 0b-1a |
| V4-PTRLINK | see section 4 | refuse | same, via realpath | 0b-1a |
| V4-PTR-CLEAN | see section 4 | allow | must-not-fire neighbour | 0b-1a |
| V4-BV0 | see section 4 (v5 fix) | refuse | G5 exists() gate | 0b-1a |

M16 load-failure assertion (43063f13 finding 3): V4-M16a/b are col "load". case() asserts rc == 1 and `assertNotIn("RESULT", out)`. main() prints the RESULT line only after all four files load, so no RESULT line means the table stopped during load (or earlier, in the guard or argument parse, which these inputs do not trigger). With the err1/err2 check removed, M16 exits 1 but prints RESULT with changed=1, so the assertion fails and M16 is killed. An rc-only check would let M16 survive. The 0b-1b PR gate must confirm the kill is behavioural.

GENERATED_CASES derivation, term by term:
- v3 terms: F01-F26 26 + C19 1 + C14,C15 2 + N 11 + C00-C18 19 + guard 9 + K2 1 + K3a 1 + K3b 1 + K4-clean 1 = 72
- new guard cases (0b-1a): V4-PTR, V4-PTRLINK, V4-PTR-CLEAN, V4-BV0, V4-M08 = 5
- new table cases (0b-1b): V4-M04, V4-M05, V4-M16a, V4-M16b, V4-M17a, V4-M17b, V4-M17c, V4-M19, V4-M19n, V4-M20, V4-EXP = 11
- **0b-1a: 72 + 5 = 77.** **0b-1b: 77 + 11 = 88.** (v4 had 0b-1a 78 because it included V4-EXP.)
- The novault assertion is a check inside tearDownModule, not a generated case; it is not counted in GENERATED_CASES, and it is counted in lines (0 extra lines).
- WRONG_TABLE_RUNS: T1-T8 x 2 modes = **16**, SURVIVED 0 (unchanged, both parts).
- GUARD_MUTANT_RUNS: G1-G6 = **6**, SURVIVED 0 (both parts).
- Entrypoint: testsRun == 9 unchanged; N asserted exactly.

### Red-team 30-mutant set: coverage (behavioural kills; a table-pin failure alone is NOT a kill)

| Mutant | Killed by |
|---|---|
| M01 drop recompute | C04, C18, C19 |
| M02 trust meta | C04, C18, C19 |
| M03 ignore search0 everywhere | F11 |
| **M04** search0 not in changed | **V4-M04** |
| **M05** count w0 writes | **V4-M05** |
| M06 guard drop TEMP | TEMP-equal/inside/ancestor, K3a |
| M07 guard drop TMP | TMP-equal/inside/ancestor, K3b |
| **M08** guard drop gettempdir | **V4-M08** (portable) |
| M09 guard drop ancestor | TMPDIR/TEMP/TMP-ancestor |
| M10 guard drop realpath | K2 |
| M11 guard drop inside | TMPDIR/TEMP/TMP-inside, K2 |
| M12 guard ignore env vault | TMPDIR/TEMP/TMP cases, K2, K3a, K3b (anchor changes with rule 1; re-anchor to the new env-vault term, same meaning) |
| M13 guard no fake vault | K4-clean (anchor changes with the fake path; re-anchor) |
| M14 swallow ERR | F14, C12 |
| M15 swallow e1/e2 | F15, C13 |
| **M16** swallow err1/err2 | **V4-M16a, V4-M16b** |
| **M17** ignore meta err counts | **V4-M17a, V4-M17b, V4-M17c** |
| M18 expect mismatch rc 0 | F01, F02, F16, F24, C02, C14 |
| **M19** ignore --expect-limit | **V4-M19** |
| **M20** families constant | **V4-M20** |
| M21 drop label loss | F07 |
| M22 drop write raise | F06 |
| M23 no CR strip | equivalent (Red-team: .strip() already removes a trailing CR); not counted as a survivor |
| M24 drop master pins | F19, C03 |
| M25 drop mode position | C09 |
| M26 drop down | F02, C02, N09 |
| M27 reader always ignored | C14 |
| M28 compare "in" column | C16, N02 |
| M29 unknown not counted | F12 |
| M30 counts hash not checked | C18 |

Gate: at the final sha, apply the 30 replacements of redteam mutants.json (re-anchored only where v4 changed the anchor, reported) and run the suite with the table pin updated to the mutant, so only behavioural failures count. Required: 29 behavioural kills + M23 equivalent = 0 non-equivalent survivors. V4-EXP moves to 0b-1b in v5; its kill mapping is unchanged. Prototype status: the suite logic passed on the unmutated prototype (only the blank pins failed). A prototype mutant run with blank pins made every mutant, and the baseline, fail the pin test, so it cannot separate pin kills from behavioural kills; a follow-up run that re-pinned each mutant did not complete. So the mapping above is by case design, and behavioural kills are UNVERIFIED until the gate run at the PR sha.

## 6. Gates (fixed now; no result recorded) and PR body blockers

At the final sha, repo root, fake-world env exported first (fresh dir under /workspace/brain-builder-scratch/fw, never /tmp), PYTHONPATH=$PWD, PYTHONDONTWRITEBYTECODE=1, TMP a new empty sibling dir named so it does not start with the clone dir name:
- git diff --stat cd3eac918847b1add699949b65e103e9ba522d56 -- scripts/ second_brain/: only test_all.py, system_safety_tests.py, new note_origin_0b_tests.py (0b-1b: only note_origin_0b_tests.py and test_all.py description).
- uv run --frozen python buildlog/measurements/note-origin-corpus.py --check: rc 0.
- uv run --frozen python buildlog/measurements/note-origin-outcomes.py sympy $TMP/m.sympy.json --expect; same off $TMP/m.off.json; repeated as m2; reverse order off first: rc 0 each. External recompute of J(rows) and J(counts) from all 6 files: da0f550d...5d84 and 2d18d677...588c.
- uv run --frozen python buildlog/measurements/note-origin-wrong-runners.py "$(uv run --frozen which python)": rc 0, MUTANT_RUNS 11 SURVIVED 0.
- uv run --frozen python buildlog/measurements/note-origin-family-table.py $TMP/m.sympy.json $TMP/m.off.json $TMP/m2.sympy.json $TMP/m2.off.json --expect changed=0,down=0,families=86: rc 0.
- Pointer repro, fake world only: fake XDG_STATE_HOME pointer to a fake vault, BRAIN_VAULT_DIR unset, TMPDIR inside the fake vault: suite and table exit 1 with "refused", and no file is created in the fake vault.
- uv run --frozen python scripts/note_origin_0b_tests.py (the **direct gate run**): rc 0, "Ran 9 tests", OK; 0b-1a: GENERATED_CASES 77, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 6 SURVIVED 0; 0b-1b: GENERATED_CASES 88 and the same wrong-table and guard counts; no skip, expected failure or unexpected success. **The printed count lines are taken from this direct run.** test_all hides suite stdout on PASS, so CI logs show only PASS and are not the source of the counts (43063f13 finding 5).
- G5 portability: run the direct gate on a /tmp/<clone> checkout and on a /workspace clone; GUARD_MUTANT_RUNS 6 SURVIVED 0 on both (0fb91546 fix 1).
- Novault: after the direct run, `git status --short` shows no `.note-origin-0b-novault-*`, and the suite's own tearDownModule assertion passed (52cd9d69 (2) verification check).
- Red-team 30-mutant behavioural run (section 5): 0 non-equivalent survivors (0b-1b only). The M16 kill must come from the load-failure assertion.
- Layout: section 5 key sets of v3 equal those of $TMP/m.sympy.json.
- uv run --frozen python scripts/test_all.py: all pass, 49 suite ids.
- Python 3.11, 3.12 and 3.13; twice on 3.12 with cmp. git clone -c core.autocrlf=true: new files LF, suite passes.
- Size: three-dot numstat against the PR base, exclusions as section 2; <= 300 (0b-1a target <= 290).
- buildlog.py check: 0 problems.
- **Windows is NOT MEASURED** (backslash and letter-case vault-path handling, and the Windows temp variables) until windows-latest CI runs; no Windows claim is made.

PR body, blocking FINAL (item 3): must state (1) the named self-edit LIMIT (runner R3 with re-pin survives; -m unittest bypasses __main__); (2) the X_err_swallow runner-level deferral (card v3 section 7); (3) the hygiene disclosure (v3: one read-only git batch ran without the fake env; plus any new one); (4) the sdist delta, measured at the final sha (v3 measured +3 files, +16,997 B: 4,368,903 -> 4,385,900, 974 -> 977 entries); (5) the row key-set LIMIT; no "row shape" claim; (6) for 0b-1a, that DE-20 on the Red-team 30 is not claimed and 0b-1 is not complete; (7) for 0b-1a, that M04, M05, M16, M17, M19, M20 remain open until 0b-1b, and that V4-EXP is tested in 0b-1b; (8) that the count lines come from the direct gate run and Windows is NOT MEASURED; (9) that both module docstrings were removed to save lines.

## 7. Duties carried from earlier rulings (unchanged from v3)

- a34f5327: exact counts; vault refusal incl. test under test_all; column semantics and C19; self-pin and named LIMIT.
- 69c29e5b: master-against-master not vacuous. M25 runtime spy: 0b-2.
- 1e949a23: wiring as test infrastructure; self-edit LIMIT; three-dot count; --expect both modes.
- bddbb4be: dict rows kept; P2b, P5c, P1b named LIMITs.
- 06d758a2: CRLF via .gitattributes and normalisation; argument guard; sdist growth declared; external recompute mandatory.
- 49bc0545: LIMIT-count output here; reconciliation, strip-written shapes, fixed rows, LIMIT text: A1a-2a/2b. Spy probe evidence: 0b-2.
- 4d356f90: runtime spy, backstop, computed-name caller: 0b-2.
- e4803605: no product file; master-against-master gate with 0 changed; table frozen once merged.
- X_* (L-0100): X_expect_ignored covered by external recompute, named LIMIT. X_err_swallow and X_edit_marker_skip exercised at table level by T6 with F14/F15, C12/C13; runner-level duty open until later parts add real error or edit-failure cases.

## 8. Split and handoff to 0b-2 (unchanged)

- 0b-2 card, after 0b-1 merges (after 0b-1b): note-origin-mutants.py with pre-check, runtime caller spy (4d356f90), AST backstop, --self-check, Windows-safe temp cleanup, the same vault refusal and guard mutants, tests wired into the 0b suite, spy probe evidence (49bc0545 condition 6). Forecast about 120-160 lines.
- 0b-1 claims no M25, spy or harness gate. 0b-2 may extend scripts/note_origin_0b_tests.py only as a stated, counted change with the self-pin updated and the entrypoint counts (testsRun, GENERATED_CASES) updated in its card. A1a-1 starts only after 0b-2 merges.

## 9. Stated limits

- v3 section 9 limits unchanged (sympy-mode proof, P2b, P5c, P1b, freeze self-edit, CI hashes only, dict rows, X_* equivalents, DE-05 class, Windows backslash/case NOT MEASURED, family regex, sdist).
- New: row key sets not checked (LIMIT, item 4).
- New: the installed vault is protected only when resolve_active_brain_dir() returns it.
- New: both module docstrings are removed in 0b-1a to save lines; the named LIMITs they mentioned stay in the PR body disclosures.
- New: a same-user process can change the pointer file or environment after the check (DE-05 class).

## 10. Kill condition

After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
