# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope naming:** the next unbuilt section of reference prototype a04c907f after section E (replay.py, PR-1d) is section F, canonical formatting (reference lines 525 to 552: `_has_decimal` and `_format_rational`). This card calls it PR-1e-1 (format.py plus T20, T21 and T12 calls), with mandatory serial PR-1e-2 (format killer mutants). The roadmap in fe87c71e ruling 3 calls PR-1e the scalar accepting slice. The accepting entry (`verify_certificate` wiring, result check, format_spec check and answer check, reference lines 554 to 573) is NOT in this slice and stays fail-closed. The Overseer should confirm the PR-1e-1 name and whether the accepting entry becomes PR-1e-3 or a later slice.
> **Serial dependency:** PR-1e-1 code may start only after PR-1d-2 (card 25a532e3, Overseer pre-code GO 10a337b8) has landed through the Builder. This card is stacked on the PR-1d-2 v1 prototype.
> **Failures, caveats and limits first:**
> 1. Guard sweep of format.py (Red-team mutsweep.py method, all four SymPy modes): 70 mutants, 67 killed by FAIL, 0 killed by ERROR, 0 timeouts, 3 survived, identical in all four modes. The 3 survivors are argued equivalent: L5 `type(node) is dict` to `== dict`, L9 `type(node) is list` to `== list` (a type object equals only itself unless a metaclass defines equality, which no input here has), and L27 `value < 0` to `value <= 0` (this line is reached only when the denominator is not 1, and zero always has denominator 1). Equivalence is argued, not proved.
> 2. Eight sweep mutants make a `while` loop in format.py run forever (L19 `==` to `!=`, `== 1`, `% 1`, `while True`; L20 `// 1`, `// 3`; L21 `while True`; L22 `// 6`). Without a bound they hang the test run instead of failing. T20 and T21 call format functions through a helper that traces lines executed inside format.py and raises after 5000 lines (normal calls use at most about 110), and turns any exception into `self.fail`. The T12 child does the same for its format calls and re-installs the trace after each caught exception, because a raising trace function is removed by Python. With this bound all 8 die by FAIL. The trace is test-only and adds no subprocess.
> 3. Two T12 child source lines in the tests file are long: line 781 has 377 characters, line 782 has 324 and line 783 has 453, above the previous longest line of 247. They are single-quoted child-program strings. No gate limits line length.
> 4. `.rstrip("0")` and the `if frac else ""` branch on L26 and L27 never change a result for a reduced Fraction, because the scaled digits cannot end in zero. Dropping them was not in the sweep's mutation set. They are kept verbatim from the reference.
> 5. The format_spec check and the answer comparison live in the reference `verify_certificate`, not in section F. They are not ported here.
> 6. has_decimal and format_rational on hostile direct inputs behave as the reference: a dict or list subclass is not treated as a dict or list, and a non-Fraction value raises AttributeError. Direct calls bypass the envelope, so this is disclosed, not fixed.
> 7. format.py is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 8. The mutants runner is unchanged at 121 mutants. Format killer mutants are left for PR-1e-2.
> 9. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-format-pr1e-1
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `107 entries, 0 problems`. Search for format and checker found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-23. Patterns PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: Option A ruling bddac73d; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1d split ruling 65be0d8d; cap-scope clarification 55f8e030; Red-team PR-1d-1 review f8fd1899; Skeptic PR-1d-1 v2 review d20f7ed4; PR-1d-1 v2 card 04812132; PR-1d-2 card 25a532e3; Overseer PR-1d-2 GO 10a337b8; Red-team PR-1d-2 review dd501fa6; reference prototype a04c907f; base prototype PR-1d-2 v1.

## 1. Hypothesis (one sentence)
If PR-1e-1 adds `scripts/stage1_v2_checker/format.py` as a verbatim port of reference section F, plus T20 and T21 and T12 calls that turn exceptions and runaway loops into FAIL, on top of PR-1d-2, then format.py matches reference section F, 21 tests pass, the 121 existing mutants stay killed, every non-equivalent guard mutant of format.py dies by FAIL, and the counted diff is <= 285 including the test_all.py update, while the slice accepts nothing and claims no Step 5 gate pass.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
PLAN.md line 60 (Option A, 28ecb9de), verbatim: "- Do: lexer, closed grammar, typed IR, exact rational evaluator, certificates, and an independent pure-stdlib checker package (`scripts/stage1_v2_checker/`, allowed stdlib imports only: `fractions`, `hashlib`, `math`, `types`, `datetime`; zero imports from parser, `scripts/*`, `sympy`, `re`, `json`, `os`, or `sys`), split into single-responsibility modules of `<= 300` physical lines each and `<= 1,600` total physical lines across all 7 families (no code-golfing or semicolon packing) behind `exact_router="shadow"`. The old engine still answers."
PLAN.md Exit PR-A line (line 62 in the Option A PLAN 28ecb9de, line 61 before the amendment), verbatim: "- Exit PR-A (the Overseer's gates): 0 HARD in both modes; `checker_accepts_tampered == 0` over ≥ 200 mutants; `verified_without_certificate == 0`; `verified_with_model_provenance == 0`; zero per-id regressions on the frozen 132, with every newly answered id listed; 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote **independently of the grammar**; laptop warm parse+check p95 ≤ 50 ms; CI suite < 60 s."
1. 0 HARD in both modes.
2. `checker_accepts_tampered == 0` over ≥ 200 mutants.
3. `verified_without_certificate == 0`.
4. `verified_with_model_provenance == 0`.
5. zero per-id regressions on the frozen 132, with every newly answered id listed.
6. 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote independently of the grammar.
7. laptop warm parse+check p95 ≤ 50 ms.
8. CI suite < 60 s.

Also copied, not loosened:
- bddac73d Option A: pure-stdlib checker package, allowed stdlib imports only `fractions`, `hashlib`, `math`, `types`, `datetime`; modules <= 300 physical lines each and <= 1,600 total; no code-golfing or semicolon packing; <= 300 counted lines per PR.
- 55f8e030 ruling 1 and 2: the <= 300 physical-line per-module cap and <= 1,600 total cap bind only .py files inside `scripts/stage1_v2_checker/`; `scripts/stage1_v2_checker_tests.py` and `scripts/stage1_v2_checker_mutants.py` are not bound. Ruling 3: the <= 300 counted-diff cap per PR and zero semicolon packing still apply.
- fe87c71e ruling 3: modular ladder PR-1a to PR-1i, every PR <= 300 counted lines, scalar accepting slice PR-1e before PR-2.
- 50c531ed Q3 conditions, all three: direct unit tests and killer mutants with 0 survivors plus an explicit test that public `verify_certificate(...)` returns False; disclosure that the slice accepts nothing and claims no Step 5 gate pass; serial merge with the accepting slice before PR-2.
- 65be0d8d pattern, applied to this serial pair: module plus tests first, killer mutants mandatory immediately behind it, each PR <= 300 counted lines.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
New file `scripts/stage1_v2_checker/format.py` (28 physical lines, no imports): `has_decimal` and `format_rational`, identical to reference `_has_decimal` and `_format_rational` after dropping the leading underscores and renaming recursive calls. Changed file `scripts/stage1_v2_checker_tests.py` (757 to 813 lines): imports `format as fmt`, adds the `shown` helper, T20 `test_20_format_decimal_detection`, T21 `test_21_format_rational_text`, and T12 child calls to both functions. The other seven files, including `__init__.py` and the mutants runner (d7a697bb, 121 mutants), are byte-identical to PR-1d-2 v1.

T20 pins: dec and pct give True; int, sci, frac, `Dec` and None give False; decimal literals nested in binary, unary, function args, lists and plain dicts; a binary node carrying raw_format dec is not a literal; tuples are not lists; dict and list subclasses are not dict or list.
T21 pins: integers including negative and zero ignore prefer_decimal; halves, eighths, fifths, twenty-fifths and fortieths in decimal form with signs; non-terminating thirds, sixths, sevenths and fifteenths stay fractions; prefer_decimal False gives fractions; 2 ** 24 and 5 ** 24 places accepted, 2 ** 25 and 5 ** 25 rejected; 10 ** 24 accepted and 10 ** 25 rejected; 2 ** 30 stays a fraction; truthy and falsy non-bool prefer_decimal.

Counted diff, three-dot `git diff --numstat` against the PR-1d-2 v1 base: `28  0  scripts/stage1_v2_checker/format.py` and `58  2  scripts/stage1_v2_checker_tests.py`, total 88 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-tests 19` to `21` on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 92 <= 285 and <= 300 hard cap.

Differential check against reference a04c907f, SymPy on and off: has_decimal on 196 corpus IRs, 196 certificates, 11,638 sub-nodes and 1,568 mutated IRs; format_rational on 588 corpus results and 140,874 grid cases (denominators 1 to 119, powers of 2, 5 and 10, products of powers of 2 and 5, around the 24-place boundary); 15 hostile has_decimal inputs and 8 hostile format inputs; 196 answer comparisons. Total 155,279 comparisons, 0 mismatches.

Measured in scratch on the final files, modes SymPy on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 21`: 21/21 OK, exit 0; 20 and 22 exit 1.
- mutants `--expect-mutants 121 --expect-tests 21`: mutants=121 killed=121 survived=0, exit 0; 120, 122 and missing `--expect-mutants` exit 1; `--expect-tests 19` exits 1.
- `--self-test --expect-tests 21`: self-test PASS, exit 0.
- T12 dynamic-import sweep on format.py: 25 plants (including module end), 25 killed with a test_12 header in SymPy on and off.
- Guard sweep: see caveat 1. The loop mutant `while rest % 2 == 0` to `while True` exits 1 with FAIL test_21 headers and 0 ERROR lines.
- No new subprocess: the tests file still has 2 `subprocess.run` calls (T12 and the inherited T18 timing pin).
- Package physical lines: 13 + 100 + 112 + 133 + 132 + 93 + 28 = 611 <= 1,600; every module <= 300. 0 semicolon tokens in all nine Python files. 0 CR bytes. Longest format.py line 112.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 21` in both SymPy modes; exit 0 only on exactly 21.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 121 --expect-tests 21` in both SymPy modes; exit 0 only on 121 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 including the scripts/test_all.py update.
- A guard sweep of format.py and a T12 plant sweep of format.py, both in SymPy on and off, with each kill classified as FAIL, ERROR or timeout.

Planned PR-1e-2 (mandatory immediately behind PR-1e-1): format killer mutants only, changing only the single-file `scripts/stage1_v2_checker_mutants.py` (allowed past 300 physical lines by 55f8e030), plus the `scripts/test_all.py` `--expect-mutants 121` to the new count update. Every new mutant must die by a `FAIL:` header with no `ERROR:`. Candidates: the 67 FAIL kills from the sweep, including the 8 runaway-loop mutants, which the line bound now turns into FAIL. Do not count the 3 argued-equivalent survivors.

Disclosure (Q3 condition 2): PR-1e-1 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- Equivalence of the 3 survivors is argued, not proved (caveat 1).
- The line bound depends on `sys.settrace`; if a future runner disables tracing, runaway-loop mutants would hang again instead of failing.
- The PR-1e name overlaps the accepting slice in fe87c71e (scope naming above).
- Format killer mutants are not in this slice; they belong to PR-1e-2.
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 55f8e030, 25a532e3, 10a337b8, f8fd1899 and d20f7ed4, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1d slices, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps format.py semantically equal to reference section F, keeps every non-equivalent guard mutant of format.py killed by FAIL with no ERROR and no hang in all four SymPy modes, keeps T12 plants killed by T12, keeps the 121 existing mutants unchanged and killed, adds no subprocess to the tests, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
