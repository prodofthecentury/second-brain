# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 27 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope:** Overseer ruling 928564a5 splits PR-1b (section C, `coverage.py`) into PR-1b-1 (card v2 936d0d86, Skeptic GO 8b975fc4, Red-team GO b12841ca, Overseer pre-code GO 700295ed) and PR-1b-2 (this card: coverage killer mutants M28 to M35 plus extra coverage mutants, mandatory immediately behind PR-1b-1).
> **Failures, caveats and limits first:**
> 1. The runner's own kill rule still accepts an `ERROR:` header for the expected test (unchanged from PR-1a-2 v2, disclosed there). The FAIL-only requirement for the 28 new mutants is therefore checked by a separate scratch script, not by the runner. A future edit could turn a FAIL kill into an ERROR kill and the runner would still exit 0.
> 2. 28 new mutants pin the guard families listed in section 3, but they are a sample, not an exhaustive sweep of `coverage.py`. Mutants and tests share one author, so shared blind spots are possible. Red-team should plant its own coverage mutants.
> 3. Some precedence-table changes die by ERROR, not FAIL, because they tighten a guard and make an accepted case raise `Reject` outside `self.rejects`: `"div": 2` to 1, `"add": 1` to 2, `"mul": 2` to 1, `"mod": 2` to 1, `"mul": 2` to 3 and `"pow": 4` to 2 all died by ERROR in SymPy on and off. M54 uses `"sub": 1` to 2, which died by FAIL. `"div": 2` to 3 and `"add": 1` to 0 also died by FAIL and are spare choices.
> 4. `normal_words` mutants that drop `.lower()` or the SYMBOL_MAP mapping died with both a FAIL header (T14) and an ERROR header (T15), so they are not used.
> 5. An earlier aborted run had built this prototype directory from PR-1b-1 v1 tests (no card, never delivered). Its mutants file was kept only as a source of mutant ideas; the directory was wiped and rebuilt from PR-1b-1 v2, and the five unchanged files are byte-identical to PR-1b-1 v2.
> 6. `coverage.py` is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 7. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261227-stage1-v2-checker-mutants-pr1b-2
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `67 entries, 0 problems`. Search for coverage and for mutant found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14. Patterns PP-06, PP-07, PP-09, PP-10.
- Inputs read: split ruling 928564a5; Option A ruling bddac73d; Q1-Q2 split ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1a-1 v4 GO 902de954; PR-1a-2 v2 GO 74f468cb; PR-1a-3 v2 card 6bb38d9c; PR-1b-1 v2 card 936d0d86; Skeptic GO 8b975fc4; Red-team GO b12841ca; Overseer GO 700295ed; base prototype PR-1b-1 v2.

## 1. Hypothesis (one sentence)
If PR-1b-2 extends only `scripts/stage1_v2_checker_mutants.py` with 28 coverage mutants M28 to M55 on top of PR-1b-1 v2, leaving the checker package and tests unchanged, then all 53 mutants are killed with 0 survivors, every new mutant dies by a `FAIL:` header with no `ERROR:` header in SymPy on, off, blocked-on and blocked-off, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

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
- 928564a5 ruling 2, PR-1b-2: killer mutants M28 to M35 plus any additional coverage mutants required to pin the newly tested guards; every new mutant must die by `FAIL:`, not `ERROR:`; 0 survivors across all mutants in SymPy ON, OFF and blocked; forecast <= 285, hard cap <= 300 counted diff; mandatory immediately behind PR-1b-1.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
One file: `scripts/stage1_v2_checker_mutants.py` (174 to 213 physical lines). Adds M28 to M55 to `MUTANTS` and `IDS`, adds the T14 and T15 test names, and updates the docstring and argparse description. No change to the kill rule, `run_copy`, `judge`, `--self-test`, the checker package or the tests. The 25 existing mutants M01 to M07, M09, M11 to M27 are unchanged (tuple equality checked).

Counted diff, three-dot `git diff --numstat` against the PR-1b-1 v2 base: `42  3  scripts/stage1_v2_checker_mutants.py`, total 45 <= 285.

New mutants (all in `coverage.py`; expected test and kill kind in SymPy on, off, blocked-on, blocked-off, identical):

| id | guard family | change | test | kill |
|---|---|---|---|---|
| M28 | Proof parentheses, unmatched close | `require(len(stack) > 0)` becomes `pass` | T14 | FAIL |
| M29 | Proof.mark overlap | overlap `require` deleted | T14 | FAIL |
| M30 | grouped, function-call identifier | FUNCTIONS check becomes `if False:` | T14 | FAIL |
| M31 | operator_gap `(` skip loop | loop becomes `while False:` | T15 | FAIL |
| M32 | surface_ok allowed-symbol table | table `require` deleted | T15 | FAIL |
| M33 | surface_ok "x"/"X" spacing | `spaced and` dropped | T15 | FAIL |
| M34 | surface_ok lopsided minus, once only | `and proof.lopsided_used == 0` dropped | T15 | FAIL |
| M35 | precedence_ok unary under pow on the left | `require` becomes `require(True)` | T15 | FAIL |
| M36 | Proof.mark strict int types | type checks dropped | T14 | FAIL |
| M37 | Proof parentheses, unmatched open | `require(not stack)` deleted | T14 | FAIL |
| M38 | grouped identifier, `isalpha` | `isalpha` part dropped | T14 | FAIL |
| M39 | grouped wrapping parenthesis | `!= "("` becomes `== "("` | T14 | FAIL |
| M40 | grouped non-matching outer parenthesis | middle check becomes `if False:` | T14 | FAIL |
| M41 | operator_gap `)` skip loop | loop becomes `while False:` | T15 | FAIL |
| M42 | operator_gap exact gap span | returns `start, end` instead of `index, tail` | T15 | FAIL |
| M43 | surface_ok minus spacing before | space-before check dropped | T15 | FAIL |
| M44 | precedence_ok right side, right-associative pow | becomes `child_prec >= parent_prec` | T15 | FAIL |
| M45 | precedence_ok left side, left-associative ops | becomes `child_prec >= parent_prec` | T15 | FAIL |
| M46 | precedence_ok binary child op checks | keeps only `kind == "binary"` | T15 | FAIL |
| M47 | normal_words whitespace collapse | `" ".join(...split())` becomes `.strip()` | T14 | FAIL |
| M48 | span_of strict int types | both `type(...) is int` become `isinstance` | T14 | FAIL |
| M49 | T12 dynamic import | plants `__import__("json")` in `operator_gap` | T12 | FAIL |
| M50 | grouped identifier, underscore | `or ... == "_"` dropped | T14 | FAIL |
| M51 | Proof.mark lower bound | `0 <= start` dropped | T14 | FAIL |
| M52 | surface_ok Skeptic C20 guard | `and text.strip(" ") in ("x", "X")` dropped | T15 | FAIL |
| M53 | span_of strict list type | `type(span) is list` becomes `isinstance(span, list)` | T14 | FAIL |
| M54 | precedence table level | `"sub": 1` becomes `"sub": 2` | T15 | FAIL |
| M55 | Proof.left boundary (Red-team leading-space mutant) | `index > 0` becomes `index > 1` | T14 | FAIL |

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 15`: 15/15 OK, exit 0; 14 and 16 exit 1.
- mutants `--expect-mutants 53 --expect-tests 15`: mutants=53 killed=53 survived=0, exit 0; 52, 54 and missing `--expect-mutants` exit 1; `--expect-tests 14` exits 1.
- `--self-test --expect-tests 15`: self-test PASS, exit 0.
- Per-mutant classification: 28/28 new mutants have `FAIL:` on stderr and no `ERROR:` on stderr or stdout, rc 1, no timeout, in all four modes. The 25 old mutants are also FAIL-only.
- Each new `old_exact` occurs exactly once in `coverage.py`.
- Package physical lines: 13 + 100 + 112 + 133 = 358 <= 1,600. 0 semicolon tokens in all six Python files. Five unchanged files byte-identical to PR-1b-1 v2.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 15` in both SymPy modes; exit 0 only on exactly 15.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 53 --expect-tests 15` in both SymPy modes; exit 0 only on 53 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 (forecast <= 285).
- A separate per-mutant run recording stderr headers, to confirm each of M28 to M55 dies by `FAIL:` with no `ERROR:`.

Disclosure (Q3 condition 2): PR-1b-2 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The runner counts ERROR kills (caveat 1), so the FAIL-only claim rests on the separate scratch check.
- 28 mutants cannot cover every guard; equivalent survivors argued in PR-1b-1 v2 are not targeted.
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites 928564a5, 936d0d86, 8b975fc4 and b12841ca, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1a slices and PR-1b-1, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps the 25 existing mutants unchanged, keeps every new coverage mutant killed by `FAIL:` with no `ERROR:` in SymPy on, off and blocked with 0 survivors, changes no checker or test file, and shows a measured counted diff <= 285 with no semicolon packing.
