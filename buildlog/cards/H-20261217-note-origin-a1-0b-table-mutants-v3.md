# Hypothesis card A1-0b-1 v3: note-origin family table and its generated test (measurement only; write BEFORE any code)

- Card id: H-20261217-note-origin-a1-0b-table-mutants-v3
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- Status: card only. No code, no push, no pull request, no merge. Not a merge licence. Base: master 740c7c2e0db0af11f0be7fb1a43b4133f00168da (git fetch origin master, re-checked before writing; PR #182 / L-0101 not merged).
- Successor to card v2 c500131077cfa5bfe09b3a8edc8bb1ef1813adaa (buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v2.md, sha256 9e7d2e5413cb75a2b78a553288e5257a464a8b36e294287af41a37ca543b6d6f) and card v1 fc2704f50b49a9383414fbc178a76b2f3218c6f9 (sha256 c10e95419349f0e88780245aa419c26ea220d7fd2b68836f4483dc3da5ae2fe3). Both stay STOPPED and are not edited.
- Declared split, approved by dd8af69e: this card is 0b-1 (family table + generated CI suite). 0b-2 (mutant harness, runtime spy, AST backstop, --self-check, harness vault guard) gets its own card. 0b-1 may merge before the 0b-2 card exists. 0b-1 claims no M25, runtime-spy or mutant-harness gate; A1a-1 and later parts wait for 0b-2.
- The v3 design choices below (G3 option a, the skip-fails entrypoint form, the /tmp sibling rule) follow the options dd8af69e allows; they are card design choices, not owner decisions.
- Prior attempts checked: buildlog.py check "100 entries, 0 problems" on 740c7c2e. Search "note-origin": L-0100. Prior 0b attempts: v1 fc2704f5 and v2 c5001310, both STOPPED. DE-04, DE-05, DE-12, DE-14, DE-17, DE-20, DE-21, DE-22, DE-23, DE-24; PP-04, PP-06, PP-08, PP-09 apply.

## 0. Rulings on this subject (sha256 re-checked before writing, all in /workspace/second-brain-specs/)

| Ref | File | sha256 |
|---|---|---|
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

- Suite allowance: no separate file; section 3 of a34f5327 approves wiring into test_all (+5), pin 48 -> 49 (+1) and .gitattributes (+1) for DE-23, and keeps the 300 cap counting those files.
- Ledger L-0100 (0a v2 WORKED; do_not_retry_unless: every later note-origin gate reruns --expect in both modes and recomputes rows_sha256 and counts_sha256 from the written JSON). L-0101 (PR #182) is not on master; if it merges first, the implementation merges master up with a plain merge before measuring.
- Repro bundles: v1 redteam-card-note-origin-a1-0b-fc2704f5-repro/SHA256SUMS.txt 2e90391c4aa29a10921d7829f0ed74204cd3096c315e96770d6d911044da9989; v2 redteam-card-note-origin-a1-0b-v2-c5001310-repro/SHA256SUMS.txt 7c513e11d3944b00a01d5bc23dea6961092fa0caa6f30874e5426b56cbba650e; v2 delta template 5463a9689637c85d5041aaceadf8b86f17920d7c56e117a332c83859eadc5643.

### dd8af69e items and 19b795d7 findings, and where v3 closes each

| Item | v3 closure |
|---|---|
| dd8af69e 1 / 19b795d7 finding 1 (BLOCKER): G3 equivalent | Option (a): two new guard cases, K3a and K3b, where TMPDIR is safe and TEMP or TMP is inside the vault; G3 is killed by both (section 4). GUARD_MUTANT_RUNS stays 4. |
| dd8af69e 2 / finding 2 (BLOCKER): GENERATED_CASES arithmetic | 72, with the full term-by-term derivation (section 5). |
| dd8af69e 3 / finding 3 (REQUIRED): no named skip enforcer | The file's own __main__ runs TextTestRunner and exits 1 on failure, wrong count, or any skip, expected failure or unexpected success; test_all and section 6 call it (section 5). |
| dd8af69e 4 / finding 4 (REQUIRED): /tmp checkout refused | Strict ancestor rule kept; checkouts under /tmp/<clone> run with TMPDIR set to a sibling such as /tmp/<clone>-tmp (section 4). |
| finding 5 (Low): split differs from example | Resolved by dd8af69e: split order approved, 0b-1 may merge first. |
| 19b795d7 threat route 7 (Minor): synthetic files not checked against the real 0a layout | New layout check in method 1: key sets of the synthetic files must equal those of the committed real master outputs' layout, taken from the 0a runner at the gate (section 5). |
| 19b795d7 threat route 3: printed counts depend on the suite | The entrypoint checks testsRun; GENERATED_CASES, WRONG_TABLE_RUNS and GUARD_MUTANT_RUNS are asserted inside the suite, which is self-pinned; the gate greps the printed counts (section 6). |
| 19b795d7: G4 not prototyped | G4 killing case named (K4); measured at the PR sha. |
| 19b795d7: Windows backslash and case paths NOT MEASURED | Kept as NOT MEASURED on Windows; CI windows-latest runs the suite, and the PR reports it. |

## 1. Threat model first: the 15 vacuous-pass routes of 5bc05bd1

| # | Route | How v3 closes it, and where |
|---|---|---|
| 1 | Suite not wired into test_all or the pin | 0b-1: section 2 wiring (a34f5327 section 3). |
| 2 | Skip or expected failure still gives rc 0 | 0b-1: the __main__ entrypoint exits 1 unless testsRun == 9 and skipped, expectedFailures, unexpectedSuccesses are empty (section 5). |
| 3 | Table does not match real code paths; loose columns | 0b-1: exact JSON columns; writes count w1/w2 only (section 3); synthetic layout checked against the real 0a layout. |
| 4 | Mutants that do not change an input | 0b-1: each of T1-T8 must change behaviour on its killing case, else refused. Harness pre-check: 0b-2. |
| 5 | Hash not recomputed; T2/T3 kill case | 0b-1: table recomputes both hashes; C19 (wrong meta, unchanged rows) gives rc 1 and kills T2 and T3. |
| 6 | Decline-everything | 0b-1: unmutated table exits 0 on master-against-master and every must-not-fire case. |
| 7 | Stdout injection | Named LIMIT P1b; JSON files and entrypoint result are authoritative. |
| 8 | .pth or subprocess off-mode evasion | Named LIMIT P5c. |
| 9 | atexit or sys.exit rc faking | Named LIMIT P2b; external recompute and diff review. |
| 10 | Missing rows | 0b-1: len(rows) == 1136 counted from rows; C06, C07. |
| 11 | SymPy off-mode | 0b-1: both modes compared, rows identical; stated limit. |
| 12 | Cross-mode cache | 0b-1: fresh output paths; gate runs sympy,off and off,sympy and requires identical hashes. |
| 13 | Wrong-table runs fewer than declared | 0b-1: WRONG_TABLE_RUNS == 16. |
| 14 | Escape to the real vault | 0b-1 for table and test (section 4), with G1-G4 each killed by a named case; harness: 0b-2. |
| 15 | 0b test edited to pass | 0b-1: self-pin with CRLF normalisation; self-edit named as the 0a LIMIT class. |

## 2. Hypothesis and files

Hypothesis: if the family table checks every input file's integrity itself and a wired generated test with exact counts, a skip-fails entrypoint and killable guard mutants exercises every column and kills 8 seeded wrong tables, then master-against-master and later candidate comparisons exit 0 only on the exact expected result, in both SymPy modes, and no wrong table passes.

| File | Change | Forecast (low-high) |
|---|---|---|
| buildlog/measurements/note-origin-family-table.py | CLI and argument guard 12; load and integrity 26; family regex 4; column semantics 40; LIMIT counts 12; compare-outside-reader 2; vault guard 12; output and exit 12 | 120 (105-140) |
| scripts/note_origin_0b_tests.py | pins, self-pin and layout check 16; synthetic builder 14; generated cases 30; wrong tables 22; guard cases incl. K3a, K3b, K4 18; guard mutants 10; __main__ entrypoint 8 | 118 (100-142) |
| scripts/test_all.py | one SUITES entry "note_origin_0b_tests" running the file directly | 5 (5-5) |
| scripts/system_safety_tests.py | expected_suites adds "note_origin_0b_tests", 48 -> 49 | 1 (1-1) |
| .gitattributes | scripts/note_origin_0b_tests.py text eol=lf | 1 (1-1) |
| Total | | 245 (212-289) |

Top of range 289 <= 300, margin 11. Red-team 19b795d7 estimated 217-287 for v2; v3 adds about 2-4 lines (K3a/K3b, layout check), so the honest top is 289. FORECASTS, not results. If the counted diff passes 300, stop and split again; never cut tests.
Not touched: the 4 frozen 0a files, scripts/notes_store.py and all product files, gates, frozen ids, harness, scorer, pinned env, sealed data, ci.yml (CI runs test_all at ci.yml line 132).

## 3. Family table (unchanged from v2, which Red-team confirmed: master-against-master exits 0)

note-origin-family-table.py <base sympy.json> <base off.json> <cand sympy.json> <cand off.json> --expect changed=N,down=N,families=N [--expect-limit 21=N,30=N,103=N] [--compare-outside-reader] [--master-pins]

- Argument guard: exactly 4 positional paths, one --expect, optional flags as listed; missing, extra, unknown or dash-leading arguments: usage line, rc 1.
- Input checks per file, rc 1 on failure: parses; rows is a dict (C08); len(rows) == 1136 counted from rows (C06, C07); recomputed sha256 of J(rows) and J(counts) equals meta (J = json.dumps ensure_ascii=True, sort_keys=True, separators=(",",":")) (C01, C18, C19); with --master-pins, and for both base files in the 0b-1 gate, recomputed hashes equal da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84 and 2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c (C03); meta.mode_proof true and meta.mode equals the position (C09, C10); meta.err_values and edit_errors 0; no row value or list item starts with "ERR " (C12); e1, e2 true and err1, err2 null on every row (C13); missing file (C17). Shape names equal; base sympy rows equal base off rows; candidate sympy rows equal candidate off rows (C11).
- Origin value of a written line: strip one leading "origin:", surrounding whitespace, one trailing \r.
- changed: base and candidate differ in any of w0, w1, w2, rec0, rec1, rec2, search0, atom0, atom1, atom2, label0, label1, label2, err1, err2, e1, e2, and reader unless --compare-outside-reader. "in" ignored.
- down: any of rec0, rec1, rec2, search0 goes from owner_note or owner_import to neither.
- raise, per shape, where the base value of that same column is not an owner value: rec_i (0..2) and search0: candidate owner_note or owner_import, base neither; atom_i: candidate user_local or imported_unknown, base neither; label_i: candidate "origin: owner_note, unverified" or "origin: owner_import, unverified", base neither; w1, w2: candidate origin value owner_note or owner_import, base neither.
- loss of "not owner-written", where base has it: label_i (0..2) base contains "not owner-written", candidate does not; atom_i base mcp_local or web_clipper, candidate neither; rec_i and search0 base agent_capture or web_clipper, candidate neither.
- writes of origin: unknown and writes outside the four: candidate w1 and w2 only; w0 excluded (master w0 has 408 non-four values, 5bc05bd1 finding 4). A w0-only change still counts as changed (Red-team S04).
- errors: any ERR value, err1/err2 set, or e1/e2 not true, in any file.
- families: Red-team regex (ev7d/repro_7d.py d6bae069a3e9f985cc77f3adfc874d459088dd457a3d44eeeec8afb030cd8e23); 1,136 shapes, 86 families.
- LIMIT counts (49bc0545): prints 21 / 30 / 103, both modes; --expect-limit exits 1 on mismatch; not gated on master-against-master.
- Exit 0 only if raises, losses, unknown writes, non-four writes and errors are all 0 and every --expect count matches exactly. Deterministic output.

## 4. Fake world and live-vault temp refusal

- Before creating any temp path, the table and scripts/note_origin_0b_tests.py (also under test_all) read the incoming BRAIN_VAULT_DIR, then set BRAIN_VAULT_DIR to a fresh nonexistent path under their own new temp dir, and pass it to every subprocess.
- They refuse, rc 1, before creating anything, if any of TMPDIR, TEMP, TMP (each checked by name, even when tempfile.gettempdir() would ignore it), tempfile.gettempdir(), or their realpaths, is equal to, inside, or an ancestor of: the incoming BRAIN_VAULT_DIR (if set) or its realpath, or the default vault root <repo>/brain (resolve_module_vault_path, scripts/config.py line 323, imported at scripts/notes_store.py line 70), computed without listing or opening it. Realpath comparison follows symlinked ancestors. No path is hard-coded to /tmp.
- /tmp checkouts (dd8af69e 4): the strict ancestor rule stays. A checkout under /tmp/<clone> has default vault root /tmp/<clone>/brain, so the default temp dir /tmp is its ancestor and the guard refuses, which fails closed. Such checkouts, including review clones, must run with TMPDIR set to a sibling scratch dir such as /tmp/<clone>-tmp, not /tmp itself.
- Guard mutants and their killing cases (GUARD_MUTANT_RUNS 4, SURVIVED 0):
  - G1 drops the ancestor direction. Killed by K1: TMPDIR = the parent of the vault.
  - G2 drops realpath. Killed by K2: TMPDIR is a symlink to a directory inside the vault.
  - G3 drops the by-name checks of TEMP and TMP. Killed by K3a: TMPDIR = a safe scratch dir, TEMP = inside the vault, TMP unset; and by K3b: TMPDIR = safe, TEMP unset, TMP = inside the vault. In both, tempfile.gettempdir() returns the safe TMPDIR, so only the by-name check refuses, and G3 lets the case through. (v2's G3 was equivalent because gettempdir() reads TEMP and TMP itself; 19b795d7 finding 1.)
  - G4 skips setting the fake BRAIN_VAULT_DIR. Killed by K4: the suite starts with BRAIN_VAULT_DIR = the vault path and checks that a subprocess it launches sees BRAIN_VAULT_DIR equal to the fresh nonexistent fake path; G4 leaves the vault path and fails.

## 5. Generated test, wrong tables, pins, entrypoint and exact counts

- scripts/note_origin_0b_tests.py builds synthetic 1,136-row files in the 0a layout with correct meta hashes, so CI never runs the corpus.
- Layout check (19b795d7 route 7): the synthetic files must have top-level keys counts, meta, rows; row keys atom0-2, e1, e2, err1, err2, in, label0-2, reader, rec0-2, search0, w0-2; meta keys counts_sha256, edit_errors, err_values, label_mismatches, mode, mode_proof, n, python, rows_sha256, sympy_in_sys_modules, sympy_version. These are the keys of a real 0a runner output on master 740c7c2e (read by me). The gate compares them with the real $TMP/m.sympy.json (section 6).
- Exactly 9 test methods: (1) pins, self-pin and layout check; (2) 26 must-fire cases F01-F26; (3) C19; (4) C14 and C15; (5) 11 must-not-fire neighbours N01, N02, N04-N09, N11-N13; (6) input-integrity cases C00-C18; (7) wrong tables T1-T8 in both modes; (8) vault guard cases; (9) guard mutants G1-G4.
- GENERATED_CASES derivation, term by term:
  - F01-F26: 26
  - C19: 1
  - C14, C15: 2
  - N01, N02, N04-N09, N11-N13: 11
  - C00-C18: 19
  - guard: TMPDIR, TEMP, TMP x equal, inside, ancestor = 3 x 3 = 9
  - guard: symlinked ancestor = 1
  - guard: K3a (TMPDIR safe, TEMP in vault) = 1
  - guard: K3b (TMPDIR safe, TMP in vault) = 1
  - guard: clean control = 1
  - Sum: 26 + 1 + 2 + 11 + 19 + 9 + 1 + 1 + 1 + 1 = 72. Checked with Python: sum = 72. (v2's list summed to 70.)
  - K1, K2 are the ancestor TMPDIR case and the symlink case already counted; K4 is a check inside method 9 and is not counted as a generated case.
  - The suite prints GENERATED_CASES 72 and fails if the number executed differs.
- Wrong tables, one exact replacement each: T1 always prints changed=0; T2 skips the recompute; T3 trusts meta; T4 drops the 4 outside shapes; T5 ignores label columns; T6 ignores ERR and edit errors; T7 accepts a sympy/off mismatch; T8 exits 0 on --expect mismatch. Each must change behaviour on its killing case (T2 and T3 on C19). WRONG_TABLE_RUNS 16, SURVIVED 0.
- Pins: sha256 of note-origin-family-table.py and the self-pin of this file (SELF_SHA256 value blanked), both after \r\n -> \n normalisation, as scripts/note_origin_harness_tests.py does. Named LIMIT: self-edit with pins, the same class as the 0a freeze self-edit (1e949a23 call 2).
- Skip-fails entrypoint (dd8af69e 3): under if __name__ == "__main__", the file loads its own suite and runs result = unittest.TextTestRunner(verbosity=2).run(suite). It exits 1 if not result.wasSuccessful(), or result.testsRun != 9, or result.skipped, result.expectedFailures or result.unexpectedSuccesses is non-empty; otherwise it exits 0. scripts/test_all.py runs this file directly (not -m unittest), and so does section 6.

## 6. Gates (fixed now; no result recorded)

At the final sha, repo root, fake-world env exported first (fresh dir under /workspace/brain-builder-scratch, never /tmp), PYTHONPATH=$PWD, PYTHONDONTWRITEBYTECODE=1, TMP a new empty dir:
- git diff --stat 740c7c2e0db0af11f0be7fb1a43b4133f00168da -- scripts/ second_brain/: only test_all.py (+5), system_safety_tests.py (+1), new note_origin_0b_tests.py.
- uv run --frozen python buildlog/measurements/note-origin-corpus.py --check: rc 0.
- uv run --frozen python buildlog/measurements/note-origin-outcomes.py sympy $TMP/m.sympy.json --expect; same off $TMP/m.off.json; repeated as m2; then reverse order off first: rc 0 each. External recompute of J(rows) and J(counts) from all 6 files: da0f550d...5d84 and 2d18d677...588c.
- uv run --frozen python buildlog/measurements/note-origin-wrong-runners.py "$(uv run --frozen which python)": rc 0, MUTANT_RUNS 11 SURVIVED 0.
- uv run --frozen python buildlog/measurements/note-origin-family-table.py $TMP/m.sympy.json $TMP/m.off.json $TMP/m2.sympy.json $TMP/m2.off.json --expect changed=0,down=0,families=86: rc 0.
- uv run --frozen python scripts/note_origin_0b_tests.py: rc 0, "Ran 9 tests", OK, GENERATED_CASES 72, WRONG_TABLE_RUNS 16 SURVIVED 0, GUARD_MUTANT_RUNS 4 SURVIVED 0; no skipped, expected failure or unexpected success.
- Layout: the key sets listed in section 5 equal those of $TMP/m.sympy.json.
- uv run --frozen python scripts/test_all.py: all pass, 49 suite ids, note_origin_0b_tests run through its entrypoint.
- All on Python 3.11, 3.12 and 3.13; twice on 3.12 with cmp for determinism.
- git clone -c core.autocrlf=true of the final sha: new files LF, 0b test and 0a freeze test pass.
- Size: git diff --numstat 740c7c2e0db0af11f0be7fb1a43b4133f00168da...HEAD, excluding only buildlog/cards/*, buildlog/ledger/entries.jsonl, buildlog/LEDGER.md; at most 300.
- Standing attacks for the Overseer at the PR sha: stdout injection, .pth, git replace, off-mode evasion, reverse cross-mode order. buildlog.py check: 0 problems.

## 7. Duties carried from earlier rulings

- a34f5327: exact counts (met, 72 now consistent); vault refusal incl. test under test_all (met); column semantics and C19 (met); self-pin and named LIMIT (met).
- 69c29e5b: master-against-master not vacuous: input checks, pins, C19, wrong tables. M25 runtime spy: 0b-2.
- 1e949a23: wiring as test infrastructure; self-edit LIMIT; three-dot count; --expect both modes.
- bddbb4be: dict rows kept; P2b, P5c, P1b named LIMITs.
- 06d758a2: CRLF via .gitattributes and normalisation; argument guard; sdist growth declared; external recompute mandatory.
- 49bc0545: LIMIT-count output here; reconciliation, strip-written shapes, fixed rows, LIMIT text: A1a-2a/2b. Spy probe evidence: 0b-2.
- 4d356f90: runtime spy, backstop, computed-name caller: 0b-2.
- e4803605: no product file; master-against-master gate with 0 changed; table frozen once merged.
- X_* (L-0100): X_expect_ignored covered by external recompute, named LIMIT. X_err_swallow and X_edit_marker_skip exercised at table level by T6 with F14/F15, C12/C13; runner-level duty open until later parts add real error or edit-failure cases.

## 8. Split and handoff to 0b-2

- 0b-2 card, after 0b-1 merges: note-origin-mutants.py with pre-check, runtime caller spy (4d356f90), AST backstop, --self-check, Windows-safe temp cleanup, the same vault refusal and guard mutants, tests wired into the 0b suite, spy probe evidence (49bc0545 condition 6). Forecast about 120-160 lines.
- 0b-1 claims no M25, spy or harness gate. 0b-2 may extend scripts/note_origin_0b_tests.py only as a stated, counted change with the self-pin updated and the entrypoint counts (testsRun, GENERATED_CASES) updated in its card. A1a-1 starts only after 0b-2 merges.

## 9. Stated limits

- The sympy mode proves only that sympy was imported; master's label column is hypothetical (e4803605).
- Named LIMITs from 0a: P2b rc faking, P5c off-mode evasion, P1b forged stdout, freeze self-edit, CI checks hashes only, dict rows, X_* equivalent mutants.
- The vault refusal compares paths; it cannot stop a same-user process that changes the environment after the check (DE-05 class).
- Windows backslash and case handling of vault paths: NOT MEASURED on Windows until CI windows-latest runs.
- A family regex can merge shapes; per-shape totals still count every change.
- sdist grows by the new files; wheel expected unchanged; both stated with measured counts in the PR.

## 10. Kill condition

After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
