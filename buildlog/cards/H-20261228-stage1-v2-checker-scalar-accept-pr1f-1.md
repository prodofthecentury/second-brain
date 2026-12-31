# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope naming:** Overseer ruling 644319ed names PR-1f the scalar accepting slice (reference a04c907f lines 554 to 573). This card splits it into PR-1f-1 (`verify_certificate` wiring in `__init__.py` plus T22, T23, T24 and T12 changes) and mandatory serial PR-1f-2 (scalar accepting killer mutants in the single-file runner per 55f8e030). The Overseer should confirm this split.
> **Serial dependency:** PR-1f-1 code may start only after PR-1e-2 (card 907176dc, Overseer pre-code GO 03da423e) has landed through the Builder. This card is stacked on the PR-1e-2 v1 prototype (pr1e-2-v1-prototype/scripts/).
> **Transition from the 50c531ed Q3 placeholder:** until now public `verify_certificate(...)` returned False for every input. PR-1f-1 makes it accept scalar arithmetic certificates only. It still returns False for all 6 remaining families (unit_convert, percent, let_program, date_diff, date_offset, weekday) and for arithmetic certificates outside the scalar scope. This slice claims ZERO full Step 5 gate pass. It is a scalar-only slice measured on the box by its author, UNVERIFIED and not H2.
> **Failures, caveats and limits first:**
> 1. Guard sweep of `__init__.py` (Red-team mutsweep.py method, all four SymPy modes): 16 mutants, 14 killed by FAIL, 0 killed by ERROR, 0 timeouts, 2 survived, identical in all four modes. The 2 survivors are argued equivalent: L32 `type(spec) is dict` to `== dict` and to `isinstance(spec, dict)`. The envelope has already rejected every subclass and custom object, and `same(spec, expected)` checks the type again. Equivalence is argued, not proved.
> 2. The sweep only mutates operators, numbers, booleans and `require` calls, so the card author added 34 wiring mutants (drop each stage call, widen the family list, change each format_spec field, loosen the answer check, narrow the except clause). Result in all four modes: 32 killed by FAIL, 0 ERROR, 0 timeouts, 2 survived. Both survivors are argued equivalent: replacing `same(certificate["result"], rat_out(value))` with `==` (rat_out holds only strings, and the envelope rejects subclasses), and dropping `type(spec) is dict and spec.keys() == FORMAT_KEYS and` (same already checks type and keys). These redundant checks are kept verbatim from the reference.
> 3. The `coverage_complete(proof)` call is pinned only by a test that swaps in a raising stand-in. A search over corpus edits and random small expressions found no scalar input that passes frame and check_node and is then rejected only by coverage_complete. It stays in place as in the reference.
> 4. Existing mutant M25 is the only mutant on `__init__.py`. It replaces the 4-space `return False` with `return True`. To keep M25 unchanged and killed, the except clause is `pass` and the failure return sits at 4 spaces after the try block. This behaves the same as the reference. M25 is still killed by T10.
> 5. T10 never used a valid scalar certificate. Its inputs are malformed certificates, so they still return False. T10 now calls through the new `verdict` helper so that a raised exception becomes FAIL. The T12 child also catches exceptions from its `verify_certificate` calls.
> 6. The `verdict` helper temporarily wraps `format_rational` with a 5000-line `sys.settrace` bound and restores the previous tracer. This keeps the 8 runaway format mutants failing instead of hanging. Without tracing they would hang, as recorded in PR-1e-2 caveat 4. Other modules are not bounded by this helper.
> 7. T24 swaps each of 10 stage functions in `verify_certificate.__globals__` for a raising stand-in. This ties T24 to those function names in `__init__.py`.
> 8. Literal raw_format `frac` is rejected by align.py, as in the reference. Fraction answers are covered through division. Raw formats accepted are int, dec, pct and sci.
> 9. `except Exception` matches the reference. KeyboardInterrupt and SystemExit still propagate.
> 10. Runtime on the box, one run each: tests 0.20 s (SymPy on) and 0.20 s (off), against 0.17 s for the PR-1e-2 base. The 194-mutant run took 41.75 s (on) and 42.59 s (off). PR-1f-2 mutants will add more time. Windows CI is NOT MEASURED and the Measurer must check the CI suite < 60 s gate there.
> 11. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-scalar-accept-pr1f-1
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `107 entries, 0 problems`. Search for verify_certificate and scalar found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-22, DE-23. Patterns PP-01, PP-04, PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: naming ruling 644319ed; cap-scope clarification 55f8e030; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; Option A ruling bddac73d; PR-1d split ruling 65be0d8d; Overseer PR-1e-2 GO 03da423e; Skeptic PR-1e-2 review 912de9e6; Red-team PR-1e-2 review ae6f56a0; Skeptic PR-1e-1 review f9c7c85a; Red-team PR-1e-1 review 824e7c9f; PR-1e-1 card 9e6e8195; PR-1e-2 card 907176dc; reference prototype a04c907f; base prototype PR-1e-2 v1.

## 1. Hypothesis (one sentence)
If PR-1f-1 replaces the always-False `verify_certificate` in `scripts/stage1_v2_checker/__init__.py` with a port of reference lines 554 to 573, plus T22, T23, T24 and T12 changes that turn exceptions and runaway format loops into FAIL, on top of PR-1e-2, then `verify_certificate` matches the reference on every compared input, accepts only valid scalar arithmetic certificates, 24 tests pass, the 194 existing mutants stay killed, every non-equivalent guard mutant of `__init__.py` dies by FAIL, and the counted diff is <= 285 including the test_all.py update, while the slice claims no full Step 5 gate pass.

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
- fe87c71e ruling 3 as updated by 644319ed: modular ladder, every PR <= 300 counted lines, and the scalar accepting slice PR-1f merged with golden acceptance and 0 surviving mutants before PR-2 parser starts.
- 50c531ed Q2 and Q3: fail closed on unknown query_kind, unknown op or any exception (return False, never raises), and the accepting slice merges serially with golden acceptance, tamper rejection and 0 surviving mutants before PR-2.
- 65be0d8d pattern, applied to this serial pair: code plus tests first, killer mutants mandatory immediately behind it, each PR <= 300 counted lines.

Separation: this slice accepts scalar arithmetic only. PR-1f-1 alone has no new killer mutants, so PR-1f-1 and PR-1f-2 together are needed before any acceptance claim, and neither claims a full Step 5 gate pass.

## 3. Smallest change that tests it
Changed file `scripts/stage1_v2_checker/__init__.py` (13 to 36 physical lines, f17074ff). `verify_certificate` runs envelope_ok with only `("arithmetic",)`, then Proof and span_of (coverage), frame with CALC_LEADS and True, check_node at depth 1 and coverage_complete (align, which uses literals), replay_steps (replay), the result check with same and rat_out (literals), the format_spec check against FORMAT_KEYS and has_decimal, and finally returns `format_rational(value, spec["prefer_decimal"]) == answer`. Any Exception returns False. The module keeps the name `envelope` because the T12 child uses it, and imports replay as `replay_steps` so the replay submodule is not shadowed.

Changed file `scripts/stage1_v2_checker_tests.py` (813 to 1018 lines, fc1364f9): updates the module docstring, adds certificate builders (rat, lit, binary, unary, func, scalar, five) with hand-written expected values, adds the `verdict`, `accepts` and `declines` helpers and T22 to T24, routes T10 through `verdict`, and adds one valid decimal certificate call to the T12 child under the existing format line bound. The other seven files, including the mutants runner (a418f377, 194 mutants), are byte-identical to PR-1e-2 v1.

T22 `test_22_scalar_certificates_accepted` pins True for int, dec, pct and sci literals, fraction answers, negative integer, decimal and fraction answers, unary neg and pos, add, sub, mul, div, pow, mod, sqrt, max, multi-step and grouped arithmetic, squared, a decimal input with a non-terminating result, all six leads with a trailing dot, and a lopsided minus after a lead. It also checks that the certificate is not modified.
T23 `test_23_scalar_rejections_fail_closed` pins False for envelope faults, the 6 other families and bad family values, a wrong literal, raw_format frac, an unbalanced parenthesis, a bad lead, a trailing dot without a lead, trailing text, a forged operator, a precedence inversion, division by zero, a non-square sqrt, short or wrong steps, wrong results, every format_spec field changed or removed, wrong-type format_spec, a flipped prefer_decimal, and wrong, padded or non-canonical answers.
T24 `test_24_scalar_depth_hostile_inputs_and_errors` pins depth 32 accepted and depth 33 rejected, non-str and subclass questions and answers, non-dict and subclass certificates, malformed ir and steps, and Reject, RuntimeError, RecursionError and MemoryError raised from each of 10 stage functions.

Counted diff, three-dot `git diff --numstat` against the PR-1e-2 v1 base: `26  3  scripts/stage1_v2_checker/__init__.py` and `208  3  scripts/stage1_v2_checker_tests.py`, total 240 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-tests 21` to `24` on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 244 <= 285 and <= 300 hard cap.

Differential check against reference a04c907f `verify_certificate`, identical in all four SymPy modes: 110,067 comparisons, 0 mismatches, 0 non-bool results.
- good.json (eb57b4ff): 191 of 191 scalar certificates accepted; 2 out-of-scope arithmetic and 3 other-family rows rejected.
- corpus_all.json (073606a8): 282 of 285 scalar rows accepted, the same 282 as the reference (the other 3 use fraction output modifiers); 56 out-of-scope arithmetic and 156 other-family rows rejected.
- Negatives, all rejected: 14 targeted, 13 adversarial, 10,188 changed random tampers, 2,820 family swaps, 1,692 answer swaps, 14,100 format_spec changes, 4,512 result changes, 3,102 dropped keys, 59,070 field mutations and 262 hostile inputs. That is 95,773 negatives with 0 accepts. The 1,092 unchanged random draws were also rejected.
- Question rewrites with a rewritten hash: 11,577 character swaps (93 accepted) and 815 space inserts (67 accepted). All 160 accepts match the reference and are equivalent spellings: a trailing question mark or dot changed, a trailing or pre-parenthesis space added, or an operator swapped for another allowed spelling.
- 117 inputs taken from the unit tests (29 accepted) also match.

Measured in scratch on the final files, modes SymPy on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 24`: 24/24 OK, exit 0; 23 and 25 exit 1.
- mutants `--expect-mutants 194 --expect-tests 24`: mutants=194 killed=194 survived=0, exit 0; 193, 195 and missing `--expect-mutants` exit 1; `--expect-tests 21` exits 1.
- `--self-test --expect-tests 24`: self-test PASS, exit 0.
- A per-mutant classification of the 194 existing mutants (SymPy on) found no ERROR header from T10, T12 or T22 to T24. The only ERROR lines are the 6 known older coverage mutants M30 and M38 to M42.
- T12 dynamic-import sweep on `__init__.py`: 29 plants (all 28 statement lines plus module end), 29 killed with a test_12 header in all four modes.
- Guard sweep and wiring mutants: see caveats 1 and 2.
- No new subprocess: the tests file still has 2 `subprocess.run` calls (T12 and the inherited T18 timing pin).
- Package physical lines: 36 + 100 + 112 + 133 + 132 + 93 + 28 = 634 <= 1,600; every module <= 300. 0 semicolon tokens in all nine Python files. 0 CR bytes. Longest `__init__.py` line 121.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 24` in both SymPy modes; exit 0 only on exactly 24.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 194 --expect-tests 24` in both SymPy modes; exit 0 only on 194 killed and 0 survivors.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --self-test --expect-tests 24`; exit 0 only on self-test PASS.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 including the scripts/test_all.py update.
- A guard sweep of `__init__.py` and a T12 plant sweep of `__init__.py`, both in SymPy on and off, with each kill classified as FAIL, ERROR or timeout.

Planned PR-1f-2 (mandatory immediately behind PR-1f-1): scalar accepting killer mutants only, changing only the single-file `scripts/stage1_v2_checker_mutants.py` (allowed past 300 physical lines by 55f8e030), plus the `scripts/test_all.py` `--expect-mutants 194` to the new count update. Every new mutant must die by a `FAIL:` header with no `ERROR:`. Candidates: 13 of the 14 sweep kills (the `return False` to `return True` kill is already M25) and the 32 wiring kills, 45 in all, for 239 mutants. Do not count the 4 argued-equivalent survivors. FORECAST: about 10 s more on the box at roughly 0.22 s per mutant, so PR-1f-2 must re-check runtime against the CI suite < 60 s gate.

Disclosure: PR-1f-1 accepts scalar arithmetic only, stays False on the 6 remaining families, and claims ZERO full Step 5 gate pass.

## 5. How it could fool us, LIMITS
- Equivalence of the 4 survivors is argued, not proved (caveats 1 and 2).
- Matching the reference only shows the port copies the reference. A flaw in the reference would be copied too.
- The corpus and tampers are dev data. 0 accepts on 95,773 related negatives is not an independent error bound, and the Red-team must-not-fire corpus is not part of this slice.
- The format line bound depends on `sys.settrace` and on the name `format_rational` in `__init__.py`.
- Scalar accepting killer mutants are not in this slice; they belong to PR-1f-2.
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 644319ed, 55f8e030, 907176dc and 03da423e, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1e slices, keeps `verify_certificate` semantically equal to reference lines 554 to 573 with 0 mismatches and 0 false accepts, keeps it False on the 6 remaining families and on every exception, keeps every non-equivalent guard mutant of `__init__.py` killed by FAIL with no ERROR and no hang in all four SymPy modes, keeps T12 plants killed by T12, keeps the 194 existing mutants unchanged and killed, adds no subprocess to the tests, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
