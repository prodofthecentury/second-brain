# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope:** Overseer ruling 65be0d8d names PR-1d = section E (`replay.py`) and approves the serial sub-split PR-1d-1 (replay.py plus T18 and T19 plus T12 calls) and PR-1d-2 (this card: replay killer mutants M90 to M123, mandatory immediately behind PR-1d-1).
> **Serial dependency:** PR-1d-2 code may start only after PR-1d-1 has landed through the Builder. This card is stacked on the PR-1d-1 v2 prototype (card 04812132), which supersedes PR-1d-1 v1 (44c86f26) after Red-team f8fd1899 NO-GO on v1. PR-1d-1 v2 still needs its own pre-code review. This card itself still needs Skeptic, Red-team and Overseer pre-code GO.
> **Failures, caveats and limits first:**
> 1. Floor and ceil rounding, and min and max, have no FAIL-only mutant with the locked tests. Their results are checked only by positive `assertEqual` calls, so a wrong result raises Reject there and dies by ERROR. Rechecked on the PR-1d-1 v2 base, SymPy on and off: swapping min and max, turning floor into ceil or ceil into floor, and skipping the min, max, floor or abs branch all died by ERROR. Not targeted. M116 drops `require(name == "ceil")`, which pins the unknown-function-name rejection, not ceil rounding.
> 2. Mod domain is pinned only as a whole and at the divisor bound: dropping `left.denominator == 1 and`, ` and right.denominator == 1` or ` and left >= 0` alone still survives on the v2 base, because the recorded out then differs and the strict out check still rejects. M102 drops the whole mod domain check and M103 drops ` and right > 0`. Modulus 1 acceptance is pinned by a positive test; tightening `right > 0` to `right > 1` died by ERROR on the v1 base, so it is not used.
> 3. M95 was written for the v1 base, where dropping `op == node["op"] and` alone survived. On the v2 base that plain drop is killed, and M121 is that plain drop. M95 is kept: it drops the same op check and then sets `op = node["op"]` before dispatch. Both die by FAIL only.
> 4. The runner's own kill rule still accepts an `ERROR:` header for the expected test (unchanged since PR-1a-2 v2). The FAIL-only claim for M90 to M123 rests on a separate scratch classification, not on the runner.
> 5. The 6 older coverage mutants M30, M38, M39, M40, M41 and M42 still print `ERROR:` lines beside their `FAIL:` header. They are unchanged and still killed. The 0 ERROR claim covers only the 34 new mutants.
> 6. An earlier draft of this slice was stacked on PR-1d-1 v1 and put the replay table in a separate sibling file to keep the runner at or under 300 physical lines. Overseer clarification 55f8e030 then ruled that the 300-line file cap binds only `scripts/stage1_v2_checker/`, so the sibling file was removed. The draft was then restacked on PR-1d-1 v2. The final prototype changes only the runner.
> 7. The 34 mutants are a sample, not an exhaustive sweep of replay.py. Mutants and tests share one author, so shared blind spots are possible. Red-team should plant its own replay mutants.
> 8. `replay.py` is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 9. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-mutants-pr1d-2
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `107 entries, 0 problems`. Search for replay mutant and stage1 checker found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-23. Patterns PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: Option A ruling bddac73d; Q1-Q2 ruling fe87c71e; PR-1d split ruling 65be0d8d; cap-scope clarification 55f8e030; Skeptic PR-1c-2 review b2f23eda; PR-1c-2 card 08335751; PR-1d-1 card 44c86f26; Skeptic PR-1d-1 review 110d1f14; Red-team PR-1d-1 review f8fd1899; PR-1d-1 v2 card 04812132; base prototype PR-1d-1 v2.

## 1. Hypothesis (one sentence)
If PR-1d-2 extends only `scripts/stage1_v2_checker_mutants.py` with 34 replay mutants M90 to M123 on top of PR-1d-1 v2, leaving the checker package and tests unchanged, then all 121 mutants are killed with 0 survivors, every new mutant dies by a `FAIL:` header with no `ERROR:` in SymPy on, off, blocked-on and blocked-off, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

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
- 55f8e030 ruling 1 and 2: the <= 300 physical-line per-module cap and <= 1,600 total cap bind only .py files inside `scripts/stage1_v2_checker/`; `scripts/stage1_v2_checker_tests.py` and `scripts/stage1_v2_checker_mutants.py` are not bound, and PR-1d-2 may take the runner past 300 physical lines without splitting. Ruling 3: the <= 300 counted-diff cap per PR and zero semicolon packing still apply.
- fe87c71e ruling 3: modular ladder PR-1a to PR-1i, every PR <= 300 counted lines, scalar accepting slice PR-1e before PR-2.
- 50c531ed Q3 conditions, all three: direct unit tests and killer mutants with 0 survivors plus an explicit test that public `verify_certificate(...)` returns False; disclosure that the slice accepts nothing and claims no Step 5 gate pass; serial merge with the accepting slice before PR-2.
- 65be0d8d ruling 2: PR-1d-2 (killer mutants for replay.py) is the mandatory serial follow-up to PR-1d-1. From 928564a5 ruling 2, applied to this serial pair: every new mutant must die by `FAIL:`, not `ERROR:`; 0 survivors across all mutants in SymPy ON, OFF and blocked; forecast <= 285, hard cap <= 300 counted diff.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
One file: `scripts/stage1_v2_checker_mutants.py` (287 to 331 physical lines; allowed past 300 by 55f8e030). Adds M90 to M123 to `MUTANTS` and `IDS`, adds the T18 and T19 test names, and updates the docstring and argparse description. No change to the kill rule, `run_copy`, `judge`, `--self-test`, the checker package or the tests. The 87 existing mutant tuples M01 to M07, M09, M11 to M89 are unchanged (checked by loading both runners). The other seven files are byte-identical to PR-1d-1 v2.

Line-cap check: Skeptic b2f23eda noted 287 lines left 13 lines of headroom under a 300-line cap on the runner, and Skeptic 110d1f14 note 4 asked the Overseer whether that cap binds the runner. 55f8e030 answers: it does not. So the runner grows to 331 lines in one file, with no sibling module.

Counted diff, three-dot `git diff --numstat` against the PR-1d-1 v2 base: `48  4  scripts/stage1_v2_checker_mutants.py`, total 52 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-mutants 87` to `121` on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 56 <= 285, and 244 under the 300 hard cap.

New mutants (all in `replay.py`; each `old_exact` occurs exactly once; 34 distinct `old_exact` texts; kill kind in SymPy on, off, blocked-on, blocked-off, identical):

| id | guard family | change | test | kill |
|---|---|---|---|---|
| M90 | step id | `step["id"] == "s" + str(index) and ` dropped | T18 | FAIL |
| M91 | step path | ` and step["ir_path"] == path` dropped | T18 | FAIL |
| M92 | literal step op and inputs | literal `require` becomes `require(True)` | T18 | FAIL |
| M93 | unary op name | unary op equality dropped | T18 | FAIL |
| M94 | unary inputs | unary inputs equality dropped | T18 | FAIL |
| M95 | binary step op | op equality dropped, then `op = node["op"]` before dispatch | T18 | FAIL |
| M96 | binary inputs | binary inputs equality dropped | T18 | FAIL |
| M97 | step keys | ` and step.keys() == STEP_KEYS` dropped | T18 | FAIL |
| M98 | step params | ` and step["params"] == {}` dropped | T18 | FAIL |
| M99 | step inputs strict type | `type(step["inputs"]) is list and ` dropped | T18 | FAIL |
| M100 | strict out comparison | `require(same(...))` becomes `require(True)` | T18 | FAIL |
| M101 | division by zero | div `require` becomes `require(True)` | T18 | FAIL |
| M102 | mod domain | mod domain `require` becomes `require(True)` | T18 | FAIL |
| M103 | mod divisor above zero (modulus 1 allowed) | ` and right > 0` dropped | T18 | FAIL |
| M104 | pow domain, 0 ** 0 and 0 ** negative | zero-base ` and not (...)` dropped | T18 | FAIL |
| M105 | pow domain, 0 ** 0 | `right <= 0` becomes `right < 0` | T18 | FAIL |
| M106 | pow exponent cap | ` and abs(right.numerator) <= 64` dropped | T18 | FAIL |
| M107 | pow exponent 65 | `<= 64` becomes `<= 65` | T18 | FAIL |
| M108 | binary result bit cap | binary `require(bits_ok(result))` deleted | T18 | FAIL |
| M109 | power result bit cap | power `require(bits_ok(result))` deleted | T18 | FAIL |
| M110 | sqrt domain (sqrt of zero stays accepted) | `require(args[0] >= 0)` deleted | T19 | FAIL |
| M111 | sqrt perfect square, numerator and denominator | square `require` becomes `require(True)` | T19 | FAIL |
| M112 | sqrt perfect square, numerator | numerator square check dropped | T19 | FAIL |
| M113 | non-function kind | `require(kind == "func")` deleted | T19 | FAIL |
| M114 | function step op | `op == "func_" + name and ` dropped | T19 | FAIL |
| M115 | function inputs | function inputs equality dropped | T19 | FAIL |
| M116 | unknown function name | `require(name == "ceil")` deleted | T19 | FAIL |
| M117 | 64-step cap | `len(steps) <= 64` becomes `<= 65` | T18 | FAIL |
| M118 | steps strict list type | `type(steps) is list and ` dropped | T18 | FAIL |
| M119 | T12 dynamic import | plants `__import__("json")` in `replay` | T12 | FAIL |
| M120 | literal step op alone (L38, pinned by PR-1d-1 v2) | `op == "lit_rat" and ` dropped | T18 | FAIL |
| M121 | binary step op alone (L44, pinned by PR-1d-1 v2) | `op == node["op"] and ` dropped | T18 | FAIL |
| M122 | sqrt denominator square alone (L66, pinned by PR-1d-1 v2) | ` and bottom * bottom == args[0].denominator` dropped | T19 | FAIL |
| M123 | multiplication by zero stays accepted (L49, pinned by PR-1d-1 v2) | `op == "mul" or ` dropped | T18 | FAIL |

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 19`: 19/19 OK, exit 0; 18 and 20 exit 1.
- mutants `--expect-mutants 121 --expect-tests 19`: mutants=121 killed=121 survived=0, exit 0; 120, 122 and missing `--expect-mutants` exit 1; `--expect-tests 18` exits 1.
- `--self-test --expect-tests 19`: self-test PASS, exit 0.
- Per-mutant classification: 34/34 new mutants exit 1, have a `FAIL:` header for their expected test, and have no `ERROR:` anywhere in stdout or stderr, in all four modes.
- Package physical lines: 13 + 132 + 133 + 100 + 112 + 93 = 583 <= 1,600; every package module <= 300. 0 semicolon tokens in all eight Python files. Longest line 247 (tests).

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 19` in both SymPy modes; exit 0 only on exactly 19.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 121 --expect-tests 19` in both SymPy modes; exit 0 only on 121 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 (forecast <= 285 including the `scripts/test_all.py` update).
- A separate per-mutant run recording stderr headers, to confirm each of M90 to M123 dies by `FAIL:` with no `ERROR:`.

Disclosure (Q3 condition 2): PR-1d-2 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The runner counts ERROR kills (caveat 4), so the FAIL-only claim rests on the separate scratch check.
- Floor, ceil, min and max results are pinned only by ERROR kills (caveat 1), and three single mod-domain conditions are masked by the out check (caveat 2).
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 65be0d8d, 55f8e030, 04812132, 110d1f14 and f8fd1899, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1d-1 v2, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps the 87 existing mutants unchanged, keeps every new replay mutant killed by `FAIL:` with no `ERROR:` in SymPy on, off and blocked with 0 survivors, keeps the runner in one file, changes no checker or test file, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
