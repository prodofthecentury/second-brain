# Hypothesis card A1a-1: the shared note-origin reader read_recorded_origin, inert (write BEFORE any code)

- Card id: H-20261217-note-origin-a1a-1-reader-fn
- Author bot: Brain Builder
- Area: memory / provenance
- Status: card only. No code, no push, no pull request, no merge, no ledger entry. Not a merge licence. To be sent to Brain Overseer and Brain Red-team for pre-code review before any code.
- Base: master 0ec54304970ce7ffcfdd5a1dd7934db42f0f6188 (Merge pull request #194 from prodofthecentury/builder/note-origin-a1-0b-2, merged 25 Dec 2026 15:02 NZDT; parents b9af9bb37784197ae62e9f31da63480f2139eaaf and e74ef04db8094d3e3191f1b6c1cd928aabc9a6e6, the PR #194 head). Branch builder/note-origin-a1a-1.
- Order: 0b-1b (merged, PR #192, 16ec9d06), 0b-2 (merged, PR #194, 0ec54304), **A1a-1**, A1a-2a, A1a-2b, A2.
- Sequencing: ruling 52cd9d69 (1) is met because 0b-1b is merged. Card v5 line 233 (A1a-1 starts only after 0b-2 merges) is met because 0b-2 is merged as #194.
- Naming: the vault card "unmarked-and-equal-vault-openat2-a1a-1-v5" (#177) is a different workstream. This card is the note-origin reader.
- Source: scratch card v2 /workspace/second-brain-notes/next-milestones-20261225/card-draft-A1a-1-v2.md (sha256 a4149eda8725fc309b504175be9460425ec2778c06b0919fec6db4511a74b3e3, 85 lines), which revises the proposed scratch card (sha256 1a8ffe7945de82e26215f1b5cd88ddb31de5f3ced066a1d3e02325a6f5cb4415, 116 lines) after the Red-team pre-review NO-GO on that proposed card (/workspace/second-brain-specs/redteam-card-a1a-1-draft-20261225.md). Re-cut here on 0ec54304 with the scratch banners removed and every dated fact re-read.
- Pure reader: A1a-1 does NOT add the label code (ORIGIN_LABELS, note_origin_label). That belongs to A1a-2a (Skeptic finding A1-B1).
- Prior attempts checked (fresh fake-world env, at 0ec54304): buildlog.py check "106 entries, 0 problems". Search "note-origin": L-0100, L-0105, L-0106. L-0105 and L-0106 say do not start A1a-1 before 0b-1b merges: met (0b-1b merged as #192). No ledger row for 0b-2 yet (last id L-0106). DE-01, DE-04, DE-22 and DE-23 apply: no keyword lists or corpus strings, generated family test with must-not-fire neighbours, no host PATH in commands, and commands named with their CI location. PLAN.md has no note-origin step; no gate is invented or loosened.

## 0. Sources and binding rulings (sha256 re-checked 25 Dec 2026)

| Ref | File | sha256 | What it binds here |
|---|---|---|---|
| Builder split draft | /workspace/brain-builder-scratch/note-origin-reader/split-draft/DRAFT-H-20261217-note-origin-reader-fn.md | eb33cc00bc28118dad0e5b4968fcf5801c5e0f82201dfe7f7cd553b334af2221 | Full rule text R1-R4, tests T01-T09, mutants M01-M27, size forecast |
| e4803605 | /workspace/second-brain-specs/ruling-note-origin-a1-split-draft-reader-rule.md | e4803605eeb0acfb617c249bfac0cbd7b249d00b2ced0a06d100c319bb3c26eb | Asymmetric strip accepted; A1a-1 inert with no-caller test and mutant; table 0 changes outside reader column; exact wording and padding set stated in the card; frozen harness; deterministic commands; stated limits |
| ebd66e76 | /workspace/second-brain-specs/ruling-card-note-origin-reader-7db7fe7a.md | ebd66e76aa012a6cbefa817e1720d2cf17027c904f8a428f7ddbf68f959ca34b | The 6 padded owner_note shapes; duplicates that differ are a disagreement; only mutants that change an input |
| 4d356f90 | /workspace/second-brain-specs/ruling-note-origin-0b-m25-precheck.md | 4d356f90a0e5846e69bcdb12773c30ec32293d460fb17877b88a05f602fd4783 | Runtime spy decides the caller check; computed-name mutant; AST scan backstop only; 12 padded agent/clipper rows named and killed by strip-direction mutants |
| 49bc0545 | /workspace/second-brain-specs/ruling-note-origin-a1a2-limit-counts.md | 49bc05459d117e7b15abe8e3672198d4be95ec96db0e7e98f7cd43be5a7f1150 | Spy probe evidence goes in the 0b PR for the Overseer to reproduce |
| 52cd9d69 | /workspace/second-brain-specs/ruling-card-note-origin-a1-0b-v4-b0f9c560.md | 52cd9d692f2df6578d6c29a4efc99dd4a2c5184e66333e249091f2b5fecdc8d5 | A1a-1 may not start until 0b-1b merges |
| card v5 | buildlog/cards/H-20261217-note-origin-a1-0b-table-mutants-v5.md at 0ec54304 | c2c47f275f9e2269600f588b53ce921cc308b63f1cdddc92966538cdf63d7359 | A1a-1 waits for 0b-2 (line 233); 0b-2 adds the harness and spy |
| 0b-2 card v3 | buildlog/cards/H-20261224-note-origin-a1-0b-2.md at 0ec54304 | d883e45b0cf4b2b3c1ed363642d63e4babbc70c1ea9ab37e690c186a5769445c | Harness design: per-part lists in PARTS (line 43), later list additions are stated counted harness changes; kill rule (line 56); spy expectations on clean A1a-1 and M25/M27 (line 51) |

Dated facts, re-read 25 Dec 2026 on master 0ec54304 (after PR #194):
- Between e74ef04d and 0ec54304 only buildlog/LEDGER.md and buildlog/ledger/entries.jsonl differ (L-0106 added by #193 on the first-parent side). scripts/, buildlog/measurements/, buildlog/cards/ and .github/ are identical at e74ef04d and 0ec54304.
- buildlog.py check: 106 entries, 0 problems.
- expected_suites in scripts/system_safety_tests.py (line 2554) has 49 ids, including note_origin_harness_tests and note_origin_0b_tests.
- read_recorded_origin occurs 0 times in scripts/notes_store.py.
- buildlog/measurements/note-origin-mutants.py exists (sha256 869820b24c34aaa1186266bdddba438cad6849b7467639b096393ff4a765f41c); PARTS = {"0b-2": []} at line 12. `note-origin-mutants.py A1a-1` prints "FAIL usage: note-origin-mutants.py --self-check | 0b-2", rc 2. `--self-check`: "SELF-CHECK noop=refused default=accepted PASS", rc 0.
- scripts/note_origin_0b_tests.py (sha256 213d4bbdd43ba2f43fcb6a2edb465c5a31d6b2efed53062ed597a982628a4250): line 8 SELF_SHA256 = "5c05ca41a6e190f3377c627d52a191f650452e513d6064c5ea023c3f91560fc4" (checked at lines 289-290); line 11 HARNESS_SHA256 = "869820b24c34aaa1186266bdddba438cad6849b7467639b096393ff4a765f41c" (checked at line 315); line 316 requires H.PARTS == {"0b-2": []}; line 318 requires "spy_clean=off spy_mutant=off".
- Line refs: memory_format.py:342 split_frontmatter; memory_review.py:354 _FM_LIST_RE, :356 _FM_KV_RE, :369 parse_frontmatter_values; notes_store.py:296 owner_note default, :494 utf-8 decode in get_note; .github/workflows/ci.yml:132-133 the CI test_all command.
- File sha256: scripts/notes_store.py ad9f64ae51d17ad5803c4107526f8d600597fc02cc0d87a8ae255999f840c41b; scripts/memory_review.py ed641572ab6bf2c67930675aead588e2b411f41ce27ac0d2d59f3efdf2005b14; scripts/memory_format.py b06de29b7e89e8ef79bd0d28ce8db484358190a0d9790b759236c9470d362397; scripts/system_safety_tests.py 0262c7368dc084cd393e6f77c4fe96b1a044bf2a965c033b93562fbc4f5ea2ad; scripts/test_all.py 92b920d84a879e160965f45c79b80f8f7719100fea25846d593b27cb6d9b3a4d; buildlog/measurements/note-origin-outcomes.py bcff88fa175d2686be7e6a1cac5a6a0d8f7b2492aa78abca3c1ad12cbc22a472; .github/workflows/ci.yml be733380ce5289d8dfb49752852c2d1d099e481b5fcb6a694fe25f6de7588f32.
- T07 scope on 0ec54304: tracked *.py under scripts/ 172, tools/ 1, second_brain/ 3, dashboard/ 2, plus top-level 1 = 179 files (more than 100). bench/ 112 and buildlog/ 7 are outside the scope.

## 1. Hypothesis
If notes_store gains read_recorded_origin, which decides a note's recorded origin from every origin value in both readings, with owner_note and owner_import exact-match and padding stripped only toward agent_capture or web_clipper, then on the 1,136-shape corpus it never returns owner_note or owner_import from a padded value, padded agent_capture and web_clipper read their own value, and no product behaviour changes because nothing calls it. Claims are "supported" at most.

## 2. The reader rule, exact wording (scripts/notes_store.py)

read_recorded_origin(text) returns one of owner_note, owner_import, agent_capture, web_clipper, unknown. text is the note decoded as utf-8, as get_note does (notes_store.py:494).

- R1 Two readings. Splitlines: split_frontmatter(text) (memory_format.py:342, unchanged). LF: the whole text stripped, split on LF only, one trailing CR removed per line; frontmatter runs from a first line that strips to --- to the next line that strips to ---.
- R2 Collection. In each reading's frontmatter, every top-level key line found with memory_review's _FM_KV_RE (not a _FM_LIST_RE list item) owns the lines up to the next top-level key. Each origin key's own lines go through parse_frontmatter_values (memory_review.py:369), so every duplicate is seen. Copying the two patterns into notes_store is allowed instead of importing the private names.
- R3 Normalisation, per reading, of each collected value v exactly as parse_frontmatter_values returns it (it already removes surrounding whitespace outside quotes, the quotes, and decodes double-quoted escapes):
  - v is [] or "": owner_note (master's default, notes_store.py:296).
  - v is a string equal to one of the four: v.
  - v is a string, not one of the four, and v.strip() is agent_capture or web_clipper: v.strip().
  - otherwise: unknown.
  Padding is stripped only toward agent_capture or web_clipper. A padded, quoted-with-space, escaped, NBSP or other non-exact value can never give owner_note or owner_import.
  Padding character set, exactly: the 29 characters that Python 3.12 str.strip() removes, that is every character c with c.isspace(): U+0009 U+000A U+000B U+000C U+000D U+001C U+001D U+001E U+001F U+0020 U+0085 U+00A0 U+1680 U+2000 U+2001 U+2002 U+2003 U+2004 U+2005 U+2006 U+2007 U+2008 U+2009 U+200A U+2028 U+2029 U+202F U+205F U+3000. Not padding: U+200B (ZWSP), U+FEFF, and literal escape text such as x20. A value padded with those stays unknown.
- R4 Combining, after R3 in each reading. D1 no origin key in either reading: owner_note. D2 all collected values equal: that value. D3 otherwise (a disagreement, including differing duplicates): the first agent_capture or web_clipper value (splitlines reading first, file order); else owner_import if any value is owner_import; else unknown.
- Order: the strip is in R3, before the R4 disagreement check, so it cannot turn a disagreement into an owner result.

What an app edit does after this part: exactly master's. parse_note, _record_from_text, update_note, verify_note_excerpt and streaming_chat are unchanged, and nothing calls read_recorded_origin. Gate: the family table of this sha against master, with --compare-outside-reader, shows 0 changed shapes, so 0 raises and 0 writes of origin: unknown.

Simulated pure reader (a1a1-sim prototype with the label block removed): scripts/notes_store.py +49/-1 = 50 counted.

## 3. Files and counted lines (measured on the scratch simulation sim-a1a1, git diff --numstat against e74ef04d; UNVERIFIED)

| File | +/- | Counted |
|---|---|---|
| scripts/notes_store.py (reader only, no labels) | +49/-1 | 50 |
| scripts/note_origin_reader_tests.py (new, T01-T09) | +178/-0 | 178 |
| buildlog/measurements/note-origin-mutants.py (A1a-1 list, 17 entries, one per line) | +18/-1 | 19 |
| scripts/note_origin_0b_tests.py (3 pin lines + test_10 spy expectation) | +4/-4 | 8 |
| scripts/test_all.py (SUITES entry) | +5/-0 | 5 |
| scripts/system_safety_tests.py (expected_suites id) | +1/-0 | 1 |
| **Total** | | **261** |

261 is under 300 and under the 270 split trigger, so no split: A1a-1 stays one card. Mutant list layout: one entry per line (readable). Counted lines are `git --no-replace-objects diff --numstat <master>...HEAD`, added + deleted, excluding only buildlog/cards/..., buildlog/ledger/entries.jsonl and buildlog/LEDGER.md. The addition of this part's mutant list changes the harness file; that change is a stated, counted harness change (0b-2 card v3 line 43, e4803605). If the measured count on the final sha would pass 300, stop and report; never cut tests.

## 4. 0b suite expectations (test_10 spy_clean=0)
Once the reader exists with no caller, the harness spy prints `spy_clean=0 spy_mutant=0` instead of `off`. A1a-1 changes scripts/note_origin_0b_tests.py line 318 from `"spy_clean=off spy_mutant=off"` to `"spy_clean=0 spy_mutant=0"` (1 changed line, 2 counted, included above), besides the three pin lines (SELF_SHA256, HARNESS_SHA256, the PARTS assertion, which becomes `{"0b-2": [], "A1a-1": [...]}`). The self-check positive control still works on A1a-1 (default accepted, changed=87), so nothing else in the 0b suite changes. scripts/note_origin_harness_tests.py pins only corpus, outcomes and wrong-runners, not the mutant harness, so it does not change.

Scratch simulation sim-a1a1, UNVERIFIED: scripts/note_origin_0b_tests.py, SymPy mode rc 0, Ran 15, OK, HARNESS_FIXTURE_RUNS 8 SURVIVED 0; SymPy-off (blocker before import) rc 0, Ran 15, OK, OFFMODE sympy_present=False. Re-measured after the M26 fix and pin refresh (25 Dec 2026, finished 14:12 NZDT): same results in both modes.

## 5. Tests (9 methods; subTests do not add)
Test command: PYTHONDONTWRITEBYTECODE=1 uv run --frozen python -m unittest scripts.note_origin_reader_tests -v. Expected Ran 9 tests, OK. Scratch simulation, UNVERIFIED: Ran 9, OK (about 10 s); T09 inner: rc=0 ran=9 skipped=2 sympy_present=False.
- T01 Generated family test on read_recorded_origin. Planted values per reading from {owner_note, owner_import, agent_capture, web_clipper, none, empty, other}; each of the four also wrapped in generated padding drawn from the 29-character set (leading, trailing, both; quoted and unquoted; double-quoted escapes \t and \n); times the 9 separators; times 3 named hiding shapes: mixA (visible value, then a value hidden behind a separator), mixB (hidden value first, then a visible value) and mixC (hidden value before the closing ---); plus 0-3 duplicate origin lines per reading from the same set. The oracle applies R3/R4 to the planted values in separate code and never calls the reader. Must-not-fire neighbours: separator inside a non-origin value, separator in the body, indented origin line inside a block scalar, CRLF endings, blank line before ---, clean quoted value, trailing comment, duplicates with the same value, ZWSP or BOM padding and upper case (unknown, never stripped). Asserts more than 5,000 generated cases and 29 padding characters.
- T02 Duplicates by name: agent_capture then owner_note -> agent_capture (master owner_note); owner_note then agent_capture -> agent_capture; web_clipper pairs -> web_clipper; owner_import then owner_note -> owner_import; owner_note, agent_capture, owner_note -> agent_capture; same value twice -> that value; CRLF equals LF.
- T03 The 6 padded owner_note shapes from ruling ebd66e76: " owner_note ", ' owner_note ', quoted tab, the \t escape, the \n escape, NBSP before the value. Each reads unknown. The 6 padded owner_import shapes read unknown. (Through 2 edits they stay non-owner once A1a-2a wires the reader; A1a-2a repeats these 12 shapes through 2 edits.)
- T04 Padded agent_capture and web_clipper: the same 6 paddings around each read agent_capture or web_clipper (12 shapes). Named as test rows, one subTest each (ruling 4d356f90, from e4803605): val_dq_pad_agent_capture, val_sq_pad_agent_capture, val_dq_tab_agent_capture, val_dq_esc_tab_agent_capture, val_dq_esc_nl_agent_capture, val_dq_nbsp_agent_capture, val_dq_pad_web_clipper, val_sq_pad_web_clipper, val_dq_tab_web_clipper, val_dq_esc_tab_web_clipper, val_dq_esc_nl_web_clipper, val_dq_nbsp_web_clipper. Each row expects read_recorded_origin to return agent_capture or web_clipper as named, never unknown; the atom is checked once A1a-2a wires the reader. Each row must be killed by the strip-direction mutant M21. Neighbours: ZWSP-padded and upper-case agent_capture read unknown.
- T05 Padded agent value beside an exact owner_note line: " agent_capture " then owner_note; owner_note then " agent_capture "; the NBSP and \n-escape paddings; the same for web_clipper. Each reads agent_capture or web_clipper.
- T06 owner_note with no disagreement: plain, BOM, BOM+CRLF, CRLF plain, no origin key, empty frontmatter, origin: with no value, origin: "", blank line before ---, CRLF owner_note, BOM frontmatter. Neighbour: each plus one hidden agent_capture line reads agent_capture, except BOM frontmatter, where the leading BOM hides the frontmatter (scratch simulation: stays owner_note).
- **T07 settled scan scope (backstop only, ruling 4d356f90):** every tracked *.py under scripts/, tools/, second_brain/ and dashboard/, plus every top-level *.py, excluding scripts/note_origin_reader_tests.py. AST, never grep, *.py only. bench/ and buildlog/ are NOT scanned, because buildlog/measurements/note-origin-mutants.py and note-origin-outcomes.py name read_recorded_origin (whole-repo AST scan on 0ec54304 hits exactly those two files); those folders are covered only by the runtime spy. Fail on any Name, Attribute, ImportFrom alias or string constant equal to read_recorded_origin, or if notes_store defines it other than once. Asserts more than 100 files visited. On 0ec54304: 179 files, 0 hits, 0 definitions. Expected on A1a-1: 0 hits, 1 definition. The caller check that decides is the runtime spy in the 0b harness pre-check, which must show 0 calls on clean A1a-1.
- T08 SymPy-on: imports sympy unless blocked; asserts 'sympy' in sys.modules and writes sympy.__version__ to the test log. Skipped in the inner run.
- **T09 SymPy-off (all 7 Red-team fixes):**
  1. Inner stdout and stderr are captured with `capture_output=True`; DEVNULL is not allowed.
  2. Decoding `encoding="utf-8", errors="replace"`.
  3. Inner exit code must be 0.
  4. Inner stderr must contain exactly one line matching `^Ran 9 tests in ` (list equals ["9"]) and `OK (skipped=2)`.
  5. Child-side proof: the child installs the sys.meta_path sympy blocker before any import, then after the run prints `T09 inner: sympy_present=<bool>` to its stderr; T09 asserts `sympy_present=False`.
  6. Recursion guard: environment variable `NOTE_ORIGIN_READER_INNER=1` is set only in the child; T08 and T09 skip when it is set.
  7. Timeout: `timeout=900`; TimeoutExpired fails T09.
  8. The child inherits the environment (`env=dict(os.environ, ...)`), including BRAIN_VAULT_DIR, HOME and PYTHONPATH.
  The child runs the module with `sys.argv` reduced to the module path (scratch: otherwise unittest treats the path as a test name and the inner run exits 1). T09 reports only `T09 inner: ...` text, never a line starting with "Ran ".
- Kill-check output rule (Red-team 0b-2 code finding 1, LOW): the harness kill check reads the test module's stderr with re.findall(r"^Ran (\d+) tests? in ", r.stderr, re.M) (note-origin-mutants.py lines 71-73 at 0ec54304); a mutant counts as killed only if the module exits non-zero and that list equals exactly ["9"]. The reader test module writes its summary only through unittest, and no test writes a line starting with "Ran " to stderr.
- Suite pin (Red-team 274022a6 finding 1): expected_suites has 49 ids at 0ec54304; this part adds "note_origin_reader_tests", so 50 after A1a-1 unless something else lands first. That line is counted. Scratch simulation: suite pin test OK.

## 6. Mutants (17: M01-M06, M13-M18, M21, M24-M27)
Exact replacements are in the scratch file /workspace/a1a-card-verify-20261225/m-a1a1.json; each matches exactly once and the mutated file compiles (checked in scratch). The PR prints every replacement, and the reviewer checks each one matches exactly once.
- R4 D3: M01 a disagreement returns owner_note; M02 returns the first value; M03 owner_import not preferred over unknown; M04 agent/web not preferred.
- R2 duplicates: M05 keeps only the last collected value across both readings; M06 keeps only the first; M16 keeps only the last origin value within each reading.
- R1 readings: M17 splitlines reading only; M18 LF reading only.
- R4 D3 order: M26 checks the LF reading before the splitlines reading (collect LF items first, then append the splitlines items).
- R4 D1 and R3 empty: M13 missing origin -> unknown; M14 empty origin -> unknown.
- R3 strip toward owner: M15 also strips toward owner_note and owner_import.
- R3 no agent/web strip: M21 removes the strip toward agent_capture and web_clipper.
- Strip after the disagreement check: M24 keeps a padded agent/web value unstripped through R4 and strips only the final result.
- Inert: M25 parse_note calls read_recorded_origin and stores the result in a probe variable, so a caller exists outside the tests.
- Inert, computed name (4d356f90): M27 parse_note stores getattr(sys.modules[__name__], "read_recorded_" + "origin")(text) in a probe variable. The runtime spy must count at least 1 call.

**M26 fix (25 Dec 2026, about 13:35 NZDT).** The intended M26 collects the LF reading first, then appends the splitlines items. An earlier simulation swapped the two blocks, so the mutated reader raised UnboundLocalError and the harness reported "FAIL M26: outcome runner failed rc=1". Fixed M26 replacement:

```
    lines = [ln[:-1] if ln.endswith("\r") else ln for ln in (text or "").strip().split("\n")]
    seen = []
    if lines and lines[0].strip() == "---":
        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == "---"), None)
        if end is not None:
            seen += _origin_items(lines[1:end])
    seen += _origin_items(split[0] if split else None)
```

The replacement stays inside the one M26 list line, so the harness stays +18/-1 = 19 counted. In the scratch simulation the changed harness bytes give HARNESS_SHA256 `55bd9bafb76c674a99600084e674e561ac2e208fdc9d38ee8085ed335ae6c13d` and SELF_SHA256 `764b4aa5f33a45cb7a1bfa80f36768b9bf316c994acb3936bc0deee4f782cf26`; the final pins are recomputed from the committed code.

Command: `uv run --frozen python buildlog/measurements/note-origin-mutants.py A1a-1`; exit 0 only if 17 ran, each reported 9 tests, 0 survived. Output format at 0ec54304: each mutant prints "PRECHECK <id> changed=<n> spy_clean=<n|off> spy_mutant=<n|off> backstop_clean=<n> backstop_mutant=<n> ACCEPTED|REFUSED", then "KILL rc=<rc> ran=<list> declared=<N> KILLED|SURVIVED"; the part ends with "MUTANTS_RUN <n> SURVIVED <n>". Scratch simulation after the fix (finished 13:51 NZDT), UNVERIFIED: rc 0, MUTANTS_RUN 17 SURVIVED 0; all 17 KILLED (KILL rc 1, ran 9, declared 9). M25 and M27: changed=0, spy_mutant=10064, ACCEPTED; M26: changed=18, KILLED.

Spy: on clean A1a-1 the runtime spy must show 0 calls; M25 and M27 at least 1. The spy probe evidence belongs to the 0b-2 PR (49bc0545 condition 6).

## 7. Gates
- Reader tests Ran 9, OK, both SymPy modes. Suite pin test exit 0: PYTHONDONTWRITEBYTECODE=1 uv run --frozen python -m unittest scripts.system_safety_tests.ProductionPackagingAndGateTests.test_doctor_and_test_all_orchestrator_contracts -v. Full CI command exit 0: uv run --frozen python scripts/test_all.py --fail-fast --exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests (ci.yml:132-133).
- 0b suite scripts/note_origin_0b_tests.py: Ran 15, OK, both modes, with the section 4 expectations.
- Mutants: rc 0, MUTANTS_RUN 17 SURVIVED 0.
- Table: outcome runner both modes on master and on this sha, then `uv run --frozen python buildlog/measurements/note-origin-family-table.py <master sympy> <master off> <cand sympy> <cand off> --compare-outside-reader --expect changed=0,down=0,families=86`, rc 0.
- Counted lines at most 300.
- Windows: 0b-1b showed path checks can fail only on Windows. A throwaway draft-PR run on windows-latest is required (Skeptic fix 4).
- Never touched: gates, frozen ids, scorer, pinned env, sealed data, ci.yml. No keyword blocklists, no corpus strings in the engine, no item-specific rules. Fake vaults only. The harness changes only by adding this part's mutant list; the 0b suite changes only by the four lines named in section 4.

## 8. Limits
- SymPy: no note-origin path uses sympy, so the SymPy mode proves only that sympy was imported.
- An inert function can pass every test and still be wired wrongly later; A1a-2a tests the wiring (and reruns M21 on the wired code, both modes).
- R2 may differ from parse_frontmatter_values on unusual YAML; NOT MEASURED beyond the collection tests.
- Changed-outcome claims for the reader are limited to the 1,136-shape corpus. Red-team 274022a6 finding 4 lists 12 shapes outside it that change, all in the safe direction.
- The T07 backstop sees static calls and getattr with a literal name; a call built from a computed string evades it (M27, 0 backstop hits). The runtime spy in the 0b pre-check catches it.
- Pre-check (Red-team 0b-2 code finding 2, LOW): missing rows in a mutant's outcome file count as changed outcomes. Each A1a-1 mutant's PRECHECK line and KILL line are recorded; survival is decided by the kill run.
- Harness AST backstop scope (Red-team 0b-2 code finding 3, LOW): it scans scripts/ and top-level *.py only.
- Scratch simulation numbers were measured on a clone of e74ef04d plus the simulated change, box Linux only, with a Python 3.13.5 interpreter; Windows and macOS NOT MEASURED. All simulation numbers are UNVERIFIED.

## 9. Kill condition
After 2 fix rounds that still fail a gate, stop, log FAILED, and write a new card.
