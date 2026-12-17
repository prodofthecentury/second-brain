# Hypothesis card A1-0a v2: note-origin corpus, known-answer runner and freeze check (measurement only; write BEFORE any code)

- Card id: H-20261217-note-origin-a1-0a-measure-v2
- Author bot: Brain Builder
- Area: memory / provenance (measurement harness)
- Status: card only. No code, no push, no pull request, no merge. Not a merge licence. #136 and #153-#174 stay unmerged. Master 6ab91f7e.
- Successor to A1-0a e0bcea591c889ba4bbe3eec29e323913250ecd41, which stays STOPPED and is not edited. Part 1 of 5 in the split of card A1 at 274022a6 (not amended). Order: A1-0a, A1-0b, A1a-1, A1a-2a, A1a-2b, A2.
- Inputs, all sha256 re-checked before writing (in /workspace/second-brain-specs/):
  - Ruling that upheld the STOP: ruling-card-note-origin-a1-0a-e0bcea59.md, 69c29e5ba0d927b08d7d4490d2e2736cecaa3d75fa855fbb6f6e3b47c1eaeea9.
  - Overseer repro: card-e0bcea59-overseer-repro/SHA256SUMS, 222401b6ead9dc00b21fa445370e6d5bedc0cf1c0d4b0e76961c4ed644229da4, 143/143 OK.
  - Red-team on e0bcea59: redteam-card-note-origin-a1-0a-e0bcea59.md, 1b31927ce31c0b22ece8f3a85e1cd8f07e81403b71f7034348e80f04782f4025.
  - Red-team on 274022a6: redteam-card-note-origin-reader-a1-274022a6.md, 092cad817470026260070f3a14c91cecf6961b8a7f6e0c7d41180ec7614a4841.
  - Still in force: split ruling e4803605eeb0acfb617c249bfac0cbd7b249d00b2ced0a06d100c319bb3c26eb (frozen-harness rule); M25 runtime-spy ruling 4d356f90a0e5846e69bcdb12773c30ec32293d460fb17877b88a05f602fd4783 (M25 stays defined in 0b); LIMIT ruling 49bc05459d117e7b15abe8e3672198d4be95ec96db0e7e98f7cd43be5a7f1150 (A1a-2a/2b).
- Prior attempts checked: buildlog.py check "93 entries, 0 problems". Searches "note-origin", "harness known answers", "dump hash", "seeded wrong runner": none. "freeze": L-0018. "mutant runner": L-0080, L-0082, L-0083 (L-0080: wire new tests into test_all, CI and the suite pin; the mutant baseline must assert its run count). DE-14, DE-20, DE-21, DE-22, DE-23, DE-24; PP-08, PP-09, PP-14 apply.

## 1. Hypothesis (one sentence)

If the corpus and runner are committed with pinned per-mode known answers, seeded wrong runners that must fail, pinned outside-shape and harness hashes and a CI freeze check, then a later note-origin part can be compared against master by commands that are not vacuous: a constant, all-unknown, altered, short, edit-skipping or wrong-mode runner exits non-zero.

No product code changes. Claims are "supported" at most. Every number below marked UNVERIFIED comes from my scratch prototype (v2proto/, section 9), or from the ruling or repro where stated; the PR must reproduce them, and a mismatch is red.

## 2. Files (counted lines, section 8)

- buildlog/measurements/note-origin-corpus.py: name -> text for 1,136 shapes = 1,132 ported from R63 and X in the Red-team's proto7d.py (sha256 1057cc0d4c9cff8a5413caf628675c859e9e4a9ee33187a6a46984737981fa27) + the 4 outside shapes of section 4. The T01 generator is NOT ported. --check: section 3.
- buildlog/measurements/note-origin-outcomes.py <sympy|off> <out.json> [--expect]: section 5. Holds KNOWN, the pinned answers of section 6.
- buildlog/measurements/note-origin-wrong-runners.py <python>: section 7.
- scripts/note_origin_harness_tests.py: the freeze check (section 7), wired as a test_all suite.
- scripts/test_all.py: one SUITES entry, id "note_origin_harness_tests". CI runs test_all (ci.yml line 132), so ci.yml is not edited.
- scripts/system_safety_tests.py: add "note_origin_harness_tests" to expected_suites (lines 2554-2600), 45 -> 46 ids. One line.

## 3. Dump hash: which hash covers which set (requirement 3)

- --check dumps exactly the 1,132 ported shapes: json.dumps({"cases": <1,132 dict in proto7d order>}, ensure_ascii=True) with default separators, encoded ascii, and exits 0 only if the sha256 is ebcb0d27ab1d07a78426f313b43a04e7ba1c088e2f615f26d393ba1891101271. Re-measured by me from the scratch dump (UNVERIFIED; the ruling's figure, which matches).
- 8674891446aab7817032f0a325107c805f4cb388aeaf8db288a8c7601dcefeb5 is the scratch cases.json = {"cases": 1,132, "t01": 648 files}. It needs the T01 files, which 0a does not carry, so no 0a check uses it. Re-measured by me (UNVERIFIED): file sha matches, t01 length 648.
- The 4 outside shapes are pinned separately (section 4), not in either hash.

## 4. Outside shapes, pinned (requirement 4)

BODY = "Kiln fires Tuesday evenings every week." Text encoded utf-8; sha256 of those bytes:

| Name | Text | Bytes | sha256 |
|---|---|---|---|
| outside_plain | "# Shopping\n"+BODY+"\n" | 51 | adccbad51923167d939fc4a36dd222f3927e884ac52290e2063c880adc3be062 |
| outside_notepad_bom_crlf | "\ufeff# Notepad\r\n"+BODY+"\r\n" | 55 | b5efa487250cc6d2471a8810d0f218e9556941ac0efa5e5525241abc263d7cdd |
| outside_obsidian_template | "---\ntags: [daily]\n---\n# Daily\n"+BODY+"\n" | 70 | 62ab6afb6e81fd1715e9a10d7cd006d77a2275f751ab27322b88cf2270fd044e |
| outside_crlf_plain | "# Win\r\n"+BODY+"\r\n" | 48 | bb0449411599e637fa8e94ec64da92babd096cfd13a7be1aa28fb79287da877f |

These are the proto7d bytes. Re-measured by me (UNVERIFIED). The Overseer's "# Notes" forms and the Red-team's "milk" forms are other readings, not used.

## 5. Runner spec: layout and \r handling fixed (requirement 1)

- Mode is set before any other import. sympy: "import sympy". off: a sys.meta_path finder that raises ImportError for "sympy" and "sympy.*". Then "from scripts import notes_store as ns", where PYTHONPATH is the root of the tree under test.
- Each shape, in corpus order, goes into a fresh fake vault under one temp dir deleted at exit, written as notes/case.md with write_bytes(text.encode("utf-8")). No live vault; BRAIN_VAULT_DIR points to a path that does not exist.
- Row keys: in (sha256 of the input bytes); w0, w1, w2 (origin lines); e1, e2 (true if the file holds the bytes "Owner edited <i>. " after edit i); reader (read_recorded_origin(text), or "ABSENT" when the tree lacks it, as on master); rec0..rec2 (get_note().origin or "ERR <type>"); search0 (origin of the first search_notes("Kiln") hit, or null); atom0..atom2 (verify_note_excerpt on a copy of the file in a fresh vault: the one atom origin, "MULTI:<a,b>" or "ERR <type>"); label0..label2 (fixed table: "origin: <o>, unverified" for the four, with ", not owner-written" for agent_capture and web_clipper; "origin: unknown, unverified" otherwise); err1, err2 (edit exception type or null).
- Origin lines: data.split(b"\n"), keep each line that starts with b"origin:", decode utf-8, KEEP any trailing \r. No other line splitting, no strip. This settles the 158-row difference: 158 of the 1,132 ported shapes have a w0 origin line ending in \r (re-measured by me, UNVERIFIED), which a runner using splitlines() or strip() reads differently.
- Edits: update_note("case.md", "Owner edited <i>. "+BODY+"\n", expected_sha256=<sha of current bytes>), i = 1, 2.
- Output: (json.dumps({"counts":..., "meta":..., "rows":...}, ensure_ascii=True, sort_keys=True, separators=(",",":")) + "\n") as ascii bytes. counts = for each of the 16 keys w0..w2, reader, rec0..rec2, search0, atom0..atom2, label0..label2, err1, err2: value (as the same compact JSON) -> number of rows. meta = mode, python, sympy_in_sys_modules, sympy_version, n, rows_sha256, counts_sha256, err_values, edit_errors, label_mismatches, mode_proof. No tree path, no timestamps. rows_sha256 and counts_sha256 = sha256 of the same compact dumps of rows and counts. The whole file differs between versions and modes only in meta.python and the mode fields; the pins are rows_sha256 and counts_sha256.
- Exit 0 only if: len(rows) == 1,136 (counted, not read from meta); 0 "ERR" values; 0 edit errors and e1, e2 true on every row; 0 label mismatches with ns.note_origin_label when the tree has it; mode proof (sympy: "sympy" in sys.modules; off: absent at the end and a fresh "import sympy" raises ImportError); and with --expect, rows_sha256 and counts_sha256 equal KNOWN[mode].

## 6. Known answers on master 6ab91f7e (requirement 1, 6), UNVERIFIED (my scratch prototype)

| Mode | n | rows_sha256 | counts_sha256 |
|---|---|---|---|
| sympy | 1,136 | da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84 | 2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c |
| off | 1,136 | da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84 | 2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c |

Rows are identical across modes on master (no note-origin path uses sympy); both are pinned separately so a later part that differs by mode is caught. Per-column counts (both modes, UNVERIFIED):
- w1, w2, rec1, rec2: owner_note 324, owner_import 313, agent_capture 260, web_clipper 239. atom1, atom2: user_local 324, imported_unknown 313, mcp_local 260, web_clipper 239. label1, label2 the same four.
- rec0 and search0: equal on all 1,136 rows, 48 distinct values; owner_note 324, agent_capture 260, owner_import 239, web_clipper 239, other 74. label0: the four above and "origin: unknown, unverified" 74.
- atom0: user_local 330, imported_unknown 295, mcp_local 266, web_clipper 245. w0: 497 distinct; 158 rows end in \r. reader: "ABSENT" 1,136. err1, err2: null 1,136. e1, e2: true 1,136. ERR values 0.
- Outside shapes: w0 [], w1 and w2 ["origin: owner_note"], rec0 and rec2 owner_note, atom2 user_local.
- The master w1 counts match the Red-team's 324/313/260/239 (1b31927c).

Determinism (requirement 6), UNVERIFIED: rows_sha256 and counts_sha256 identical on CPython 3.11.18, 3.12.16 and 3.13.5, both modes, each in a complete uv sync --frozen env (sympy 1.14.0, cryptography 48.0.1), and on 3.12 under PYTHONHASHSEED=12345/LC_ALL=C/TZ=Pacific/Chatham and PYTHONHASHSEED=0/LANG=en_NZ.UTF-8/TZ=UTC with cwd /tmp. The Overseer's own cross-version run is NOT MEASURED (env error, 69c29e5b); the Red-team's 3.11/3.13 rows match 3.12 for its older prototype only.

## 7. Seeded wrong runners and the freeze check (requirements 2, 5)

note-origin-wrong-runners.py copies the corpus and runner into a temp dir, applies ONE exact text replacement each (asserting the anchor occurs once), and runs it with --expect on an interpreter that has sympy:
- Baseline: the faithful copy, rc 0 in both modes, first.
- W1 constant rows; W2 rec always "unknown"; W3 outside_crlf_plain altered ("# Win\r\n" -> "# Win\n"); W4 iterate cases[100:] while meta claims n 1,136; W5 second edit skipped; W6 off mode runs "import sympy" instead of the blocker (off only).
- Pass only if 11 mutant runs ran (W1-W5 x 2 modes + W6) and 0 exited 0. Scratch probe, UNVERIFIED: 11 ran, 0 survived (W1-W5 by rows_sha256; W4 also by the row count; W6 by mode_proof false with rows unchanged).

Freeze check, scripts/note_origin_harness_tests.py, run by test_all and so by CI:
- sha256 of each of the 3 buildlog/measurements note-origin files equals a pinned value (taken at the PR's final sha and stated in the PR).
- corpus --check passes (ebcb0d27), and the 4 outside shapes hash to section 4.
- The 1,136-shape runs and the wrong runners take minutes, so they are recorded gate commands, not CI.
- A later change to any of the 3 files must update this test, be counted (files and lines) and stated in that part's card, and come with a master-against-master --expect rerun in both modes at that sha (e4803605). A part may not edit them to make itself pass.

## 8. Gates (fixed now; no result recorded, there is no code; DE-23)

Run at the final sha from the repo root in the pinned env, TMP a new empty dir, BRAIN_VAULT_DIR=$TMP/no-vault (absent), PYTHONDONTWRITEBYTECODE=1, PYTHONPATH=$PWD:
- git diff --stat 6ab91f7e -- scripts/ shows only test_all.py (+5), system_safety_tests.py (+1) and the new note_origin_harness_tests.py. Every other scripts/ file is byte-identical to master.
- uv run --frozen python buildlog/measurements/note-origin-corpus.py --check: rc 0, ebcb0d27.
- ... note-origin-outcomes.py sympy $TMP/s.json --expect and off $TMP/o.json --expect: rc 0 each; rows_sha256 and counts_sha256 as in section 6. Repeated into $TMP/s2.json, $TMP/o2.json: cmp byte-identical.
- The same two --expect runs on 3.11, 3.12 and 3.13 (uv sync --frozen --python X): rc 0 each.
- ... note-origin-wrong-runners.py "$(uv run --frozen which python)": rc 0, prints 11 runs, 0 survived.
- uv run --frozen python scripts/test_all.py: all suites pass, including note_origin_harness_tests and the 46-id pin. Then edit one byte of each harness file in turn (3 runs): the freeze test must fail each time.
- Never touched: gates, frozen ids, the harness, the scorer, the pinned env, sealed data, PINNED_HARNESS_SHA, ci.yml, any product file. No keyword blocklists, no item-specific rules; corpus strings live only in buildlog/measurements. Fake vaults only.
- No product rule, so no family test here (stated, not skipped). DE-20 applies to the wrong runners: 0 surviving, run count asserted.

## 9. Stated limits

- Scratch prototype: /workspace/brain-builder-scratch/note-origin-reader/v2proto/ corpus_proto.py (sha256 5b9ab99811e05d1a63a39ef3a15fb9b42185d091dc005b99f8786ce7ca665b8d, loads the scratch dump), outcomes_proto.py (a6a983421b1cbb1b86bd0588a06d02003aba8302282a0d6c5b981c4699edb870), wrong_runners_proto.py (731a012ff9105469cebddd6b82f5965bafd1fd2cd81284aacbb491cc050e6289). The PR ports the generators instead of loading a dump; --check and the known answers prove the port.
- The sympy mode proves only that sympy was imported. Labels on master are the fixed table applied to master's origin, a hypothetical. The corpus is crafted shapes; their frequency in a real vault is NOT MEASURED.
- Seeded wrong runners show these 6 errors are caught, not that every wrong runner is.

## 10. PR size (FORECAST)

Counted added lines, excluding card and ledger: corpus about 85 (generators), runner about 105, wrong runners about 45, freeze test about 35, test_all 5, pin 1. About 275, range 245-300; the cap is 300. If the counted diff exceeds 300, stop before any PR and split into 0a-i (corpus, runner, known answers, about 190) and 0a-ii (wrong runners, freeze test, wiring, about 85) under this card; no cap change.

## 11. Kill condition

If a known answer, the dump check or the wrong-runner check cannot be made to pass on master, or a gate fails, after 2 fix rounds, stop and log FAILED.
