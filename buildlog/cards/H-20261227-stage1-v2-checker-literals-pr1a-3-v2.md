# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR SKEPTIC + RED-TEAM + OVERSEER PRE-CODE REVIEW.** Brain Inference Specialist (card author only), 27 Dec 2026 NZDT, for ask-hqxlna. Revision v2 of PR-1a-3 card 691d5484. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Hard prerequisite gates:** (a) the cleared `buildlog/PLAN.md` **line 60** Option A amendment PR (#212) MUST land on `master` BEFORE any `PR-1a-*` code commit (fe87c71e ruling 1). At local clone 9805bd84, line 60 still reads "an **independent pure-stdlib checker of ≤ 400 lines**", so the amendment is NOT shown landed. (b) `PR-1a-1` (card v4 b35e611a, triple pre-code GO 902de954) MUST land first. (c) `PR-1a-2` (card v2 e262a0ae, Overseer written GO 74f468cb) MUST land immediately behind `PR-1a-1` in the same serial run (902de954 ruling 3). `PR-1a-3` lands after `PR-1a-2`. Review may proceed; code may not.
> **Caveats for reviewers (read first, failures and limits before results):**
> 1. T12 sees only code that runs. v2 makes the T12 child call every `literal_value` format branch (int, comma int, dec, sci with negative and positive exponent, pct, frac, frac with denominator "0", signed-zero frac, unknown format "hex"), `literal_matches` with `out=None` and with an over-1024-bit value, and `parse_rational` with denominator "0" and an unreduced value. The v1 branch survivors H79 to H82, H84 and H85 are now KILLED by T12 (see table). Still NOT killed: a dynamic `__import__("json")` in a function nothing calls (H76) and one on a branch no input reaches (H83, `elif False`). These stay disclosed PP-14 limits.
> 2. `__init__.py` is NOT changed and does not import `literals`. `literals.py` is loaded by the tests and by the T12 child. A later slice that wires literals into the public entry must add that import itself.
> 3. Behaviour changes in `literals.py`: v1 made a zero numerator accepted only as exactly "0". v2 adds one more: a frac slice that starts with "-" and has value zero (for example "-0/1", "-0/5") now returns `None`. Before v2 it returned `Fraction(0, 1)` (Skeptic non-blocking 3). Unsigned "0/1" is still accepted and T08 asserts it.
> 4. Corrected claim. v1 caveat 4 said the 320-character cap, the 32-digit decimal cap and the ASCII-only digit rule "are tested by T08 and T09". That was FALSE: Skeptic 5d9c5fc1 and Red-team 34342747 deleted or weakened those guards and all 13 tests still passed. v2 adds test cases only (plus the signed-zero rule in caveat 3) and re-planted every behaviour-changing survivor both reviews list. Result: each one is now KILLED in SymPy modes on and off (table below). This is still a finite list of planted mutants, not proof that every possible guard is pinned. Mutants that both reviews or this check found equivalent or unreachable stay alive and are listed: H10 (gcd without abs, Python gcd is non-negative), H26 (dict subclass `out`, stopped later by `same`), H28 and S23 (`except Reject`, no non-Reject exception is reached through `literal_matches` on the inputs tried), H31 (underscore replace, stopped earlier by `_digits`), H38 (extra `frac == ""` check, empty frac already fails `_digits`), S15 (pct `endswith` to `in`, no behaviour change found), S22 (`isinstance` for dict in `same`, differs only for dict subclasses), H57 (double minus, stopped by the digit scan), H49 (`__init__.py` imports literals, not hostile), H86 (`datetime` is an allowed import), and no-op probes H36, H37, H39, H51, H54, H87.
> 5. Kill mechanism: M18 to M24 and M27 now all die by a unittest `FAIL:` header (assertion) in their expected test, in modes on and off. M24 previously died by `ERROR:` with `ZeroDivisionError`; T08 now catches any exception from `literal_value` and turns it into an assertion failure. Planted probe H01 (drop the 320-character cap in `canonical_int`) is killed by an `ERROR:` header in T09, because `parse_rational("9" * 4301, "1")` then raises `ValueError`. H62 (MAX_TEXT raised to 10 ** 6) also shows an `ERROR:` header in T09 next to a `FAIL:` in T08. These are planted probes, not counted mutants.
> 6. Red-team LOW 5 is NOT fixed: `same({1: "a"}, {True: "a"})` returns True because dict key lookup uses `==` and `hash`. It is not reachable through `literal_matches`, whose keys are the strings type, num and den. Direct `same()` on deep or cyclic lists can raise `RecursionError`; `literal_matches` returns False for a deep or cyclic list inside `out` (T09 asserts both).
> 7. Inherited limits stay open and are not closed here: PR-1a-2 v2 caveats 1, 3 and 5 (crash inside the expected test, forged `FAIL:` header written to stderr, `--self-test` scope) and PR-1a-1 v4 caveat 8 T12 limits (V26, X9, X10, X10b, X16).
> 8. All numbers below are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2 evidence and not a gate result. Windows and laptop behaviour NOT MEASURED. Scratch runs used a scratch temporary folder because the system temp folder had almost no free inodes.

- Card id: H-20261227-stage1-v2-checker-literals-pr1a-3-v2 (new file; card 691d5484 and all prior cards unchanged)
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `67 entries, 0 problems` at second-brain head 2c53cc38. Searches: `literal` L-0005 (not this card); `rational` no entry; `checker` L-0014 FAILED (lexical checks are never verification). Dead ends read; relevant: DE-06, DE-07, DE-11, DE-14, DE-21, DE-22, DE-23, DE-24. Patterns PP-06, PP-09, PP-10, PP-14.
- Inputs read: v1 card 691d5484; Skeptic review 5d9c5fc1; Red-team review 34342747 and its planted-mutant list; Option A ruling bddac73d; Q1-Q2 split ruling fe87c71e; Q3 fail-closed ruling 50c531ed; PR-1a-1 v4 GO ruling 902de954; PR-1a-2 v2 GO ruling 74f468cb; modular card e8f6ab19; prototypes PR-1a-1 v4 (`__init__.py` 2fcf63a4, `envelope.py` 23adddfa, tests 7db4a8ba), PR-1a-2 v2 runner 8ef6d99e, PR-1a-3 v1 (`literals.py` aa5b2759, tests 82ad77ad, runner 9bd66ff2).

## 1. Hypothesis (one sentence)
If `PR-1a-3` adds `scripts/stage1_v2_checker/literals.py` (exact canonical rationals and literal slices, pure stdlib, no float) plus T08 and T09 and mutants M18 to M24 on top of `PR-1a-1` + `PR-1a-2`, and T08, T09 and the T12 child pin every guard that survived v1 review, then every listed hostile literal or rational is rejected, all 25 mutants are killed by their own expected test with 0 survivors in both SymPy modes and with SymPy blocked, every behaviour-changing survivor from Skeptic 5d9c5fc1 and Red-team 34342747 is killed, the public `verify_certificate` still returns False for every input, and the counted diff is <= 285, while the slice accepts nothing and claims no Step 5 gate pass.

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
- bddac73d Option A (once the line 60 amendment lands): independent pure-stdlib checker package, allowed stdlib imports only `fractions`, `hashlib`, `math`, `types`, `datetime`; zero imports from parser, `scripts/*`, `sympy`, `re`, `json`, `os` or `sys`; modules `<= 300` physical lines each and `<= 1,600` total; no code-golfing or semicolon packing; `<= 300` counted lines per PR.
- fe87c71e ruling 2: `PR-1a-3` = `literals.py` + literal/rational tests (T08, T09) and killer mutants (M18 to M24, 0 survivors; `<= 285` forecast, `<= 300` hard cap). Tests stay inside the counted diff.
- 50c531ed Q3 conditions, all three: (1) direct unit tests and killer mutants with 0 survivors on internal checks, plus an explicit test that public `verify_certificate(...)` returns False; (2) disclosure that the slice accepts nothing and claims no Step 5 gate pass; (3) serial merge, with the accepting slice landing before any parser PR (PR-2).
- PLAN.md lines 25, 26, 28, 30: measure first; one hypothesis per PR; max 2 fix rounds; forecasts are never gates.

Separation: this slice accepts nothing, so it cannot contribute an acceptance result to any gate.

## 3. Smallest change that tests it
Files: new `scripts/stage1_v2_checker/literals.py`; edits to `scripts/stage1_v2_checker_tests.py` and `scripts/stage1_v2_checker_mutants.py`. No change to `__init__.py` (2fcf63a4) or `envelope.py` (23adddfa). The mutant runner is byte-identical to PR-1a-3 v1 (9bd66ff2).

Contract for `literals.py`: items 1 to 3 and 5 to 6 are as in v1 card 691d5484 (imports `fractions.Fraction`, `math.gcd`, relative `envelope`; canonical integers; `parse_rational` reduced and <= 1024 bits; `rat_out`, `bits_ok`, strict `same`, `literal_matches` False on any exception; public `verify_certificate` stays `return False` until PR-1e). Item 4, `literal_value`, keeps the v1 rules and adds: a frac slice with a leading "-" whose value is zero returns `None` (caveat 3).

v1 to v2 closure table (scratch probes, SymPy on and off, identical results):

| finding | v1 result | v2 change | v2 result |
|---|---|---|---|
| Skeptic B1, Red-team H02: drop 320-char cap in `literal_value` | SURVIVED | T08 rejects 321-char frac slices "1/" + "1" * 319 and "9" * 160 + "/" + "9" * 160; accepts the 320-char slice | KILLED (T08) |
| Skeptic B2, Red-team H01: drop 320-char cap in `canonical_int` | SURVIVED | T09 calls `canonical_int` directly on 320 and 321 chars, and requires `Reject` (not `ValueError`) for "9" * 4301 and "9" * 10000 | KILLED (T09, ERROR header, caveat 5) |
| Red-team H61, H62: MAX_TEXT 321 or 10 ** 6 | SURVIVED | same boundary cases | KILLED (T08 and T09) |
| Skeptic B3, Red-team H16, H17: dec 32-digit cap loosened or dropped | SURVIVED | T08 rejects "1." + "0" * 32 and "0." + "1" * 32; accepts "1." + "0" * 31 | KILLED (T08) |
| Red-team H03, H55: `canonical_int` accepts non-ASCII digits after an ASCII digit | SURVIVED | T09 requires `Reject` for "1" + U+0661 and denominator "1" + U+FF11 | KILLED (T09) |
| Skeptic B4, Red-team H19: sci exponent leading zero | SURVIVED | T08 rejects "1e01", "1e00", "1e+01", "1e-01" | KILLED (T08) |
| Skeptic B5, Red-team H21: comma first group leading zero | SURVIVED | T08 rejects "01,000", "0,000", "0,001" | KILLED (T08) |
| Skeptic B6, Red-team H41: comma allowed in sci | SURVIVED | T08 rejects "1,000e2", "1,000e3" | KILLED (T08) |
| Skeptic B7, Red-team H27: `literal_matches` drops `bits_ok` | SURVIVED | T09 checks "9" * 318 + "/1" (1057 bits) against its own `rat_out` is False | KILLED (T09) |
| Red-team H12: `bits_ok` off-by-one | SURVIVED | T09 checks 1024 bits True (2 ** 1024 - 1 and its reciprocal) and 1025 bits False (2 ** 1024, negative, reciprocal) | KILLED (T09) |
| Skeptic B8, Red-team H30: frac accepts leading "+" | SURVIVED | T08 rejects "+3/4", "+1/2" | KILLED (T08) |
| Skeptic B9, Red-team H24: `same` ignores list length | SURVIVED | T09 checks `same([1, 2], [1])`, `same([1], [1, 2])`, nested list | KILLED (T09) |
| Red-team H23, H25: `same` dict subclass, extra keys on right | SURVIVED | T09 direct `same` calls with dict subclass on each side and extra key on right | KILLED (T09) |
| Red-team H58: sci negative exponent ignored | SURVIVED | T08 checks "1e-2" = 1/100 and "2.5e-1" = 1/4 | KILLED (T08) |
| Red-team H50: pct returns float | SURVIVED | T08 checks result type is exactly `Fraction` | KILLED (T08) |
| Red-team H40: pct accepts sci inner | SURVIVED | T08 rejects "1e2%", "1E2%" | KILLED (T08) |
| Red-team H59: int format accepts "3/4" | SURVIVED | T08 cross-format cases ("3/4" as int and dec, "2.5" and "1e3" as int, "12" and "50%" swapped) | KILLED (T08) |
| Red-team H60: `literal_matches` uses `==` not `same` | SURVIVED | T09 uses str subclass in num, den and type | KILLED (T09) |
| Skeptic non-blocking 3: "-0/1" frac accepted | accepted | `literals.py` rejects negative-sign zero frac; T08 and T09 assert | KILLED when the rule is removed |
| Red-team MEDIUM 2, Skeptic T12 gap: H79 sci, H80 pct, H81 dec, H82 comma int, H84 `out is None`, H85 denominator "0" | SURVIVED | T12 child calls those paths | KILLED (T12) |
| Red-team LOW 4, Skeptic non-blocking 1: M24 killed by ERROR | ERROR | T08 catches exceptions from `literal_value` | M24 FAIL header |
| Skeptic blocking 2, Red-team MEDIUM 1: v1 caveat 4 false | false claim | caveat 4 rewritten | corrected |

Tests: still 13. Mutants: still 25 (M01 to M07, M09, M11 to M27).

**Line budget (MEASURED on the scratch prototype, three-dot `git diff --numstat` in a scratch git repo, base = PR-1a-1 v4 + PR-1a-2 v2):**

| file | added | deleted | physical lines |
|---|---:|---:|---:|
| `scripts/stage1_v2_checker/literals.py` (new) | 112 | 0 | 112 |
| `scripts/stage1_v2_checker_tests.py` | 116 | 3 | 285 |
| `scripts/stage1_v2_checker_mutants.py` | 14 | 4 | 174 |
| total counted | 242 | 7 | 249 <= 285 forecast, <= 300 hard |

Package: `__init__.py` 13 + `envelope.py` 100 + `literals.py` 112 = 225 physical lines <= 1,600. If PR #198 has merged and registration adds about 6 lines, the counted diff is about 255 (FORECAST).

## 4. Tests, mutants, measurement
Development checks, not gates. OBSERVED, single box runs, prototype outside the repo, UNVERIFIED:
- Tests, `SB_SYMPY_MODE=on` and `off`, plain and with SymPy blocked by a `sys.meta_path` finder: `--expect-tests 13` exit 0, `tests 13`, 13/13 OK; `--expect-tests 12` and `14` exit 1.
- Mutants, same four mode combinations: `--expect-mutants 25 --expect-tests 13` exit 0, `mutants=25 killed=25 survived=0`; M18 to M21 killed by T09, M22 to M24 by T08, M27 by T12.
- `--expect-mutants 24`, `26`, and missing: exit 1. `--self-test`: `self-test PASS`, exit 0, all four combinations.
- M24 stderr header: `FAIL: test_08_literal_values`, assertion `'raised ZeroDivisionError' != None`, modes on and off.
- `tokenize`: 0 semicolon tokens in all 5 files. `envelope.py` 23adddfa and `__init__.py` 2fcf63a4 byte-identical to PR-1a-1 v4.
- Planted probes: the Red-team planted list H01 to H87 re-run on v2 in modes on and off. Every behaviour-changing survivor named in either review is KILLED (table above). Remaining survivors are the equivalent, unreachable, allowed or no-op probes listed in caveat 4, plus H76 and H83 (caveat 1).

Measure commands (repo root, pinned env, planned, NOT RUN on repo code, DE-23):
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 SB_SYMPY_MODE=on uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 13`, exit 0 and `tests 13`; repeat with `SB_SYMPY_MODE=off`.
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 SB_SYMPY_MODE=on uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 25 --expect-tests 13`, exit 0 and `mutants=25 killed=25 survived=0`; repeat with `SB_SYMPY_MODE=off`.
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 uv run --frozen python scripts/stage1_v2_checker_mutants.py --self-test`, exit 0 and `self-test PASS`.
- `wc -l scripts/stage1_v2_checker/*.py scripts/stage1_v2_checker_tests.py scripts/stage1_v2_checker_mutants.py` and `git diff --numstat <base>...HEAD` recorded; counted diff <= 285 forecast, <= 300 hard.
- `BRAIN_VAULT_DIR=/nonexistent-vault uv run --frozen python -m unittest scripts.reason_engine_tests -q` in both SymPy modes, 0 HARD, frozen 132 unchanged.

Test wiring (4abfd058 ruling 3): if this lands before PR #198 (A1a-2a) merges, run standalone and label it standalone under DE-23/L-0080 in the PR text; once PR #198 merges, register in `scripts/test_all.py` and add to `expected_suites` in `scripts/system_safety_tests.py`.

Disclosure (Q3 condition 2): PR-1a-1 + PR-1a-2 + PR-1a-3 accepts nothing yet and claims ZERO Step 5 gate pass.

## 5. How it could fool us, LIMITS
- A slice that returns False for everything passes every rejection test; only the accepting slice plus golden acceptance shows correct certificates are accepted.
- Tests, literals and mutants written by the same author share blind spots; the planted list came from the reviewers, but a new reviewer may find other unpinned guards.
- T12 cannot see imports in code that never runs (caveat 1).
- Tests passing is not verification (DE-06). The prototype is a design model outside the repo, single run, UNVERIFIED. Windows and laptop behaviour NOT MEASURED. Gates 2, 6, 7 NOT MEASURED.

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites a written Overseer ruling, cites the landed PLAN.md line 60 Option A amendment, cites the landed PR-1a-1 and PR-1a-2, keeps all three 50c531ed Q3 conditions, keeps `verify_certificate` always False on this partial slice, keeps exact `type()` checks with no float, keeps M18 to M24 killed by T08 or T09 and 0 survivors across all 25 mutants in both SymPy modes by a command that asserts its counts, keeps the PR-1a-2 v2 kill rule, keeps every behaviour-changing survivor named by Skeptic 5d9c5fc1 and Red-team 34342747 killed, and shows a measured counted diff <= 300 (forecast <= 285) with every module <= 300 and no semicolon packing.
