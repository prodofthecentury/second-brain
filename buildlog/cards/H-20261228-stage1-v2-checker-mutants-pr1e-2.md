# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope:** Overseer pre-code GO 644319ed on PR-1e-1 (9e6e8195) confirms the naming: PR-1e-1 = section F (`format.py`), PR-1e-2 = this card, the mandatory serial format killer mutants in the single-file runner (55f8e030), and PR-1f = the scalar accepting slice (reference a04c907f lines 554 to 573), which updates fe87c71e ruling 3.
> **Serial dependency:** PR-1e-2 code may start only after PR-1e-1 (card 9e6e8195, Overseer pre-code GO 644319ed) has landed through the Builder. This card is stacked on the PR-1e-1 v1 prototype. This card itself still needs Skeptic, Red-team and Overseer pre-code GO.
> **Failures, caveats and limits first:**
> 1. Selection: 73 new format mutants, M124 to M196. They are all 67 sweep kills from the PR-1e-1 guard sweep (re-run here on the PR-1e-1 v1 base with the same mutsweep method: 70 mutants, 67 killed by FAIL, 3 survived, identical in SymPy on and off), plus 6 mutants for the six `format.py` lines the sweep never touched: L8 and L10 (any to all, M134 and M139), L16 (numerator to denominator, M146), L23 (max to min, M173), L26 (rstrip "0" to rstrip "1", M192) and L28 (slash to colon, M196). The sweep does not mutate function names, any or all, or string literals, so those six lines had no sweep mutant. Without the 6 extras, six lines of the 28-line module would have no killer mutant.
> 2. The 3 sweep survivors are excluded and argued equivalent, not proved equivalent: L5 type(node) is dict to == dict, L9 type(node) is list to == list, and L27 value < 0 to value <= 0 (reached only when the denominator is not 1, and zero always has denominator 1).
> 3. Other survivors found by the card author outside the sweep, not added: dropping .rstrip("0") on L26, and replacing the ("." + frac if frac else "") branch on L27 by "." + frac. Both match PR-1e-1 caveat 4: for a reduced Fraction the scaled digits cannot end in zero. Swapping twos and fives inside max on L23 also survives and is equivalent because max is symmetric.
> 4. Eight of the new mutants make a while loop in `format.py` run forever: M151 (L19 == to !=), M152 (L19 == 0 to == 1), M153 (L19 % 2 to % 1), M156 (L19 while True), M159 (L20 // 2 to // 1), M160 (L20 // 2 to // 3), M167 (L21 while True) and M171 (L22 // 5 to // 6), the same eight as PR-1e-1 caveat 2. They die by FAIL only because T20, T21 and the T12 child trace lines executed inside `format.py` with `sys.settrace` and fail after 5000 lines. If tracing is disabled, these mutants would hang until the runner's 300 s timeout instead of failing.
> 5. The runner's own kill rule still accepts an ERROR: header for the expected test (unchanged since PR-1a-2 v2). The FAIL-only claim for M124 to M196 rests on a separate scratch classification, not on the runner.
> 6. As recorded in PR-1d-2 caveat 5, the 6 older coverage mutants M30, M38, M39, M40, M41 and M42 print ERROR: lines beside their FAIL: header. They are unchanged and still killed. The 0 ERROR claim covers only the 73 new mutants.
> 7. Runtime: the runner runs mutants one after another, each in its own copy and test subprocess. On the box, one mutants run took 22.4 s for 121 mutants and 36.7 s (SymPy on) and 37.2 s (SymPy off) for 194 mutants, about 0.2 s per mutant. The 73 new mutants add about 14 s on the box. Windows CI is NOT MEASURED. The CI suite < 60 s gate must be checked on Windows CI by the Measurer.
> 8. The 73 mutants are the sweep set plus six line-coverage mutants, not an exhaustive set of all possible edits. Mutants and tests share one author, so shared blind spots are possible. Red-team should plant its own format mutants.
> 9. `format.py` is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass. The accepting entry is PR-1f, not this slice.
> 10. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-mutants-pr1e-2
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: buildlog.py check = 107 entries, 0 problems. Search for format mutant and stage1 checker found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-23. Patterns PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: Option A ruling bddac73d; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1d split ruling 65be0d8d; cap-scope clarification 55f8e030; PR-1d-1 v2 card 04812132; PR-1d-2 card 25a532e3; PR-1e-1 card 9e6e8195; Overseer PR-1e-1 pre-code GO and naming ruling 644319ed; reference prototype a04c907f; base prototype PR-1e-1 v1.

## 1. Hypothesis (one sentence)
If PR-1e-2 extends only `scripts/stage1_v2_checker_mutants.py` with 73 format mutants M124 to M196 on top of PR-1e-1, leaving the checker package and tests unchanged, then all 194 mutants are killed with 0 survivors, every new mutant dies by a FAIL: header with no ERROR: in SymPy on, off, blocked-on and blocked-off, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
PLAN.md line 60 (Option A, 28ecb9de), verbatim: "- Do: lexer, closed grammar, typed IR, exact rational evaluator, certificates, and an independent pure-stdlib checker package (`scripts/stage1_v2_checker/`, allowed stdlib imports only: `fractions`, `hashlib`, `math`, `types`, `datetime`; zero imports from parser, `scripts/*`, `sympy`, `re`, `json`, `os`, or `sys`), split into single-responsibility modules of `<= 300` physical lines each and `<= 1,600` total physical lines across all 7 families (no code-golfing or semicolon packing) behind `exact_router="shadow"`. The old engine still answers."
PLAN.md Exit PR-A line (line 62 in the Option A PLAN 28ecb9de, line 61 before the amendment), verbatim: "- Exit PR-A (the Overseer's gates): 0 HARD in both modes; `checker_accepts_tampered == 0` over ≥ 200 mutants; `verified_without_certificate == 0`; `verified_with_model_provenance == 0`; zero per-id regressions on the frozen 132, with every newly answered id listed; 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote **independently of the grammar**; laptop warm parse+check p95 ≤ 50 ms; CI suite < 60 s."
1. 0 HARD in both modes.
2. checker_accepts_tampered == 0 over ≥ 200 mutants.
3. verified_without_certificate == 0.
4. verified_with_model_provenance == 0.
5. zero per-id regressions on the frozen 132, with every newly answered id listed.
6. 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote independently of the grammar.
7. laptop warm parse+check p95 ≤ 50 ms.
8. CI suite < 60 s.

Also copied, not loosened:
- bddac73d Option A: pure-stdlib checker package, allowed stdlib imports only fractions, hashlib, math, types, datetime; modules <= 300 physical lines each and <= 1,600 total; no code-golfing or semicolon packing; <= 300 counted lines per PR.
- 55f8e030 ruling 1 and 2: the <= 300 physical-line per-module cap and <= 1,600 total cap bind only .py files inside `scripts/stage1_v2_checker/`; `scripts/stage1_v2_checker_tests.py` and `scripts/stage1_v2_checker_mutants.py` are not bound, and PR-1e-2 keeps the runner in one file past 300 physical lines without splitting. Ruling 3: the <= 300 counted-diff cap per PR and zero semicolon packing still apply.
- 644319ed: PR-1e-1 = section F `format.py`, PR-1e-2 = mandatory serial format killer mutants, PR-1f = scalar accepting slice (reference a04c907f lines 554 to 573).
- 50c531ed Q3 conditions, all three: direct unit tests and killer mutants with 0 survivors plus an explicit test that public `verify_certificate(...)` returns False; disclosure that the slice accepts nothing and claims no Step 5 gate pass; serial merge with the accepting slice before PR-2.
- 65be0d8d pattern, applied to this serial pair: every new mutant must die by FAIL:, not ERROR:; 0 survivors across all mutants in SymPy ON, OFF and blocked; forecast <= 285, hard cap <= 300 counted diff.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
One file: `scripts/stage1_v2_checker_mutants.py` (331 to 414 physical lines; allowed past 300 by 55f8e030). Adds M124 to M196 to MUTANTS and IDS, adds the T20 and T21 test names, and updates the docstring and argparse description. No change to the kill rule, run_copy, judge, `--self-test`, the checker package or the tests. The 121 existing mutant tuples M01 to M07, M09, M11 to M123 are unchanged (checked by loading both runners). The other eight files are byte-identical to PR-1e-1 v1.

Counted diff, three-dot git diff --numstat against the PR-1e-1 v1 base: 87  4  `scripts/stage1_v2_checker_mutants.py`, total 91 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-mutants` 121 to 194 on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 95 <= 285, and 205 under the 300 hard cap.

New mutants (all in `format.py`; each old_exact occurs exactly once; 73 distinct old and new pairs; kill kind in SymPy on, off, blocked-on, blocked-off, identical). Each old_exact is the whole source line, with its indentation:

| id | line | change | test | kill |
|---|---|---|---|---|
| M124 | L5 | type(node) is dict to is not dict | T20 | FAIL |
| M125 | L5 | type(node) is dict to isinstance(node, dict) | T20 | FAIL |
| M126 | L5 | dict test to False | T20 | FAIL |
| M127 | L5 | dict test to True | T20 | FAIL |
| M128 | L6 | and to or | T20 | FAIL |
| M129 | L6 | node == "rat_lit" to != | T20 | FAIL |
| M130 | L6 | in ("dec", "pct") to not in | T20 | FAIL |
| M131 | L6 | literal test to False | T20 | FAIL |
| M132 | L6 | literal test to True | T20 | FAIL |
| M133 | L7 | return True to return False | T20 | FAIL |
| M134 | L8 | any to all over dict values (line not in sweep) | T20 | FAIL |
| M135 | L9 | type(node) is list to is not list | T20 | FAIL |
| M136 | L9 | type(node) is list to isinstance(node, list) | T20 | FAIL |
| M137 | L9 | list test to False | T20 | FAIL |
| M138 | L9 | list test to True | T20 | FAIL |
| M139 | L10 | any to all over list items (line not in sweep) | T20 | FAIL |
| M140 | L11 | return False to return True | T20 | FAIL |
| M141 | L15 | denominator == 1 to != 1 | T21 | FAIL |
| M142 | L15 | denominator == 1 to == 0 | T21 | FAIL |
| M143 | L15 | denominator == 1 to == 2 | T21 | FAIL |
| M144 | L15 | integer test to False | T21 | FAIL |
| M145 | L15 | integer test to True | T21 | FAIL |
| M146 | L16 | str(value.numerator) to str(value.denominator) (line not in sweep) | T21 | FAIL |
| M147 | L17 | prefer_decimal test to False | T21 | FAIL |
| M148 | L17 | prefer_decimal test to True | T21 | FAIL |
| M149 | L18 | twos starts at 1 | T21 | FAIL |
| M150 | L18 | fives starts at 1 | T21 | FAIL |
| M151 | L19 | while rest % 2 == 0 to != 0 (runaway) | T21 | FAIL |
| M152 | L19 | rest % 2 == 0 to == 1 | T21 | FAIL |
| M153 | L19 | rest % 2 to rest % 1 (runaway) | T21 | FAIL |
| M154 | L19 | rest % 2 to rest % 3 | T21 | FAIL |
| M155 | L19 | twos loop test to False | T21 | FAIL |
| M156 | L19 | twos loop test to True (runaway) | T21 | FAIL |
| M157 | L20 | twos + 1 to twos + 0 | T21 | FAIL |
| M158 | L20 | twos + 1 to twos + 2 | T21 | FAIL |
| M159 | L20 | rest // 2 to rest // 1 (runaway) | T21 | FAIL |
| M160 | L20 | rest // 2 to rest // 3 (runaway) | T21 | FAIL |
| M161 | L20 | twos + 1 to twos - 1 | T21 | FAIL |
| M162 | L21 | while rest % 5 == 0 to != 0 (runaway) | T21 | FAIL |
| M163 | L21 | rest % 5 == 0 to == 1 | T21 | FAIL |
| M164 | L21 | rest % 5 to rest % 4 | T21 | FAIL |
| M165 | L21 | rest % 5 to rest % 6 | T21 | FAIL |
| M166 | L21 | fives loop test to False | T21 | FAIL |
| M167 | L21 | fives loop test to True (runaway) | T21 | FAIL |
| M168 | L22 | fives + 1 to fives + 0 | T21 | FAIL |
| M169 | L22 | fives + 1 to fives + 2 | T21 | FAIL |
| M170 | L22 | rest // 5 to rest // 4 | T21 | FAIL |
| M171 | L22 | rest // 5 to rest // 6 (runaway) | T21 | FAIL |
| M172 | L22 | fives + 1 to fives - 1 | T21 | FAIL |
| M173 | L23 | max(twos, fives) to min(twos, fives) (line not in sweep) | T21 | FAIL |
| M174 | L24 | and to or | T21 | FAIL |
| M175 | L24 | places <= 24 to < 24 | T21 | FAIL |
| M176 | L24 | places <= 24 to == 24 | T21 | FAIL |
| M177 | L24 | places <= 24 to > 24 | T21 | FAIL |
| M178 | L24 | rest == 1 to rest != 1 | T21 | FAIL |
| M179 | L24 | rest == 1 to rest == 0 | T21 | FAIL |
| M180 | L24 | rest == 1 to rest == 2 | T21 | FAIL |
| M181 | L24 | places <= 24 to <= 23 | T21 | FAIL |
| M182 | L24 | places <= 24 to <= 25 | T21 | FAIL |
| M183 | L24 | decimal test to False | T21 | FAIL |
| M184 | L24 | decimal test to True | T21 | FAIL |
| M185 | L25 | zfill(places + 1) to zfill(places + 0) | T21 | FAIL |
| M186 | L25 | zfill(places + 1) to zfill(places + 2) | T21 | FAIL |
| M187 | L25 | 2 ** (...) to 1 ** (...) | T21 | FAIL |
| M188 | L25 | 2 ** (...) to 3 ** (...) | T21 | FAIL |
| M189 | L25 | 5 ** (...) to 4 ** (...) | T21 | FAIL |
| M190 | L25 | 5 ** (...) to 6 ** (...) | T21 | FAIL |
| M191 | L25 | zfill(places + 1) to zfill(places - 1) | T21 | FAIL |
| M192 | L26 | rstrip("0") to rstrip("1") (line not in sweep) | T21 | FAIL |
| M193 | L27 | value < 0 to value == 0 | T21 | FAIL |
| M194 | L27 | value < 0 to value > 0 | T21 | FAIL |
| M195 | L27 | value < 0 to value < 1 | T21 | FAIL |
| M196 | L28 | "/" to ":" (line not in sweep) | T21 | FAIL |

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests` 21: 21/21 OK, exit 0; 20 and 22 exit 1.
- mutants `--expect-mutants` 194 `--expect-tests` 21: mutants=194 killed=194 survived=0, exit 0; 193, 195 and missing `--expect-mutants` exit 1; `--expect-tests` 19 exits 1.
- `--self-test` `--expect-tests` 21: self-test PASS, exit 0.
- Per-mutant classification: 73/73 new mutants exit 1, have a FAIL: header for their expected test, and have no ERROR: anywhere in stdout or stderr, in all four modes. 17 are killed by T20 and 56 by T21. 0 survivors, 0 timeouts, 0 invalid mutants.
- Single-run wall clock on the box: tests 0.19 s (on) and 0.18 s (off); mutants 36.70 s (on) and 37.15 s (off), against 22.45 s and 22.39 s for 121 mutants on the PR-1e-1 v1 base.
- Direct calls: `verify_certificate` returns False for (None, None, None), ("q", {}, "5") and ("", "", "").
- Package physical lines: 13 + 132 + 133 + 100 + 28 + 112 + 93 = 611 <= 1,600; every package module <= 300. 0 semicolon tokens in all nine Python files. 0 CR bytes. Longest runner line 261.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with BRAIN_VAULT_DIR pointed at a nonexistent path:
- uv run --frozen python `scripts/stage1_v2_checker_tests.py` `--expect-tests` 21 in both SymPy modes; exit 0 only on exactly 21.
- uv run --frozen python `scripts/stage1_v2_checker_mutants.py` `--expect-mutants` 194 `--expect-tests` 21 in both SymPy modes; exit 0 only on 194 killed and 0 survivors.
- git diff --numstat <base>...HEAD recorded; must be <= 300 (forecast <= 285 including the `scripts/test_all.py` update).
- A separate per-mutant run recording stderr headers, to confirm each of M124 to M196 dies by FAIL: with no ERROR:.
- The Windows CI suite time recorded by the Measurer, to check CI suite < 60 s with 194 mutants.

Disclosure (Q3 condition 2): PR-1e-2 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The runner counts ERROR kills (caveat 5), so the FAIL-only claim rests on the separate scratch check.
- The 3 excluded survivors are argued equivalent, not proved (caveat 2), and two more equivalent-looking survivors outside the sweep are disclosed (caveat 3).
- Runaway-loop kills depend on `sys.settrace` (caveat 4).
- The added runtime may matter on Windows CI, which is not measured (caveat 7).
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 644319ed, 55f8e030, 9e6e8195, 25a532e3 and 50c531ed, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1e-1, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps the 121 existing mutants unchanged, keeps every new format mutant killed by FAIL: with no ERROR: in SymPy on, off and blocked with 0 survivors and 0 timeouts, keeps the runner in one file, changes no checker or test file, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
