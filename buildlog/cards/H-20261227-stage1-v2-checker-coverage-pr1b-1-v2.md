# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 27 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement. This v2 supersedes PR-1b-1 v1 (d2f10ee5) and answers Red-team review 57840ee9 and Skeptic review 92031f10.
> **Scope:** Overseer ruling 928564a5 confirms PR-1b = section C (`coverage.py`) and splits it into PR-1b-1 (this card: `coverage.py` + guard-pinning tests T14 and T15 + full T12 branch coverage) and PR-1b-2 (killer mutants M28 to M35 and any extra coverage mutants, mandatory immediately behind PR-1b-1).
> **Failures, caveats and limits first:**
> 1. Counted diff is exactly 285 (coverage.py 133 added, tests 149 added and 3 removed), equal to the forecast and under the 300 hard cap, with no spare line. New pins were folded into existing test lines, so some lines are long: the longest line in the tests file is 247 characters (line 341, inside the T12 child source string, unchanged from earlier slices); the longest line this slice changed is 226 characters (line 306). v1 wrongly said 205. No semicolons were used and `coverage.py` is unchanged (98b54765).
> 2. Red-team's 319-mutant guard sweep, re-run on v2: 158 killed by FAIL, 128 killed by ERROR, 10 timed out after 15 s (infinite loops, counted as killed but not by assertion), 23 survived, identical in SymPy on and off. All 11 non-equivalent survivors from v1 are now killed (7 precedence-table, 2 `span_of` strict-type, 1 minus-spacing position, 1 `left()` boundary). The Skeptic's guard deletion on line 109 (`and text.strip(" ") in ("x", "X")`) is also killed, by FAIL in T15, in SymPy on and off. The 23 remaining survivors are argued equivalent below; those arguments are the card author's and are UNVERIFIED until a reviewer checks them.
> 3. Several kills are by ERROR, not FAIL: a mutant that rejects an input the test expects to accept raises `Reject` outside `self.rejects`, which unittest reports as ERROR. This includes 4 of the 7 precedence mutants, the minus-spacing mutant, and 2 precedence mutants that v1 killed by FAIL. PR-1b-2 requires its killer mutants to die by FAIL, so PR-1b-2 should account for this.
> 4. Internal helpers assume valid types and bounds from their callers. Called directly with malformed arguments they may raise `TypeError`, `IndexError` or `AttributeError` instead of `Reject` (for example `grouped` or `operator_gap` with float, str or None bounds, `operator_gap` with end 99, `Proof("abc").left(99)`, `surface_ok` with None positions, `grouped(None, ...)`). `precedence_ok` with `is_grouped="no"` treats a truthy non-bool as grouped. Public `verify_certificate(...)` catches `Exception` and returns False, so this is not reachable through the public entry, but a later slice that calls helpers directly and catches only `Reject` must validate its inputs first.
> 5. T12 sweep (Red-team's plant set): 108 `__import__("json")` plants, one before each statement line of `coverage.py` plus module end. 108/108 killed, each with the `FAIL: test_12_subprocess_meta_path_isolation` header, in SymPy on and off. T12 still cannot see an import on a line that never runs.
> 6. `stage1_v2_checker_mutants.py` is unchanged from PR-1a-3 v2 (9bd66ff2), so no coverage mutant exists yet. M28 to M35 belong to PR-1b-2, and the pins added here are only protected by tests until then.
> 7. `coverage.py` is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 8. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261227-stage1-v2-checker-coverage-pr1b-1-v2 (new file; v1 d2f10ee5 and all earlier cards unchanged)
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `67 entries, 0 problems`. Search for coverage found no entry covering this slice; L-0014 FAILED says checks are never verification. Dead ends read; relevant: DE-06, DE-07, DE-11, DE-12, DE-14. Patterns PP-06, PP-09, PP-10.
- Inputs read: split ruling 928564a5; Option A ruling bddac73d; Q1-Q2 split ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1a-1 v4 GO 902de954; PR-1a-2 v2 GO 74f468cb; PR-1a-3 v2 card 6bb38d9c; PR-1b-1 v1 card d2f10ee5 (superseded); Red-team review 57840ee9 and its evidence; Skeptic review 92031f10; base prototype PR-1a-3 v2; PR-1b-1 v1 prototype.

## 1. Hypothesis (one sentence)
If PR-1b-1 adds `scripts/stage1_v2_checker/coverage.py` plus tests T14 and T15 that pin every behaviour-changing guard, and T12 calls that reach every statement of `coverage.py`, on top of PR-1a-1 v4 + PR-1a-2 v2 + PR-1a-3 v2 with the mutant runner unchanged, then 15/15 tests pass, the 25 existing mutants stay 25/25 killed, every `__import__("json")` plant in `coverage.py` is killed by T12, no non-equivalent guard mutant survives, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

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
- 928564a5 ruling 2: PR-1b-1 forecast <= 285, hard cap <= 300 counted diff with tests inside it; PR-1b-2 follows immediately.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
Files: new `scripts/stage1_v2_checker/coverage.py` (133 physical lines, imports `types` and relative `envelope`); edit to `scripts/stage1_v2_checker_tests.py` (T14 and T15, plus coverage calls in the T12 child). No change to `__init__.py`, `envelope.py`, `literals.py` or `stage1_v2_checker_mutants.py`.

Counted diff, three-dot `git diff --numstat` against the PR-1a-3 v2 base: 133 + 149 + 3 = 285.

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 15`: 15/15 OK, exit 0; 14 and 16 exit 1.
- mutants `--expect-mutants 25 --expect-tests 15`: mutants=25 killed=25 survived=0, exit 0; 24, 26 and missing exit 1.
- `--self-test --expect-tests 15`: self-test PASS, exit 0.
- Package physical lines: 13 + 100 + 112 + 133 = 358 <= 1,600; `coverage.py` 133 <= 300. 0 semicolon tokens in all six Python files.

Pins kept from v1: fresh-proof `mark` rejects bool and int-subclass bounds; `left(0)` on " " and ""; `normal_words` rejects a str subclass; `grouped` on "", "_abs(2)", "1abs(2)", "abs(2)x" and "((2 + 3))" from 2 to 8; `operator_gap` on "(2)+3" from 2 to 4, "2+(3)" from 0 to 3, and ""; `surface_ok` rejects a str-subclass op or text, "x" at position 0, "-" at position 0, "2- 3", and padded " - " with no space before; `surface_ok` accepts unspaced "+", the word "minus" with no space before, and " x " between spaces; `precedence_ok` rejects a str-subclass parent op and child op.

Pins added in v2 (tests file only):
- T15 precedence: the 8 single-case binary-child checks are replaced by a full table loop over all 6 parent ops, both sides and all 6 child ops (72 cells). The expected result is computed from a precedence table written in the test itself, not read from `coverage.PRECEDENCE`. This kills all 7 precedence-table survivors.
- T14 `span_of`: rejects `{"span": [1, True]}`, `{"span": [1, False]}`, `{"span": [1, sub_int(2)]}` and a span that is a `list` subclass. The `sub_int` definition moved to the top of T14 so the span rows can use it.
- T15 `surface_ok`: accepts " - 3" and " − 3" with the minus at index 1 (space at index 0), and checks that `envelope_ok` accepts each of those questions.
- T14 `left()`: `Proof(" a").left(1) == 0`.
- T15 `surface_ok` (Skeptic C20): rejects "\tx\t", "\nx" and "\u00a0x" as "mul" surfaces between spaces.

## 4. Survivors of the 319-mutant sweep (23), one-line reasons
- L7 "pow": 4 to 3, and 4 to 5 (2 mutants): only relative order matters, and pow stays strictly above 2.
- `type(x) is T` to `type(x) == T` (13 mutants): L18, L36 (twice), L52, L58, L60 (three times), L104 (twice: `op` and `text`), L118, L121, L128. For plain built-in and JSON-loaded types these are equivalent, because `type.__eq__` is identity. 12 of them can be told apart only by a custom metaclass whose `__eq__` returns True for the base type, and JSON-loaded certificates cannot contain such objects. The 13th (L104 `text`) is also masked by the `type(text) is str` check in `normal_words`. The Skeptic counts 12 metaclass-only cases plus this 1 masked case, which is the same 13.
- L53 `ord(c) > 0x7E` to `>=`, to `> 0x7D`, and to `> 0x7F` (3 mutants): these differ only for characters U+007E or U+007F, and no SYMBOL_MAP key is at or below U+007F, so the mapped text is unchanged.
- L85 `closer + 1` to `closer + 0`: the next enclosing closer is at least `closer + 1`, and the only extra character read is `question[closer]` = ")", which is allowed in the middle.
- L97 `index < tail` to `<=`, drop the `require`, and `require(True)` (3 mutants): the skip loops keep `tail >= index`, and `mark(index, tail)` on the next line already raises Reject unless `index < tail`.
- L104 `type(text) is str` to `isinstance(text, str)`: a str subclass passes this check but is then rejected by `normal_words`, which requires `type(text) is str`.
- Red-team's probe set found 0 behavioural differences for all 23. v1 also argued L1 (docstring), L69 and L79 equivalent; those are not survivors of this 319-mutant sweep.

## 5. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code, DE-23), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 15` in both SymPy modes; exit 0 only on exactly 15.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 25 --expect-tests 15` in both SymPy modes; exit 0 only on 25 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300.

Disclosure (Q3 condition 2): PR-1b-1 accepts nothing and claims ZERO Step 5 gate pass.

## 6. How it could fool us, LIMITS
- Tests and module share one author; each sweep only covers the mutation kinds it plants (the Skeptic's line 109 deletion was outside Red-team's 319 kinds).
- 10 timeout kills are not assertion kills, and many kills are ERROR rather than FAIL (caveat 3).
- The expected precedence table in T15 is a copy of the intended rules; if the intended rules were wrong, the test would repeat the mistake.
- Coverage mutants are deferred to PR-1b-2, so a later test edit could silently drop a pin before then.

## 7. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 928564a5, 57840ee9 and 92031f10, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1a slices, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps every T12 plant in `coverage.py` killed by T12 and every non-equivalent guard survivor killed in both SymPy modes, keeps the mutant runner unchanged with 25/25 killed, and shows a measured counted diff <= 285 with every module <= 300 and no semicolon packing.
