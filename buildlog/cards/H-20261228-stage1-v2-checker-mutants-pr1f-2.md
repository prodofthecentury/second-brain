# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope:** Overseer pre-code GO 644319ed names PR-1f the scalar accepting slice (reference a04c907f lines 554 to 573). PR-1f-1 (card 9784379c) wired `verify_certificate` in `__init__.py` and added T22, T23 and T24. This card is the mandatory serial PR-1f-2: scalar accepting killer mutants in the single-file runner (55f8e030).
> **Serial dependency:** PR-1f-2 code may start only after PR-1f-1 (card 9784379c) has landed through the Builder. This card is stacked on the PR-1f-1 v1 prototype (pr1f-1-v1-prototype/scripts/). This card itself still needs Skeptic, Red-team and Overseer pre-code GO.
> **Failures, caveats and limits first:**
> 1. Tightened selection: 27 new mutants, M197 to M223, not the 45-candidate upper bound named in PR-1f-1 (13 sweep kills plus 32 wiring kills). The 45 candidates hold several variants of the same guard, for example dropping a stage call and replacing its `require` with `require(True)`, or setting `prefer_decimal` to True, to False and to its negation. gork asked for a tight, high-signal set to keep the CI suite under 60 s. The 27 keep one representative per distinct stage call, guard, key, field and branch of the 36-line `__init__.py`, and every statement line from L12 to L35 has at least one new mutant, except the two delimiter lines L28 and L31 of the expected dict, which are covered by the field mutants on L29 and L30. L36 is already covered by M25 (`return False` to `return True`). 27 is one above the suggested 18 to 26 band, because L23 carries two distinct risks (the `check_node` call and its depth argument 1) and L35 `pass` is a separate branch from M25.
> 2. Five argued-equivalent survivors are excluded: the 4 documented in PR-1f-1 (L32 `type(spec) is dict` to `== dict` and to `isinstance(spec, dict)`, L26 `same(certificate["result"], rat_out(value))` to `==`, and dropping `type(spec) is dict and spec.keys() == FORMAT_KEYS and` before `same(spec, expected)`), plus a 5th found by Skeptic (d92bd87d, GO on PR-1f-1): L33 `== answer` to `== certificate["answer"]` (0 flips across 8,321 inputs; `envelope_ok` already requires `certificate["answer"] == answer`). Equivalence is argued, not proved.
> 3. Other survivors found by the card author and not added, all argued equivalent: `Proof(certificate["question"])` and `Proof(question + "")` on L20 (the envelope has already required `certificate["question"] == question`), `check_node(proof, ir, True)` on L23 (True equals 1), `ir = certificate.get("ir")` and `spec = certificate.get("format_spec")` (the envelope has already required the certificate keys), `FORMAT_KEYS` as a set, kinds as a list or set, and `except BaseException` (no test raises KeyboardInterrupt or SystemExit, so a widened catch is not pinned by the tests).
> 4. M222 narrows `except Exception` to `except Reject`. `Reject` is not a name in `__init__.py`, so an exception makes the handler raise NameError. The `verdict` helper turns that into FAIL, so M222 dies by FAIL, not ERROR.
> 5. The runner's own kill rule still accepts an ERROR: header for the expected test (unchanged since PR-1a-2 v2). The FAIL-only claim for M197 to M223 rests on a separate scratch classification, not on the runner.
> 6. As recorded in PR-1d-2 caveat 5, the 6 older coverage mutants M30, M38, M39, M40, M41 and M42 print ERROR: lines beside their FAIL: header. They are unchanged and still killed. The 0 ERROR claim covers only the 27 new mutants.
> 7. Runtime: on the box, one mutants run took 48.43 s (SymPy on) and 48.58 s (off) for 221 mutants, against 42.59 s (on) and 41.85 s (off) for 194 mutants on the PR-1f-1 v1 base. The 27 new mutants add about 6 s on the box, about 0.22 s each. The 45-candidate set would have added about 10 s (FORECAST). Windows CI is NOT MEASURED. The CI suite < 60 s gate must be checked on Windows CI by the Measurer.
> 8. The 27 mutants are one representative per risk, not an exhaustive set of all possible edits. Mutants and tests share one author, so shared blind spots are possible. Red-team should plant its own `__init__.py` mutants.
> 9. Scope: `verify_certificate` accepts scalar arithmetic certificates only and stays False on the 6 remaining families. This slice adds mutants only and claims ZERO full Step 5 gate pass.
> 10. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-mutants-pr1f-2
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = 107 entries, 0 problems. Search for scalar mutant and verify_certificate found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-22, DE-23. Patterns PP-01, PP-04, PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: naming ruling 644319ed; cap-scope clarification 55f8e030; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; Option A ruling bddac73d; PR-1d split ruling 65be0d8d; Overseer PR-1e-2 GO 03da423e; PR-1e-2 card 907176dc; PR-1f-1 card 9784379c; reference prototype a04c907f; base prototype PR-1f-1 v1.

## 1. Hypothesis (one sentence)
If PR-1f-2 extends only `scripts/stage1_v2_checker_mutants.py` with 27 scalar accepting mutants M197 to M223 on top of PR-1f-1, leaving the checker package and tests unchanged, then all 221 mutants are killed with 0 survivors, every new mutant dies by a FAIL: header with no ERROR: in SymPy on plain, off plain, on blocked and off blocked, the counted diff is <= 285, and the mutants run stays under 60 s on the box, while the slice claims no full Step 5 gate pass.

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
- 55f8e030 ruling 1 and 2: the <= 300 physical-line per-module cap and <= 1,600 total cap bind only .py files inside `scripts/stage1_v2_checker/`; `scripts/stage1_v2_checker_tests.py` and `scripts/stage1_v2_checker_mutants.py` are not bound, and PR-1f-2 keeps the runner in one file. Ruling 3: the <= 300 counted-diff cap per PR and zero semicolon packing still apply.
- 644319ed: PR-1f = scalar accepting slice (reference a04c907f lines 554 to 573).
- fe87c71e ruling 3 as updated by 644319ed: the scalar accepting slice PR-1f merged with golden acceptance and 0 surviving mutants before PR-2 parser starts.
- 50c531ed Q2 and Q3: fail closed on unknown query_kind, unknown op or any exception, and the accepting slice merges serially with golden acceptance, tamper rejection and 0 surviving mutants before PR-2.
- 65be0d8d pattern, applied to this serial pair: every new mutant must die by FAIL:, not ERROR:; 0 survivors across all mutants in SymPy ON, OFF and blocked; <= 300 counted diff.

Separation: this slice adds killer mutants for the scalar accepting wiring. It makes no new acceptance claim and claims no full Step 5 gate pass.

## 3. Smallest change that tests it
One file: `scripts/stage1_v2_checker_mutants.py` (414 to 447 physical lines; allowed past 300 by 55f8e030). Adds M197 to M223 to MUTANTS and IDS, adds the T22, T23 and T24 test names, and updates the docstring and argparse description. No change to the kill rule, run_copy, judge, `--self-test`, the checker package or the tests. The 194 existing mutant tuples and IDS are unchanged (checked by loading both runners). The other eight files are byte-identical to PR-1f-1 v1.

Counted diff, three-dot git diff --numstat against the PR-1f-1 v1 base: 37  4  `scripts/stage1_v2_checker_mutants.py`, total 41 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-mutants` 194 to 221 on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 45 <= 285, and under the 300 hard cap.

New mutants (all in `__init__.py`; each old_exact occurs exactly once; 27 distinct old and new pairs; kill kind identical in SymPy on plain, off plain, on blocked and off blocked). Each old_exact is the whole source line, with its indentation:

| id | line | change | test | kill |
|---|---|---|---|---|
| M197 | L12 | FORMAT_KEYS drops "rounding_places" | T22 | FAIL |
| M198 | L18 | envelope_ok call replaced by pass | T23 | FAIL |
| M199 | L18 | kinds ("arithmetic",) widened with "percent" | T23 | FAIL |
| M200 | L19 | ir read from certificate["steps"] | T22 | FAIL |
| M201 | L20 | Proof(question) to Proof("") | T22 | FAIL |
| M202 | L21 | span_of(ir) replaced by 0, len(question) | T22 | FAIL |
| M203 | L22 | frame call replaced by pass | T22 | FAIL |
| M204 | L22 | frame dot_needs_lead True to False | T23 | FAIL |
| M205 | L23 | check_node call replaced by pass | T22 | FAIL |
| M206 | L23 | check_node depth 1 to 2 | T24 | FAIL |
| M207 | L24 | coverage_complete call replaced by pass | T24 | FAIL |
| M208 | L25 | replay_steps call replaced by pass | T22 | FAIL |
| M209 | L26 | result check replaced by pass | T23 | FAIL |
| M210 | L27 | spec read from certificate["result"] | T22 | FAIL |
| M211 | L29 | expected style "bare_number" to "decimal" | T22 | FAIL |
| M212 | L29 | expected prefer_decimal has_decimal(ir) negated | T22 | FAIL |
| M213 | L29 | expected force_decimal False to True | T22 | FAIL |
| M214 | L30 | expected unit_display None to "m" | T22 | FAIL |
| M215 | L30 | expected rounding_mode None to "half_up" | T22 | FAIL |
| M216 | L30 | expected rounding_places None to 2 | T22 | FAIL |
| M217 | L32 | format_spec check replaced by pass | T23 | FAIL |
| M218 | L32 | same(spec, expected) to spec == expected | T23 | FAIL |
| M219 | L33 | formatted == answer to != answer | T22 | FAIL |
| M220 | L33 | success return replaced by return False | T22 | FAIL |
| M221 | L33 | format_rational prefer_decimal negated | T22 | FAIL |
| M222 | L34 | except Exception to except Reject | T24 | FAIL |
| M223 | L35 | except body pass to return True | T24 | FAIL |

Measured in scratch, modes SymPy on plain, off plain, on blocked and off blocked, identical:
- tests `--expect-tests` 24: 24/24 OK, exit 0; 23 and 25 exit 1.
- mutants `--expect-mutants` 221 `--expect-tests` 24: mutants=221 killed=221 survived=0, exit 0; 220, 222 and missing `--expect-mutants` exit 1; `--expect-tests` 21 exits 1.
- `--self-test` `--expect-tests` 24: self-test PASS, exit 0.
- Per-mutant classification: 27/27 new mutants exit 1, have a FAIL: header for their expected test, and have no ERROR: anywhere in stdout or stderr, in all four modes. 17 are expected by T22, 6 by T23 and 4 by T24. 0 survivors, 0 timeouts, 0 invalid mutants.
- Single-run wall clock on the box: tests 0.20 s (on) and 0.21 s (off); self-test 0.26 s (on) and 0.26 s (off); mutants 48.43 s (on) and 48.58 s (off), against 42.59 s and 41.85 s for 194 mutants on the PR-1f-1 v1 base.
- Package physical lines: 36 + 132 + 133 + 100 + 28 + 112 + 93 = 634 <= 1,600; every package module <= 300. 0 semicolon tokens in all nine Python files. 0 CR bytes. Longest runner line 268. 0 __pycache__ or .pyc files.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with BRAIN_VAULT_DIR pointed at a nonexistent path:
- uv run --frozen python `scripts/stage1_v2_checker_tests.py` `--expect-tests` 24 in both SymPy modes; exit 0 only on exactly 24.
- uv run --frozen python `scripts/stage1_v2_checker_mutants.py` `--expect-mutants` 221 `--expect-tests` 24 in both SymPy modes; exit 0 only on 221 killed and 0 survivors.
- uv run --frozen python `scripts/stage1_v2_checker_mutants.py` `--self-test` `--expect-tests` 24; exit 0 only on self-test PASS.
- git diff --numstat <base>...HEAD recorded; must be <= 300 (must be <= 285 including the `scripts/test_all.py` update).
- A separate per-mutant run recording stderr headers, to confirm each of M197 to M223 dies by FAIL: with no ERROR:.
- The Windows CI suite time recorded by the Measurer, to check CI suite < 60 s with 221 mutants.

Disclosure: PR-1f-2 adds mutants only, `verify_certificate` accepts scalar arithmetic only, and this slice claims ZERO full Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The runner counts ERROR kills (caveat 5), so the FAIL-only claim rests on the separate scratch check.
- The 5 excluded survivors (4 from PR-1f-1 plus Skeptic d92bd87d `== answer` to `== certificate["answer"]`) are argued equivalent, not proved (caveat 2), and more equivalent-looking survivors are disclosed (caveat 3).
- One representative per risk can miss a variant that behaves differently (caveat 8).
- The added runtime may matter on Windows CI, which is not measured (caveat 7).
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 644319ed, 55f8e030, 9784379c, 907176dc, 03da423e and 50c531ed, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1f-1, keeps `verify_certificate` accepting scalar arithmetic only and False on the 6 remaining families, keeps the 194 existing mutants unchanged, keeps every new scalar mutant killed by FAIL: with no ERROR: in SymPy on, off and blocked with 0 survivors and 0 timeouts, keeps the runner in one file, changes no checker or test file, keeps the mutants run within the CI suite < 60 s gate, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
