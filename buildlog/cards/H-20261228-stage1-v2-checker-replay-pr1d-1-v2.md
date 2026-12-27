# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR PRE-CODE REVIEW (Skeptic, Red-team, Overseer).** Brain Inference Specialist (card author only), 28 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Supersedes:** PR-1d-1 v1 card 44c86f26, which is left unchanged. v1 received Skeptic pre-code GO 110d1f14 and Red-team NO-GO f8fd1899 (0 HIGH, 1 MEDIUM, 3 LOW).
> **Scope naming:** Overseer ruling 65be0d8d confirms PR-1d = section E (`replay.py`, canonical post-order replay plus the `power` helper) and approves the serial sub-split PR-1d-1 (replay.py plus T18, T19 and T12) then mandatory PR-1d-2 (replay killer mutants), stacked behind PR-1c-2.
> **Serial dependency:** PR-1d-1 code may start only after PR-1c-2 (card 08335751) has landed through the Builder. This card is stacked on the PR-1c-2 v1 prototype.
> **Failures, caveats and limits first:**
> 1. Counted diff is 278: replay.py 93 added, tests 183 added and 2 removed. With the 4-line scripts/test_all.py update (--expect-tests 17 to 19 on two lines, +2/-2) the total is 282, under the 285 forecast and the 300 hard cap. Only 3 counted lines of margin remain under the 285 forecast. The test_all.py update is not in this prototype; its 4 lines are counted by arithmetic.
> 2. Red-team f8fd1899 MEDIUM: four non-equivalent guard removals survived the v1 tests. v2 adds the missing cases: a literal step labelled `add` or `unary_pos` (v1 L39, now L38), a binary step whose op differs from the node op with a matching out (`add`/`mul`, `sub`/`mod`, `mul`/`add`; v1 L45, now L44), `sqrt(9/8)` with out 3/2, `sqrt(9/2)` with out 3 and `sqrt(8/9)` with out 2/3 (v1 L67, now L66), and an accepted `5 * 0` (v1 L50, now L49). Each of the four removals is now killed by a `FAIL:` header with no `ERROR:` in all four SymPy modes. The accepted `5 * 0` check catches `Reject` and calls `self.fail`, so a rejection is a FAIL, not an ERROR.
> 3. Red-team LOW #2: the L13 `power` size pre-check is now pinned by a timing test. A child process calls `power(2, 100000000)` and must print REJECTED within 3 s; a timeout is turned into `self.fail`. Removing the pre-check or replacing it with `require(True)` is killed by FAIL in all four modes on the final files. One earlier run of the removal, before the `5 * 0` fix, passed in blocked-off, so this pin depends on timing and machine load. It is a timing pin, not a deterministic one.
> 4. Red-team LOW #3 and Skeptic note 1: `postorder` no longer has default arguments. It is now `postorder(node, path, out)`, as in reference a04c907f, and the `out is None` line is gone. Direct `postorder(ir)` and `postorder(ir, "$", None)` now raise TypeError and AttributeError as in the reference (196 of 196 corpus calls each, 0 mismatches). This also removes the L20 `out is None` survivor, which Red-team LOW #4 showed was equivalent only for ordinary values.
> 5. Guard sweep of replay.py on the final files (Red-team mutsweep.py method, SymPy on and off): 215 mutants, 130 killed by ERROR, 74 killed by FAIL, 11 survived, identical in both modes. Survivors: L13 boundary changes (ids 5, 6, 9, 13, 14: `part >= 1`, estimate `>= 1024`, `part > 0`, `> 1023`, `> 1025`), L82 `type(steps) is list` to `==` and `1 <= len(steps)` to `0 <=`, L86 `type(step) is dict` to `==`, L88 `is` to `==` on inputs and out, and L88 `isinstance` on out. These are the survivors v1 argued equivalent, minus L20 and minus the L13 removal and loosening changes that the timing pin now kills. Equivalence is argued, not proved.
> 6. Skeptic note 4: the mutants runner is 287 physical lines. If the Overseer rules that the 300-line module cap binds the runner, PR-1d-2 needs a split or a written exception. Not decided here.
> 7. Skeptic note 2: `--expect-tests` in the mutants runner still defaults to 13, so a bare run fails closed. Unchanged.
> 8. Most guard kills are still ERROR (130 of 204). PR-1d-2 must plan FAIL-only killer mutants (Skeptic note 3).
> 9. Malformed direct calls can raise exceptions other than Reject, as in the reference: a node without a "node" key raises KeyError. Direct calls bypass the envelope, so this is disclosed, not fixed.
> 10. replay.py is not imported by `__init__.py`. Public `verify_certificate(...)` still returns False for every input (50c531ed Q3). This slice accepts nothing and claims no Step 5 gate pass.
> 11. T12 planting skipped the 5 `elif` lines (L23, L26, L29, L48, L51) because an import placed before `elif` is a syntax error. 78 plants (including module end) were run.
> 12. All numbers are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2. Windows and laptop behaviour NOT MEASURED.

- Card id: H-20261228-stage1-v2-checker-replay-pr1d-1-v2
- Supersedes: PR-1d-1 v1 card 44c86f26 (unchanged)
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `107 entries, 0 problems`. PR-1d-1 v1 is the prior attempt; its Red-team NO-GO f8fd1899 is addressed above. Dead ends read; relevant: DE-06, DE-11, DE-12, DE-14, DE-23. Patterns PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read: Red-team review f8fd1899; Skeptic review 110d1f14; PR-1d split ruling 65be0d8d; PR-1d-1 v1 card 44c86f26; Option A ruling bddac73d; Q1-Q2 ruling fe87c71e; Q1-Q3 ruling 50c531ed; PR-1c-2 card 08335751; reference prototype a04c907f; base prototype PR-1c-2 v1.

## 1. Hypothesis (one sentence)
If PR-1d-1 v2 keeps `scripts/stage1_v2_checker/replay.py` as a port of reference section E with `postorder(node, path, out)` exactly as in the reference, and adds to T18 and T19 the four cases from Red-team MEDIUM plus a timing pin for the L13 pre-check, on top of PR-1c-2, then replay.py matches reference section E including direct postorder calls, 19 tests pass, the 87 existing mutants stay killed, the four Red-team gaps and the L13 removal are killed by FAIL, and the counted diff is <= 285 including the test_all.py update, while the slice accepts nothing and claims no Step 5 gate pass.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
PLAN.md line 60, verbatim: "- Do: lexer, closed grammar, typed IR, exact rational evaluator, certificates, and an **independent pure-stdlib checker of ≤ 400 lines** behind `exact_router="shadow"`. The old engine still answers."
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
- 65be0d8d: PR-1d-1 ships replay.py plus T18, T19 and T12 tests, each PR <= 300 counted lines, package <= 1,600 lines; PR-1d-2 killer mutants mandatory immediately behind it.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
New file `scripts/stage1_v2_checker/replay.py` (93 physical lines): v1 replay.py with the `postorder` defaults and the `out is None` line removed. Changed file `scripts/stage1_v2_checker_tests.py` (576 to 757 lines): the v1 replay tests with every one-argument `postorder` call changed to pass `"$"` and `[]`, plus the new cases in caveat 2 and the timing pin in caveat 3. The other six files, including `__init__.py` and the mutants file (5792c2ff, 87 mutants), are byte-identical to PR-1c-2 v1.

Counted diff, three-dot `git diff --numstat` against the PR-1c-2 v1 base: `93  0  replay.py` and `183  2  stage1_v2_checker_tests.py`, total 278 <= 281 target. With the 4-line `scripts/test_all.py` update the total is 282 <= 285 forecast and <= 300 hard cap.

Differential check against reference a04c907f: replay on 196 corpus certificates and 1,176 step mutations, postorder with a list, with None and with no extra arguments (196 each), and power on 1,168 cases: 0 mismatches.

Targeted mutation check, all four SymPy modes, final files:
- L38 drop `op == "lit_rat"`: FAIL test_18, no ERROR.
- L44 drop `op == node["op"]`: FAIL test_18, no ERROR.
- L66 drop `bottom * bottom == args[0].denominator`: FAIL test_19, no ERROR.
- L49 drop `op == "mul"`: FAIL test_18, no ERROR.
- L13 pre-check to `pass` and to `require(True)`: FAIL test_18, no ERROR.

T12 dynamic-import sweep on replay.py: 78 plants, 78 killed with a test_12_subprocess_meta_path_isolation header in SymPy on and off.

Measured in scratch on the final files, modes SB_SYMPY_MODE on, off, blocked-on and blocked-off, identical:
- tests `--expect-tests 19`: 19/19 OK, exit 0; 18 and 20 exit 1.
- mutants `--expect-mutants 87 --expect-tests 19`: mutants=87 killed=87 survived=0, exit 0; 86, 88 and missing `--expect-mutants` exit 1; `--expect-tests 18` exits 1.
- `--self-test --expect-tests 19`: self-test PASS, exit 0.
- Longest line across all eight files 247 characters (tests file); longest replay.py line 125. 0 semicolon tokens in all eight Python files. Package physical lines 13 + 132 + 133 + 100 + 112 + 93 = 583 <= 1,600; every module <= 300.

## 4. Tests, mutants, measurement
Measure commands (repo root, planned, NOT RUN on repo code), with `BRAIN_VAULT_DIR` pointed at a nonexistent path:
- `uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 19` in both SymPy modes; exit 0 only on exactly 19.
- `uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 87 --expect-tests 19` in both SymPy modes; exit 0 only on 87 killed and 0 survivors.
- `git diff --numstat <base>...HEAD` recorded; must be <= 300 including the scripts/test_all.py update.
- A guard sweep of replay.py and a T12 plant sweep of replay.py, both in SymPy on and off, plus the four Red-team gap removals and the L13 removal checked for FAIL-only kills.

Planned PR-1d-2 (mandatory immediately behind PR-1d-1): replay killer mutants only, changing only the mutants file. Every new mutant must die by a `FAIL:` header with no `ERROR:`. Include the four Red-team gap removals (L38, L44, L66, L49) as FAIL-only mutants.

Disclosure (Q3 condition 2): PR-1d-1 accepts nothing and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- The L13 pin is a timing test (caveat 3); a very fast machine could compute `2 ** 100000000` within 3 s and let the removal survive, and a very slow machine could make the unmutated test time out.
- Equivalence of the 11 survivors is argued, not proved (caveat 5).
- Only 3 counted lines of margin remain under the 285 forecast (caveat 1).
- Replay killer mutants are not in this slice; they belong to PR-1d-2.
- Tests passing is not verification (DE-06).

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites f8fd1899, 110d1f14, 65be0d8d and 08335751, cites the landed PLAN.md line 60 Option A amendment and the landed PR-1c slices, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False, keeps replay.py semantically equal to reference section E including direct postorder calls, keeps the four Red-team gap removals and the L13 removal killed by FAIL, keeps every other non-equivalent guard survivor closed, keeps T12 plants killed by T12, keeps the 87 existing mutants unchanged and killed, and shows a measured counted diff <= 285 including the `scripts/test_all.py` update, with no semicolon packing.
