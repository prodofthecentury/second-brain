# Hypothesis card A1-0b-2: mutant harness, runtime caller spy, AST backstop, --self-check and harness vault guard (measurement only; write BEFORE any code)

- Card id: H-20261224-note-origin-a1-0b-2
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- Status: card only. No code, no push, no pull request, no merge, no ledger entry. Not a merge licence. Base: master 16ec9d0698c05f2113ac27070452a7decec2d681 (Merge pull request #192, 0b-1b at dd9f136e, merged 25 Dec 2026 03:37 NZDT; parents 9fde568f and dd9f136e; tree c2398f4c, equal to the dd9f136e tree). Branch builder/note-origin-a1-0b-2. To be sent to Brain Red-team for pre-code review before any code.
- Source: local draft 74f31e03 (branch draft/note-origin-0b-2-card, card sha256 009e498187808cedfac9bd08e32df5686314814d5d6ea58cb001625f680b6f35, 68 lines, based on 9fde568f, marked "not the card commit of record"). Re-cut here on 16ec9d06 with the draft banners removed and every fact re-checked. The draft branch is untouched.
- Sequencing: 0b-1b, then **0b-2**, then A1a-1, then A1a-2a, A1a-2b, then A2 (52cd9d69 (1); dd8af69e; e4803605; card v5 sections 0 and 8). The block in 52cd9d69 (1) and card v5 line 90 is lifted: 0b-1b is on master. A1a-1 starts only after 0b-2 merges (card v5 line 233).
- Prior attempts checked (fresh fake-world env, at 16ec9d06): buildlog.py check "105 entries, 0 problems". Search "note-origin mutants": L-0100, L-0105. Search "0b-2": L-0105. Search "mutant harness": L-0070, L-0072, L-0073, L-0079, L-0080, L-0082, L-0083, L-0092, L-0093, L-0099, L-0100, L-0101, L-0105. Search "caller spy" and "spy": no entries. L-0105 (0b-1a) says do not start 0b-2 until 0b-1b merges with kill cases for X1, X2, X3, X5, X6, X7 and both LOW fixes: met, since 0b-1b (dd9f136e) is merged as #192. No ledger row for 0b-1b exists yet (last id L-0105). DE-04, DE-05, DE-12, DE-14, DE-17, DE-18, DE-20, DE-21, DE-22, DE-23, DE-24 and PP-04, PP-06, PP-07, PP-08, PP-09, PP-10, PP-14 apply. PLAN.md has no note-origin step; no gate is invented or loosened.
- Scope, card v5 section 8: "note-origin-mutants.py with pre-check, runtime caller spy (4d356f90), AST backstop, --self-check, Windows-safe temp cleanup, the same vault refusal and guard mutants, tests wired into the 0b suite, spy probe evidence (49bc0545 condition 6). Forecast about 120-160 lines."

## 0. Rulings and inputs (sha256 re-checked 25 Dec 2026)

| Ref | File | sha256 |
|---|---|---|
| card v5 (0b-1a, merged) | buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v5.md at 16ec9d06 | c2c47f275f9e2269600f588b53ce921cc308b63f1cdddc92966538cdf63d7359 |
| card v2 0b-1b (merged in #192) | buildlog/cards/H-20261218-note-origin-a1-0b-1b.md at 16ec9d06 | fd9ffd7c2a955360cb0ed1737cd7fe8c7af41c711434dd1eb83dd6bccf3d6b91 |
| dd8af69e (split 0b-1 / 0b-2) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v2-c5001310.md | dd8af69e3fe90539c6563b69e58ab38293b3567f0bcb87451812c9a60c922204 |
| 36934541 (fail-closed union guard) | /workspace/second-brain-specs/ruling-pr183-d10eea6c-redteam-stop.md | 369345414fcdb9668d77f442b43940072fb03604aa602f799dd92b5bc704b899 |
| 52cd9d69 (0b-2 waits for 0b-1b merge) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560.md | 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5 |
| 0fb91546 (sequencing; counts from the direct run) | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560-stop.md | 0fb91546d2b6d8299100dd429eb6dc70c14c97abf0c92fdda9a8c707a8d9ea2d |
| 4d356f90 (pre-check, runtime spy, AST backstop, computed-name caller) | /workspace/second-brain-specs/ruling-note-origin-0b-m25-precheck.md | 4d356f90a0e5846e69bcdb12773c30ec32293d460fb17877b88a05f602fd4783 |
| 49bc0545 (condition 6: spy probe evidence in the 0b PR) | /workspace/second-brain-specs/ruling-note-origin-a1a2-limit-counts.md | 49bc05459d117e7b15abe8e3672198d4be95ec96db0e7e98f7cd43be5a7f1150 |
| e4803605 (no product file; frozen harness; exact counts before code) | /workspace/second-brain-specs/ruling-note-origin-a1-split-draft-reader-rule.md | e4803605eeb0acfb617c249bfac0cbd7b249d00b2ced0a06d100c319bb3c26eb |
| Builder pre-split draft (uncommitted, 17 Dec) | /workspace/brain-builder-scratch/note-origin-reader/split-draft/DRAFT-H-20261217-note-origin-table-mutants.md | 2382de0a2f139e64bed1d53110be668a01e841d5fc08e8430daeddfdc77b8eec |

## 1. Hypothesis (one sentence)
If buildlog/measurements/note-origin-mutants.py is committed with a per-part mutant list (the 0b-2 list empty), a pre-check that refuses any mutant with no changed recorded outcome and no new caller, a runtime spy on read_recorded_origin over the full outcome-runner run, an AST backstop that cannot decide on its own, --self-check, Windows-safe temp cleanup and the same fail-closed union vault refusal as the 0b table, with its tests wired into the 0b suite, then on master `--self-check` exits 0 (no-op mutant refused, owner_note default mutant shows a changed shape), the harness exits 0 only when every mutant ran, passed the pre-check, reported the declared test count and 0 survived, the direct suite run gives exactly the section 4 counts, and no product file changes.

## 2. Files (proposed) and design decisions that fix the counts
- New: buildlog/measurements/note-origin-mutants.py (absent at 16ec9d06). Already covered by `.gitattributes` line `buildlog/measurements/note-origin-*.py text eol=lf`, so no .gitattributes change.
- Changed, stated and counted: scripts/note_origin_0b_tests.py (3 new test methods, SELF_SHA256 updated, entrypoint assertions updated), and the scripts/test_all.py description line for note_origin_0b_tests (1 line changed = 2 counted). No new suite: expected_suites stays 49 (49 at 16ec9d06).
- Per-part mutant lists live inside note-origin-mutants.py as one dict keyed by part, empty for 0b-2 (proposed answer to open question 4). A later part that adds its list changes the harness file, which is a stated, counted harness change under e4803605.
- Vault guard: the harness loads buildlog/measurements/note-origin-family-table.py by path and calls its `guard()` (TABLE_SHA256 f587bff71791562da9ed254dd5ac0192af2c9b39e8ddb1862a8c9a498ecd6d16, unchanged). It does not copy the guard, so there is one union guard and the table file is not edited.
- No product file: `git diff --stat 16ec9d06...HEAD -- scripts/` shows only scripts/note_origin_0b_tests.py and scripts/test_all.py; every other file under scripts/ byte-identical (e4803605).

## 3. Required behaviour (from the rulings)
1. **Pre-check (4d356f90):** no mutant is exempt. Runs the A1-0a outcome runner (sympy mode) on the clean tree and on the mutant copy and requires at least one shape with a changed recorded outcome, reader column included. A new caller of read_recorded_origin counts as a changed input. Each replacement must match exactly once.
2. **Runtime spy (4d356f90):** when the tree's notes_store defines read_recorded_origin, the pre-check run wraps it in a spy that counts calls over every shape, through parse_note, update_note and every entry point the runner drives. At 16ec9d06 read_recorded_origin occurs 0 times in scripts/notes_store.py, so the spy is not installed and --self-check is unchanged. On clean A1a-1 the count must be 0; M25 and M27 must show at least 1.
3. **AST backstop (4d356f90, PP-14):** *.py only, never __pycache__, AST not grep; named as a backstop; cannot pass or refuse a mutant alone.
4. **Computed-name caller:** M27 in the A1a-1 list adds the caller through getattr or a split string; the harness prints spy count and backstop hits so the evidence shows whether the scan alone misses it.
5. **Spy probe evidence (49bc0545 condition 6):** the PR carries the Builder probe (scratch probe_m25_spy.py: clean 0; M25 10,064; M27a 10,064; M27b 10,064 calls; 0 outcomes changed; backstop hits M25 1, M27a 0, M27b 0; Builder figures, UNVERIFIED) for the Overseer to reproduce.
6. **--self-check on master:** built-in no-op replacement refused (no changed shape); `_record_from_text` default `or "owner_note"` -> `or "unknown"` (scripts/notes_store.py line 296 at 16ec9d06) shows a changed shape.
7. **Part run:** `note-origin-mutants.py <part>` copies the repo to a temp dir per mutant, applies it, pre-checks it, runs the part's test module and requires "Ran N tests", N as declared, and a failure. Exits 0 only if mutants run equals the list length, every pre-check found a changed shape or a new caller, every run reported N tests, and 0 survived. Unknown part or bad arguments: non-zero.
8. **Vault guard:** calls the table's fail-closed union guard (36934541) before any copy or temp dir. The 0b-1b lessons apply to the harness tests: pin TMPDIR/TEMP/TMP to a created dir; build expected refusal paths with the same normcase and realpath the guard uses; read gettempdir only inside the environment the guard runs in.
9. **Windows-safe temp cleanup:** every temp copy is removed even when a mutant run fails or raises; NOT MEASURED on real Windows until windows-latest CI.
10. **Frozen harness (e4803605):** any change to corpus, runner, table or harness is counted, stated, and accompanied by a rerun of the master-against-master table at that sha.

## 4. Gates (fixed now; post-0b-2 counts are PROPOSED from the section 2 design, not measured)
- **Baseline at 16ec9d06**, direct run `/workspace/sb-ledger-hardening-v3/.venv/bin/python scripts/note_origin_0b_tests.py` in a fresh fake world, Python 3.13.5, SymPy 1.14.0 on and SymPy blocked in-process: rc 0 both, **Ran 9 tests**, **GENERATED_CASES 96**, **WRONG_TABLE_RUNS 16 SURVIVED 0**, **GUARD_MUTANT_RUNS 13 SURVIVED 0** (UNVERIFIED). SELF_SHA256 33d3cb9e1437d0bb7ecb6cad4619c0a16a4ce8d57bc1023e0a14b070de193e80. scripts/test_all.py describes "96 generated cases, 16 wrong-table and 13 vault-guard mutant runs".
- **Direct suite run after 0b-2** (proposed): rc 0, **Ran 12 tests**, OK, **GENERATED_CASES 96**, **WRONG_TABLE_RUNS 16 SURVIVED 0**, **GUARD_MUTANT_RUNS 13 SURVIVED 0**, plus new lines **HARNESS_GUARD_CASES 26**, **HARNESS_GUARD_MUTANT_RUNS 12 SURVIVED 0**, **HARNESS_CHECK_RUNS 6 SURVIVED 0**. Derivation:
  - testsRun 12 = 9 + 3: test_10 harness pins, --self-check and empty 0b-2 part run; test_11 harness guard cases; test_12 harness guard mutants and harness check mutants.
  - GENERATED_CASES 96 unchanged: it keeps counting table and table-guard cases only (70 + 26). Harness runs are counted on their own lines, as WRONG_TABLE_RUNS and GUARD_MUTANT_RUNS already are.
  - HARNESS_GUARD_CASES 26 = the 26 guard cases of the 0b suite (9 TMPDIR/TEMP/TMP x equal/inside/ancestor, K2, K3a, K3b, K4-clean, V5-X1, V5-X2, V5-X3, V5-X5, V5-X6, V5-X6n, V5-X7, V5-PROFILE, V4-PTR, V4-PTRLINK, V4-PTR-CLEAN, V4-BV0, V4-M08), each run against the harness entry point under the same envs, with the same exact-message checks.
  - HARNESS_GUARD_MUTANT_RUNS 12 = the 12 table-guard mutants G1-G6, X1, X2, X3, X5, X6, X7, applied to the table file inside the harness's copy and run through the harness guard cases. P1 is not repeated: it mutates the suite's own fixture code, not the guard.
  - HARNESS_CHECK_RUNS 6 = six mutants of the harness itself, each killed by a named test: H1 pre-check accepts a mutant with no changed shape and no new caller; H2 a surviving mutant still exits 0; H3 a kill run with the wrong "Ran N tests" still counts as killed; H4 a replacement matching 0 or 2 times is applied anyway; H5 the harness skips the guard call; H6 temp copies are left behind when a mutant run fails.
  - No skip, expected failure or unexpected success. The entrypoint exits 0 only on these exact counts.
- `python buildlog/measurements/note-origin-mutants.py --self-check`: rc 0, with both built-in results printed. `python buildlog/measurements/note-origin-mutants.py 0b-2`: rc 0, MUTANTS_RUN 0 SURVIVED 0.
- Master-against-master family table: --expect changed=0,down=0,families=86, rc 0.
- note-origin-corpus.py --check; note-origin-outcomes.py sympy/off --expect; external recompute of rows_sha256 and counts_sha256 (L-0100).
- python3 buildlog/tools/buildlog.py check: 0 problems.
- Clones under /tmp, /var/tmp, /workspace; core.autocrlf=true clone; Python 3.11, 3.12, 3.13; both SymPy modes; same counts.
- windows-latest CI must pass. Lesson from 0b-1b: run the candidate on a throwaway branch with a temporary draft PR before the gated push, because a draft PR matches pull_request CI exactly (the method used for 0b-1b, draft PR #191).
- Size: counted = `git --no-replace-objects diff --numstat 16ec9d06...HEAD`, added + deleted, excluding buildlog/cards/*, buildlog/ledger/entries.jsonl and buildlog/LEDGER.md; <= 300. Card v5 forecast about 120-160 (FORECAST).

## 5. Disclosures and non-claims
- All local numbers UNVERIFIED. The section 4 post-0b-2 counts are proposed gates, not results. Windows behaviour NOT MEASURED until CI. SymPy mode proves only import. No DE-20 claim beyond what 0b-1b established. Spy behaviour on a real A1a-1 tree cannot be measured until A1a-1 exists. No ledger entry in the card PR.

## 6. Open questions for the Overseer / Red-team
1. May the 0b-2 card be committed before the 0b-1b ledger row is recorded? No ruling found. This card is committed locally on that basis; it is not pushed.
2. Post-0b-2 counts: proposed in section 4 from the section 2 design. They need Red-team agreement before code; if the design changes in review, the counts change only by a new card.
3. Must the harness tests repeat the Windows regression simulations from 0b-1b fix rounds 1 and 2? Proposed: no. The harness calls the same table guard, and test_9 already reruns every guard case under the simulated Windows patches. The harness guard cases (26) run under the normal environment only. Reviewers may require the simulated pass, which would not change the counts unless they ask for it to be counted.
4. Where the per-part lists live: proposed inside note-origin-mutants.py (section 2).
5. PR #190: GitHub reports state closed and merged=true (merged_at 25 Dec 2026 03:37:52 NZDT, merge_commit_sha f0a05f24, the PR head). Master itself has no merge commit for #190; f0a05f24 reached master as an ancestor of dd9f136e through the #192 merge 16ec9d06. Noted for the record; nothing is changed.

## 7. Kill condition
After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
