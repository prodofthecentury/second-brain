# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope naming:** ruling 928564a5 fixed PR-1b = section C (`coverage.py`). The next unbuilt slice is section D of reference prototype a04c907f (IR alignment against the question, reference lines 318 to 445, 128 lines). The roadmap in e8f6ab19 line 64 calls that slice PR-1d. This card uses the name PR-1c for it, as the dispatch did. The Overseer should confirm the name.
> **Failures, caveats and limits first:**
> 0. This is PR-1c-1 v2. It supersedes PR-1c-1 v1 (card 0ad496fc), which is left unchanged. v1 counted 300 for align.py plus tests, which left no room for the mandatory scripts/test_all.py update (--expect-tests 15 to 17 on two lines, +2/-2, 4 counted lines), so the real PR would have been 304 of 300. v2 trims only stage1_v2_checker_tests.py, from 595 to 576 lines. align.py (191af356) and the other five files are byte-identical to v1.
> 1. Counted diff is 281, under the 285 forecast and the 300 hard cap. align.py is 132 lines and the tests add 147 with 2 removed. Adding the 4-line test_all.py update gives 285, equal to the forecast and 15 under the hard cap. The test_all.py update itself is not in this prototype; its 4 lines are counted by arithmetic. Any review fix that adds more than 15 lines breaks the cap unless another line is removed.
> 1a. Trim method, no assertion removed: repeated data rows were joined onto shared lines, four separate bad.append calls became one bad += list, the alias A = align was dropped in favour of align, one duplicate unary lambda in T17 was dropped, the T17 guard-pin list is now appended to the T17 bad list and checked by the same rejection loop (so the pins now run before the min arity and node-limit checks instead of after), and the T12 child alignment probe keeps the same child source but stores it in 15 string literals joined by escaped newlines instead of 26. A trace of every unittest assertion and subTest call (5,591 calls) in v1 and v2 gave the same multiset of calls with the same arguments; the order differs only by the moved pin checks. The T12 child source text is byte-identical between v1 and v2 (111 lines).
> 2. Sub-split chosen: PR-1c-1 is align.py plus tests T16 and T17 plus T12 coverage. PR-1c-2 (alignment killer mutants, mutants file unchanged here at 53) is mandatory immediately behind PR-1c-1. Mutants cannot fit in this slice.
> 3. Guard sweep of align.py: 332 mutants, 56 survive in SymPy on and off. A differential probe of all 56 against the unmodified module on 9,443 cases (corpus certificates, random mutations, depths 1 and 30 to 33, subclass and type edge values) found 0 behavioural differences. They are argued equivalent below, but that argument is the author's and is not a proof. Red-team should attack them.
> 4. 6 guard mutants hang (timeout at 15 s) instead of failing: L53 while-True, L54 index + 0, L108 and L114 loop-exit flips. They are detected as non-surviving, but a hang is not a FAIL.
> 5. Malformed direct calls can raise exceptions other than Reject: frame with a negative start raises IndexError. The differential probe also saw 7 IndexError outcomes, identical in the reference and in align.py. Direct calls bypass the envelope, so this is disclosed, not fixed.
> 6. T12 planting skipped the 4 `elif` lines (L22, L34, L61, L63) because an import placed before `elif` is a syntax error. 116 plants (including module end) were run.
> 7. align.py is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 8. var_ref and quantity nodes still raise Reject through stubs, as in the reference. Units, percent, let and dates are later slices.
> 9. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-align-pr1c-1-v2
- Supersedes: PR-1c-1 v1 card 0ad496fc (unchanged)
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `67 entries, 0 problems`. Search for alignment, align, coverage and checker found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14. Patterns PP-06, PP-07, PP-09, PP-10.
- Inputs read: adoption plan 5b2d88b2; Option A ruling bddac73d; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1a-1 v4 GO 902de954; PR-1a-2 v2 GO 74f468cb; PR-1a-3 v2 card 6bb38d9c; split ruling 928564a5; PR-1b-1 v2 card 936d0d86; PR-1b-2 card c5707323; PR-1b-2 GO 387ff04b; roadmap card e8f6ab19; reference prototype a04c907f; base prototype PR-1b-2 v1.

## 1. Hypothesis (one sentence)
If PR-1c-1 adds `scripts/stage1_v2_checker/align.py` (section D: check_node for rat_lit, unary, func and binary, frame, coverage_complete, and rejecting var_ref and quantity stubs) plus alignment tests T16 and T17 and T12 calls, on top of PR-1b-2, then align.py matches reference section D, 17 tests pass, the 53 existing mutants stay killed, and the counted diff is <= 300, while the slice accepts nothing and claims no Step 5 gate pass.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
PLAN.md line 61, verbatim: "Exit PR-A (the Overseer's gates): 0 HARD in both modes; `checker_accepts_tampered == 0` over ≥ 200 mutants; `verified_without_certificate == 0`; `verified_with_model_provenance == 0`; zero per-id regressions on the frozen 132, with every newly answered id listed; 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote **independently of the grammar**; laptop warm parse+check p95 ≤ 50 ms; CI suite < 60 s."
1. 0 HARD in both modes.
2. `checker_accepts_tampered == 0` over ≥ 200 mutants.
3. `verified_without_certificate == 0`.
4. `verified_with_model_provenance == 0`.
5. zero per-id regressions on the frozen 132, with every newly answered id listed.
6. 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote independently of the grammar.
7. laptop warm parse+check p95 ≤ 50 ms.
8. CI suite < 60 s.

Also copied, not loosened:
- bddac73d Option A (once the PLAN.md line 60 amendment lands): pure-stdlib checker package, allowed stdlib imports only `fractions`, `hashlib`, `math`, `types`, `datetime`; modules <= 300 physical lines each and <= 1,600 total; no code-golfing or semicolon packing; <= 300 counted lines per PR.
- fe87c71e ruling 3: modular ladder PR-1a to PR-1i, every PR <= 300 counted lines, scalar accepting slice PR-1e before PR-2.
- 50c531ed Q3 conditions, all three: direct unit tests and killer mutants with 0 survivors plus an explicit test that public `verify_certificate(...)` returns False; disclosure that the slice accepts nothing and claims no Step 5 gate pass; serial merge with the accepting slice before PR-2.
- 928564a5 pattern for a split slice: module plus guard-pinning tests plus full T12 branch coverage first; killer mutants in the immediately following PR; forecast <= 285, hard cap <= 300 counted diff.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
New file `scripts/stage1_v2_checker/align.py` (132 physical lines), a straight port of reference section D with leading underscores dropped and helpers imported from coverage, envelope and literals. Changed file `scripts/stage1_v2_checker_tests.py` (431 to 576 lines in v2; v1 had 595): helper `aligned`, T16 (literals, unary, binary, squared and cubed, frames, coverage completion), T17 (functions, min and max arity, node limit, guard pins, depth limits, coverage bytes, lopsided flag), and T12 child calls into align. The other five files are byte-identical to PR-1b-2 v1.

Counted diff, three-dot `git diff --numstat` against the PR-1b-2 v1 base: `132  0  align.py` and `147  2  stage1_v2_checker_tests.py`, total 281 <= 285 forecast. With the 4-line `scripts/test_all.py` update the total is 285 <= 285 forecast and <= 300 hard cap.

Differential check against reference a04c907f section D: 497 corpus certificates, 3,976 runs including random mutations and depths 1, 32 and 33, comparing outcome, exception class, coverage bytes, node count, lopsided flags and frame result: 0 mismatches. 3,554 runs raised Reject and 7 raised IndexError on both sides; the other 415 were accepted alignments.

Guard sweep rerun on v2 (Red-team mutsweep.py method, SymPy on and off): 332 mutants, identical counts and identical survivor set to v1. Killed 270 (195 by ERROR, 75 by FAIL), timeout 6, survived 56. The 56 survivors were rechecked one by one against the locked tests in SymPy on and off, and all 56 still survive. All 56 showed no behavioural difference in the 9,443-case differential probe (671 of those cases were accepted alignments). Argued equivalent survivors, by line:
- L11: is->== (id 11), is->isinstance (id 13). span_of already requires type(node) is dict.
- L15: <->> = (19), drop require (28), require->True (30). Proof.mark enforces 0 <= start < end <= len(question).
- L19: and->or (37), drop (38), is->== (40), is->isinstance (42), require->True (43). literal_value returns None for a non-str or unknown raw_format, and None never equals a Fraction.
- L27: <->> = (64). start == arg_start makes the sign mark overlap the argument mark, which Proof.mark rejects.
- L29: drop (70), 1->2 (73), require->True (74). Any skipped non-space, non-"(" character stays unmarked and coverage_complete rejects.
- L37: is->== (97, 98). 
- L39: and->or (120), drop (123), require->True (126). A wrong name or missing ")" leaves characters unmarked, so coverage_complete rejects.
- L42: and->or (128), <->> = (129), drop (133), 1->0 (134), 1->2 (135), require->True (136), sign flip (137). The "(" is marked by this step or by grouped; a wrong position leaves it unmarked or overlaps a mark.
- L45: cursor 1->0 (144). cursor == index makes the "(" fall inside the argument gap check, which rejects it.
- L49: and->or (147), <->> = (148), drop (154), require->True (155). Out-of-order or overlapping argument spans overlap existing marks, and arg_end == end puts the closing ")" inside the argument.
- L50: drop (156), require->True (158). Same unmarked-character argument as L29.
- L56: <->> = (184), 1->0 (189), 1->2 (190), sign flip (192). The comma position is pinned by the mark and by coverage_complete.
- L60: drop (200), require->True (203). Trailing junk before ")" stays unmarked.
- L61 and L63: test->False (206, 209). The stubs raise Reject, and the else branch rejects kind not "binary".
- L68: and->or (216, 217, 218), drop (219), is->== (221, 222, 223), is->isinstance (227, 228, 229), require->True (230). span_of rejects subclass or non-dict children, surface_ok requires type(op) is str, and an unknown op fails the PRECEDENCE lookup or surface table.
- L71: <->> = (233). left_end == right_start gives an empty operator gap, which operator_gap rejects.
- L77: drop (256), require->True (258). Junk between base and "squared" or "cubed" stays unmarked.
- L107: >->> = (275). probe == 0 with question[-1] == "(" needs an unmatched "(", which Proof rejects.
- is->== survivors (7: ids 11, 40, 97, 98, 221, 222, 223) are equivalent for plain built-in or JSON-loaded types, assuming no hostile metaclass overriding __eq__.
- is->isinstance survivors (5: ids 13, 42, 227, 228, 229) are equivalent because a later strict type check (span_of, literal_value or surface_ok) rejects subclasses.

T12 dynamic-import sweep on align.py, rerun on the v2 tests: 116 plants (every plantable statement line plus module end), 116 killed with a test_12_subprocess_meta_path_isolation header in SymPy on and off. T11 static import check passes; align.py imports only relative package modules.

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 17`: 17/17 OK, exit 0; 16 and 18 exit 1.
- mutants `--expect-mutants 53 --expect-tests 17`: mutants=53 killed=53 survived=0, exit 0; 52, 54 and missing `--expect-mutants` exit 1; `--expect-tests 16` exits 1.
- `--self-test --expect-tests 17`: self-test PASS, exit 0.
- Longest line across all seven files 247 characters (tests file); longest align.py line 141. 0 semicolon tokens in all seven Python files. Package physical lines 13 + 132 + 133 + 100 + 112 = 490 <= 1,600; every module <= 300.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 17` in both SymPy modes; exit 0 only on exactly 17.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 53 --expect-tests 17` in both SymPy modes; exit 0 only on 53 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300.
- A guard sweep of align.py and a T12 plant sweep of align.py, both in SymPy on and off.

Disclosure (Q3 condition 2): PR-1c-1 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- Counted diff including test_all.py sits on the 285 forecast (caveat 1); the test_all.py change is not included in the prototype.
- Equivalence of the 56 survivors rests on author argument plus a finite differential sample (caveat 3).
- Alignment killer mutants are not in this slice; they belong to PR-1c-2.
- Tests passing is not verification (DE-06).
- Assertion parity between v1 and v2 rests on a runtime trace of assertion calls, not on a proof.

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 928564a5, c5707323 and 387ff04b, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1a and PR-1b slices, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps align.py semantically equal to reference section D, keeps every non-equivalent guard survivor closed, keeps T12 plants killed by T12, keeps the 53 existing mutants unchanged and killed, and shows a measured counted diff <= 300 with no semicolon packing.
