# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Scope:** Overseer ruling d19fd341 splits PR-1c (section D, `align.py`) into PR-1c-1 (card v2 14eb58f5, Skeptic GO 03953835, Red-team GO 0f210f80, Overseer pre-code GO 24807f54) and PR-1c-2 (this card: alignment killer mutants M56 to M89, mandatory immediately behind PR-1c-1).
> **Serial dependency:** PR-1c-2 code may start only after PR-1c-1 v2 (14eb58f5) has landed through the Builder. The Overseer pre-code GO on 14eb58f5 (24807f54) is on disk; the Builder landing is still required. This card itself still needs Skeptic, Red-team and Overseer pre-code GO.
> **Failures, caveats and limits first:**
> 1. The runner's own kill rule still accepts an `ERROR:` header for the expected test (unchanged since PR-1a-2 v2, disclosed in PR-1b-2 c5707323). The FAIL-only claim for M56 to M89 therefore rests on a separate scratch classification, not on the runner. A later edit could turn a FAIL kill into an ERROR kill and the runner would still exit 0.
> 2. Red-team 0f210f80 LOW #1 still holds: the 6 older coverage mutants M30, M38, M39, M40, M41 and M42 print `ERROR:` lines from T16 or T17 as well as their `FAIL:` header. They are unchanged here and still killed. So the full 87-mutant run is not "0 ERROR" overall; the 0 ERROR claim covers only the 34 new mutants.
> 3. Several alignment guards cannot be pinned by a FAIL-only mutant with the locked tests, because weakening them lets bare `check_node` pass but the composed path `frame` then `check_node` then `coverage_complete` still rejects (Skeptic 03953835 note 4). Measured survivors of weakening: literal keys are killed, but `type(node) is dict`, the L15 span bounds, `raw_format` type and set, unary `start < arg_start`, the unary gap, function name text, the function `(` and `)` checks, function argument span and gap checks, the last-argument end check, binary keys, `end == right_end`, `left_end < right_start`, the squared gap, squared precedence, right precedence and the `var_ref` and `quantity` stubs all survived. These are not targeted. Tightening changes (for example `depth <= 32` to `depth < 32`) die by ERROR because valid inputs then raise, so they are not used.
> 4. Coverage of the requested families is therefore partial: node cap, depth cap and arg-count cap are pinned; strict exact-type checks are pinned for function `name` and `args` only; span containment is pinned for the unary end, the binary start and the binary outer span only; function alignment is pinned for keys, types, arity, comma separation and trailing comma; the composed path is pinned by M88 (`coverage_complete`), M58 and M80 (node counting that the composed helper returns) and M87 (the `lopsided_allowed` flag set by `frame`).
> 5. Two pairs of new mutants share one `old_exact` text: M69 and M70 (`2 <= len(args) <= 16 if`), and M74 and M75 (the binary span `require`). Each text occurs exactly once in `align.py`, and the replacements differ, so both are valid, but the 34 mutants use 32 distinct `old_exact` texts.
> 6. Red-team 0f210f80 LOW #3: same accept or reject is not the same exception. This card claims only that each new mutant is killed by a `FAIL:` header; it makes no equivalence claim about exception classes.
> 7. The 34 mutants are a sample, not an exhaustive sweep of `align.py`. Mutants and tests share one author, so shared blind spots are possible. Red-team should plant its own alignment mutants.
> 8. `align.py` is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 9. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-mutants-pr1c-2
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `67 entries, 0 problems`. Search for align mutant, alignment and mutant found no entry covering this slice. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14. Patterns PP-06, PP-07, PP-09, PP-10.
- Inputs read: split ruling d19fd341; Overseer pre-code GO 24807f54; Skeptic GO 03953835; Red-team GO 0f210f80; PR-1b-2 card c5707323; PR-1b split ruling 928564a5; base prototype PR-1c-1 v2 (mutants db6cea06, align.py 191af356).

## 1. Hypothesis (one sentence)
If PR-1c-2 extends only `scripts/stage1_v2_checker_mutants.py` with 34 alignment mutants M56 to M89 on top of PR-1c-1 v2, leaving the checker package and tests unchanged, then all 87 mutants are killed with 0 survivors, every new mutant dies by a `FAIL:` header with no `ERROR:` header in SymPy on, off, blocked-on and blocked-off, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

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
- d19fd341 ruling 2: PR-1c-2 (alignment killer mutants) is mandatory immediately behind PR-1c-1 in the same serial run, under the same conditions as 928564a5. From 928564a5 ruling 2, applied to this serial pair: every new mutant must die by `FAIL:`, not `ERROR:`; 0 survivors across all mutants in SymPy ON, OFF and blocked; forecast <= 285, hard cap <= 300 counted diff.
- 24807f54 condition 4: note Red-team 0f210f80 LOW #2 (151/231 killed `align.py` mutants died by `ERROR`) when authoring PR-1c-2 mutant assertions. Done: every new mutant was chosen because it died by `FAIL:` only.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
One file: `scripts/stage1_v2_checker_mutants.py` (213 to 287 physical lines). Adds M56 to M89 to `MUTANTS` and `IDS`, adds the T16 and T17 test names, and updates the docstring and argparse description. No change to the kill rule, `run_copy`, `judge`, `--self-test`, the checker package or the tests. The 53 existing mutants M01 to M07, M09, M11 to M55 are unchanged.

Counted diff, three-dot `git diff --numstat` against the PR-1c-1 v2 base: `78  4  scripts/stage1_v2_checker_mutants.py`, total 82 <= 281. With the mandatory `scripts/test_all.py` update (`--expect-mutants 53` to `87` on two lines, +2/-2, 4 counted lines, not in this prototype, counted by arithmetic): 86 <= 285, and 214 under the 300 hard cap.

New mutants (all in `align.py`; expected test and kill kind in SymPy on, off, blocked-on, blocked-off, identical):

| id | guard family | change | test | kill |
|---|---|---|---|---|
| M56 | depth cap | `depth <= 32` becomes `depth <= 33` | T16 | FAIL |
| M57 | node cap | `proof.nodes <= 128` becomes `<= 129` | T17 | FAIL |
| M58 | node counting on the composed path | first `proof.nodes += 1` deleted | T16 | FAIL |
| M59 | literal allowed keys | `require` becomes `require(True)` | T16 | FAIL |
| M60 | literal value match | `require` becomes `require(True)` | T16 | FAIL |
| M61 | unary allowed keys | keys check dropped | T16 | FAIL |
| M62 | unary operator token | token `require` becomes `require(True)` | T16 | FAIL |
| M63 | unary plus token | `else question[start] == "+"` becomes `else True` | T16 | FAIL |
| M64 | unary inner span end | `and arg_end == end` dropped | T16 | FAIL |
| M65 | unary argument kind (precedence framing) | `require` becomes `require(True)` | T16 | FAIL |
| M66 | function allowed keys | `require` becomes `require(True)` | T17 | FAIL |
| M67 | function name strict type | `type(name) is str` becomes `isinstance(name, str)` | T17 | FAIL |
| M68 | function args strict type | `type(args) is list` becomes `isinstance(args, list)` | T17 | FAIL |
| M69 | min/max lower arity | `2 <= len(args)` becomes `1 <= len(args)` | T17 | FAIL |
| M70 | arg-count cap | `len(args) <= 16` becomes `<= 17` | T17 | FAIL |
| M71 | single-argument functions | `len(args) == 1` becomes `len(args) >= 1` | T17 | FAIL |
| M72 | comma separator and trailing comma | comma `require` becomes `require(True)` | T17 | FAIL |
| M73 | unknown node kind | `kind == "binary" and` dropped | T17 | FAIL |
| M74 | binary span start | `start == left_start and` dropped | T17 | FAIL |
| M75 | binary outer span | keeps only `left_end < right_start` | T17 | FAIL |
| M76 | squared/cubed right node kind | `right.get("node") == "rat_lit" and` dropped | T16 | FAIL |
| M77 | squared/cubed right format | `raw_format` check dropped | T16 | FAIL |
| M78 | squared/cubed right denominator | `den` check dropped | T16 | FAIL |
| M79 | squared/cubed right value | `require` becomes `require(True)` | T16 | FAIL |
| M80 | squared/cubed node counting on the composed path | `proof.nodes += 1` deleted | T16 | FAIL |
| M81 | binary left precedence framing | `precedence_ok(op, "left", ...)` deleted | T16 | FAIL |
| M82 | lead word set | `"please"` added to `CALC_LEADS` | T16 | FAIL |
| M83 | frame lead | lead `require` becomes `require(True)` | T16 | FAIL |
| M84 | frame trail | trail `require` becomes `require(True)` | T16 | FAIL |
| M85 | frame trail set | `"!"` added to allowed trails | T16 | FAIL |
| M86 | frame dot needs lead | condition becomes `True` | T16 | FAIL |
| M87 | frame lopsided flag handed to precedence | set to `True` always | T17 | FAIL |
| M88 | composed path handoff to `coverage_complete` | coverage `require` becomes `require(True)` | T16 | FAIL |
| M89 | T12 dynamic import | plants `__import__("json")` in `check_node` | T12 | FAIL |

Measured in scratch, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 17`: 17/17 OK, exit 0; 16 and 18 exit 1.
- mutants `--expect-mutants 87 --expect-tests 17`: mutants=87 killed=87 survived=0, exit 0; 86, 88 and missing `--expect-mutants` exit 1; `--expect-tests 16` exits 1.
- `--self-test --expect-tests 17`: self-test PASS, exit 0.
- Per-mutant classification: 34/34 new mutants exit 1, have a `FAIL:` header for their expected test, and have no `ERROR:` anywhere in stdout or stderr, in all four modes.
- Each new `old_exact` occurs exactly once in `align.py`.
- Package physical lines: 13 + 132 + 133 + 100 + 112 = 490 <= 1,600. 0 semicolon tokens in all seven Python files. Six unchanged files byte-identical to PR-1c-1 v2.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 17` in both SymPy modes; exit 0 only on exactly 17.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 87 --expect-tests 17` in both SymPy modes; exit 0 only on 87 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 (forecast <= 285 including the `scripts/test_all.py` update).
- A separate per-mutant run recording stderr headers, to confirm each of M56 to M89 dies by `FAIL:` with no `ERROR:`.

Disclosure (Q3 condition 2): PR-1c-2 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The runner counts ERROR kills (caveat 1), so the FAIL-only claim rests on the separate scratch check.
- Guards whose weakening is caught only by `coverage_complete` on the composed path cannot be killed by these tests (caveat 3); a later test slice would be needed to pin them directly.
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites d19fd341, 14eb58f5, 03953835, 0f210f80 and 24807f54, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1c-1 v2, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps the 53 existing mutants unchanged, keeps every new alignment mutant killed by `FAIL:` with no `ERROR:` in SymPy on, off and blocked with 0 survivors, pins the composed `frame` then `check_node` then `coverage_complete` path, changes no checker or test file, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
