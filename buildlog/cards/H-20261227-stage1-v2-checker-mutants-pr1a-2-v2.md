# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO. STATUS: DRAFT FOR SKEPTIC + RED-TEAM + OVERSEER PRE-CODE REVIEW.** Brain Inference Specialist (card author only), 27 Dec 2026 NZDT. Read-only work: no repo edit, commit, push, network git command, live vault access or official measurement.
> **Hard prerequisite gates:** (a) the cleared `buildlog/PLAN.md` **line 60** Option A amendment PR (#212) MUST land on `master` BEFORE any `PR-1a-*` code commit (fe87c71e ruling 1). At local clone 9805bd84, line 60 still reads "an **independent pure-stdlib checker of ≤ 400 lines**", so the amendment is NOT shown landed. (b) `PR-1a-1` (card v4 b35e611a, triple pre-code GO 54f2ca5d, 023819da, 902de954) MUST land first. `PR-1a-2` then lands immediately behind it in the same serial run (902de954 ruling 3). Review may proceed; code may not.
> **v2 delta (read first):** v2 answers Skeptic GO 6fd80ed6 and Red-team review 55887984 on v1 card 5688cd0f (prototype 3b388461, 158 lines). v1 card and v1 prototype are unchanged. Findings and how v2 handles each:
> - Red-team MEDIUM 1 (stdout injection defeats the expected-test rule): CLOSED in v2. `judge()` no longer searches combined stdout and stderr for the expected name. It reads `proc.stderr.splitlines()` only and requires a line starting with `FAIL: <expected> (` or `ERROR: <expected> (`. Probes P1, P2 and P3 below are now NOT KILLED BY EXPECTED TEST, exit 1, in both SymPy modes.
> - Red-team LOW 2 (coverage gaps outside the 18, hidden dynamic imports on well-formed-certificate paths): NOT closed. Still the open question in caveat 1; the list stays at exactly 18 (fe87c71e ruling 2, Skeptic 6fd80ed6 recommends exactly 18).
> - Red-team LOW 3 and Skeptic LOW 2 (a crash inside the expected test counts as a kill): NOT closed, still disclosed in caveat 3. An `ERROR:` header for the expected test still counts, because a crash in that test is still that test noticing.
> - Red-team LOW 4 and Skeptic LOW 3 (`--self-test` does not protect the kill rule and ignores `--expect-mutants`): NOT closed, still disclosed in caveat 5. The gate command is the normal run, which enforces the count.
> - Red-team LOW 5 (mutant target path not confined to the temp copy): CLOSED in v2. Before any read or write, a filename that is absolute, is not a plain name, or whose resolved target is not inside the resolved temp package directory is refused as INVALID, exit 1. Probes P4 and P5 below.
> - Skeptic LOW 1 (runtime `TabError` counted as a kill): CLOSED in v2. `TabError` joins `SyntaxError` and `IndentationError` in the output check. Probe P6 below.
> - Skeptic LOW 4 (Windows locale decoding NOT MEASURED): partly addressed. Child runs get `PYTHONIOENCODING=utf-8`, and the runner decodes child output as UTF-8. Windows itself is still NOT MEASURED.
> - Skeptic INFO 5 (M26 also fails T12): no change needed; M26's expected T11 does fail.
> **Caveats for reviewers (read first):**
> 1. Scope is exactly the 18 mutants named in fe87c71e ruling 2: M01 to M07, M09, M11 to M17, M25 to M27. The v4 card (b35e611a, section 4) also says PR-1a-2 "should also include" extra scratch probes (hygiene, depth, span-order, hidden-import, relative-level and nested-file mutants, N1 to N7, V1 to V8). "Should" is not a ruling, and adding them would break `--expect-mutants 18`. They are NOT in this runner. Whether the Overseer wants them added (with a new expected count) is an open question for review.
> 2. Kill rule: a mutant is KILLED only if all of these hold: `old_exact` occurs exactly once in the target file; `new_exact != old_exact`; `ast.parse` of the mutated file succeeds; the test run exits non-zero; none of `SyntaxError`, `IndentationError` or `TabError` appears in its stdout or stderr; the mutant filename is a plain name inside the temp package copy; and the child's stderr has a unittest header line starting with `FAIL: <expected test> (` or `ERROR: <expected test> (`. Anything else counts as not killed (printed INVALID, SURVIVED or NOT KILLED BY EXPECTED TEST) and the run exits 1. The earlier modular prototype runner (outside the repo) counted any non-zero exit as killed; this runner does not.
> 3. Known limits of the name check: only stderr is parsed, and only unittest's own `FAIL:` or `ERROR:` header lines count, so text a mutant prints to stdout (a test name or a forged header) cannot earn a kill. A mutant that writes a forged `FAIL: <expected> (` or `ERROR: <expected> (` line directly to stderr remains out of scope and could still earn a kill. A mutant that makes its expected test fail AND makes another test raise a SyntaxError at run time is rejected (safe direction). A mutant that crashes the expected test for a reason unrelated to the guard it removes would still be counted as killed by that test. The 18 mutants below were each checked by reading the failing test name in the output.
> 4. Summary wording: `survived` = mutants minus killed, so INVALID and wrong-test outcomes are included in `survived`. The per-mutant line names the real reason.
> 5. `--self-test` checks two things: a no-op mutant (`new_exact == old_exact`) is refused before any test runs, and an equivalent rewrite (`require(depth <= 40)` to `require(depth < 41)`) runs, passes, and is reported SURVIVED. Both must be not killed for exit 0. `--self-test` does not check `--expect-mutants`.
> 6. Inherited T12 limits from PR-1a-1 v4 caveat 8 still apply and are not closed here: V26 (`__name__ = 'importlib'` rewrite), X9, X10, X10b and X16 survive on the v4 suite. M27 proves T12 catches a plain dynamic `__import__("json")` inside `envelope_ok`; it does not prove T12 catches every hiding trick.
> 7. Budget: the prototype runner is 164 physical lines. If PR #198 has merged and registration adds about 6 lines (prior pattern: 5 in `test_all.py` + 1 in `system_safety_tests.py`), the counted diff is about 170 (FORECAST). Both are within the 285 forecast and the 300 hard cap.
> 8. All numbers below are single box runs by the card author on a prototype outside the repo, UNVERIFIED, not H2 evidence and not a gate result.

- Card id: H-20261227-stage1-v2-checker-mutants-pr1a-2-v2 (new file; v1 card 5688cd0f and all prior cards unchanged)
- Author bot: Brain Inference Specialist
- Area: reasoning
- Prior attempts checked: `buildlog.py check` = `107 entries, 0 problems` at 9805bd84. Searches: `stage1 v2 checker mutant` no entry; `stage1` L-0014 FAILED (lexical checks are never verification); `mutant` L-0070, L-0072, L-0073, L-0079, L-0106, L-0107 (lesson: every guard mutation-tested, 0 surviving mutants by a command the Overseer can re-run, and a cancelled or empty run is never a pass). Dead ends DE-01 to DE-24 read; relevant: DE-06, DE-11, DE-14, DE-21, DE-22, DE-23, DE-24. Patterns PP-06, PP-07, PP-09, PP-10, PP-14.
- Inputs read (sha256): card PR-1a-1 v4 b35e611a19950f65e0c814bade5c4061fab10471940d241483758fc40a1964a5; card PR-1a v2 e8f6ab1956ecbd14e6547337ec1738adecdaaadf3274ce5fea1c9e61ab19b7de; rulings bddac73d7f909ceb6059405494dc1184dd5b468793b946e4f6c82b1dd6664a1a, fe87c71e082509352ae7593f8ae346f08cbf39392b6919494ab0ac23a2515ae7, 50c531ed71bbd2b769813bf313e0994d4b8607ff6e2bd0a83d17cd30d8ff6c33, 902de954698e54d6479d2a1a05aaedcb64de80996abcf7844cc47ee3849863fb; v1 card PR-1a-2 5688cd0f26bf5e5a0d059296e1d00ae43f67cae94b7cb9bbc0d3a63aececeb49; v1 prototype 3b388461729432b5770b58fbdfb0c5b4e7c78a9d2ae521ab3cc90acf7004c89e; Skeptic review 6fd80ed6cdcd0a37d75d640475a8ab34bb7bee456552bd427538d5bf7c805e60; Red-team review 55887984d340be1d85c582d7872ad38aaf42fd572f1a79405afb48ecad225555; PR-1a-1 v4 prototype `__init__.py` 2fcf63a482a19d55981790eec2f7b480027c3fcce4e7cf527d83fc936c5a5218 (13 lines), `envelope.py` 23adddfaf5bbdf06637c042d742944a63356077b124fb35e9eadad328f2c4d53 (100 lines), `stage1_v2_checker_tests.py` 7db4a8babd048788f9553ba60b86a39c4fd0168d3fbc1f6a8375bb6a3c615ba3 (172 lines).

## 1. Hypothesis (one sentence)
If PR-1a-2 adds only `scripts/stage1_v2_checker_mutants.py`, a pure-stdlib runner that plants the 18 envelope and isolation mutants M01 to M07, M09, M11 to M17, M25 to M27 one at a time in fresh temporary copies of the PR-1a-1 checker and its 11 tests, then every mutant is killed by its own named test (18 killed, 0 survivors) in both SymPy modes, a wrong mutant count or a no-op mutant makes the run exit non-zero, the counted diff is <= 285 lines, and the checker, its tests and live output are unchanged.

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

Option A wording ratified in bddac73d, verbatim (replaces the line 60 cap sentence once the amendment lands): "an independent pure-stdlib checker package (`scripts/stage1_v2_checker/`, allowed stdlib imports only: `fractions`, `hashlib`, `math`, `types`, `datetime`; zero imports from parser, `scripts/*`, `sympy`, `re`, `json`, `os`, or `sys`), split into single-responsibility modules of `<= 300` physical lines each and `<= 1,600` total physical lines across all 7 families (no code-golfing or semicolon packing)."

bddac73d hard invariants, verbatim:
- "Per-module cap: every `.py` file under `scripts/stage1_v2_checker/` `<= 300` physical lines (`wc -l`), zero semicolon-packed statements."
- "Package total cap: sum of physical lines across `scripts/stage1_v2_checker/*.py` `<= 1,600` across all 7 families (arithmetic, unit_convert, percent, let_program, date_diff, date_offset, weekday)."
- "Isolation: AST import scan + fresh subprocess `sys.meta_path` blocker proving zero imports outside `{fractions, hashlib, math, types, datetime}` and internal `scripts.stage1_v2_checker.*`."
- "Schema: `stage1_v2.cert.v1` unchanged (require non-space span start/end)."
- "All Step 5 safety gates (`0` HARD in both SymPy modes, `checker_accepts_tampered == 0` over `>= 200` mutants, `verified_without_certificate == 0`, `verified_with_model_provenance == 0`, `0` hijack fires + `>= 1,000` independent Red-team must-not-fire items, laptop warm parse+check `p95 <= 50 ms`, CI `< 60 s`, `<= 300` counted lines per PR) stay 100% intact."

Also copied, not loosened:
- fe87c71e ruling 2, PR-1a-2: "mutant runner + envelope/isolation killer mutants (`M01`–`M07`, `M09`, `M11`–`M17`, `M25`–`M27`, 0 survivors; mandatory immediately behind `PR-1a-1` in the same serial run; `<= 285` forecast, `<= 300` hard cap)". "Tests stay inside the counted diff (no exclusion from the 300-line PR cap). All `50c531ed` Q3 fail-closed partial-slice rules apply."
- fe87c71e ruling 1: the amendment "edits **line 60** and MUST land on `master` before any `PR-1a-*` code commit".
- 902de954 ruling 2: "`M27` stays in **`PR-1a-2`** and targets a dynamic import (`__import__("json")`) inside `envelope.py` (or `__init__.py`), so `T12` runtime import isolation is mutation-tested immediately in `PR-1a-2` rather than deferred to `PR-1a-3`."
- 902de954 ruling 3: "**`PR-1a-2`** (mutant runner + envelope/isolation killer mutants including `M27`, 0 survivors) MUST land immediately behind `PR-1a-1` in the same serial run."
- 50c531ed Q3, all three required: (1) direct unit tests and killer mutants with 0 survivors on internal checks, plus an explicit test that public `verify_certificate(...)` returns False; (2) disclosure that the slice accepts nothing and claims no Step 5 gate pass; (3) serial merge, with the accepting slice landing with golden acceptance + tamper rejection + 0 surviving mutants before any parser PR (PR-2).
- PLAN.md lines 25, 26, 28: measure first; one hypothesis per PR, aiming under ~300 changed lines; max 2 fix rounds.

Slice gates for this PR (from the copied rulings above): exactly 18 mutants, `killed == 18`, `survived == 0`, exit 0 only then, in `SB_SYMPY_MODE=on` and `off`; `--expect-mutants 17` and `--expect-mutants 19` exit non-zero; counted diff <= 285 forecast, <= 300 hard; zero edits to `scripts/stage1_v2_checker/*` and `scripts/stage1_v2_checker_tests.py`.

Separation: this slice accepts nothing, so it contributes no acceptance result to any gate. Gates 2 to 8 are measured later on the accepting checker and parser slices. The 18 mutants are guard mutants of the checker, not the >= 200 tampered certificates of gate 2. Sample-size note: 0 survivors on 18 mutants says nothing about tamper classes outside these 18.

## 3. Smallest change that tests it
One new file: `scripts/stage1_v2_checker_mutants.py`. No edit to the checker package, the tests, `scripts/reason_engine.py`, live recall, `scripts/test_all.py` or `scripts/system_safety_tests.py` while PR #198 is unmerged.

Contract:
1. `MUTANTS` holds exactly the 18 ids above, in that order, each as (id, file, old_exact, new_exact, expected test method). The runner refuses to start if the ids differ from that list or `--expect-mutants` is missing or differs from 18.
2. The baseline unmutated copy runs first in a fresh `tempfile.TemporaryDirectory()`; if it fails, the runner prints FAIL and exits 1 without planting mutants.
3. Each mutant gets its own fresh temporary copy of `stage1_v2_checker/` (without `__pycache__`) and `stage1_v2_checker_tests.py`. The source tree is never written.
4. Kill rule as in caveat 2. Output: one line per mutant (`M01 KILLED (T04)`), then `mutants=18 killed=18 survived=0`.
5. Options: `--scripts-dir` (default: the runner's own directory), `--expect-mutants N`, `--expect-tests N` (default 11, passed to the test file), `--self-test`.
6. Child runs get `PYTHONDONTWRITEBYTECODE=1`, `BRAIN_VAULT_DIR=/nonexistent-vault` and `PYTHONIOENCODING=utf-8`; `SB_SYMPY_MODE` is passed through unchanged.
7. Pure stdlib, readable PEP 8, zero semicolon tokens.
8. Path confinement: a mutant filename must be a plain name whose resolved target stays inside the resolved temp package directory, else INVALID before any read or write.

Mutant table (old_exact occurs exactly once in the named PR-1a-1 v4 file):

| id | file | change | expected test |
|---|---|---|---|
| M01 | envelope.py | drop `digest == sha256(encoded).hexdigest() and ` | test_04_question_hash_answer_binding |
| M02 | envelope.py | drop ` and certificate["question"] == question` | test_04_question_hash_answer_binding |
| M03 | envelope.py | drop ` and certificate["answer"] == answer` | test_04_question_hash_answer_binding |
| M04 | envelope.py | drop `certificate["schema_version"] == SCHEMA_VERSION and ` | test_03_schema_provenance_flag |
| M05 | envelope.py | drop ` and certificate["provenance"] == PROVENANCE` | test_03_schema_provenance_flag |
| M06 | envelope.py | `verifier_required is True` becomes `bool(certificate["verifier_required"])` | test_03_schema_provenance_flag |
| M07 | envelope.py | `certificate.keys() == CERT_KEYS` becomes `True` | test_02_envelope_types_and_keys |
| M09 | envelope.py | walker `else: raise Reject` becomes `else: pass` (float allowed) | test_05_hostile_containers_and_caps |
| M11 | envelope.py | `require(depth <= 40)` becomes `require(True)` | test_05_hostile_containers_and_caps |
| M12 | envelope.py | `require(nodes <= 4096 and estimate <= 65536)` becomes `require(True)` | test_05_hostile_containers_and_caps |
| M13 | envelope.py | `require(abs(value) <= 10 ** 9)` becomes `require(True)` | test_05_hostile_containers_and_caps |
| M14 | envelope.py | question hygiene `require(...)` becomes `require(True)` | test_06_question_hygiene |
| M15 | envelope.py | span non-space edge `require(...)` becomes `require(True)` | test_07_span_bounds_and_non_space_edges |
| M16 | envelope.py | span `type(start) is int and type(end) is int` becomes `isinstance(start, int) and isinstance(end, int)` | test_07_span_bounds_and_non_space_edges |
| M17 | envelope.py | `0 <= start < end <= len(question)` becomes `0 <= start and end <= len(question)` | test_07_span_bounds_and_non_space_edges |
| M25 | __init__.py | final `    return False` becomes `    return True` | test_10_public_entry_fails_closed |
| M26 | envelope.py | add `import json` after `from hashlib import sha256` | test_11_ast_import_isolation |
| M27 | envelope.py | add `__import__("json")` as the first line of `envelope_ok` | test_12_subprocess_meta_path_isolation |

M01 to M26 reuse the old_exact and new_exact strings of the earlier modular prototype runner, which match the v4 files unchanged. M27 is moved from `literals.py` (not in this slice) to `envelope.py`, as 902de954 ruling 2 requires.

**Line budget (MEASURED on the prototype, FORECAST for Builder code):**

| file | measured physical lines (`wc -l`) |
|---|---:|
| `scripts/stage1_v2_checker_mutants.py` | 164 |

164 <= 200 self-set target, <= 285 forecast, <= 300 hard cap. Counted-line rule: three-dot `git diff --numstat <base>...HEAD`, added plus removed, excluding only `buildlog/cards/*`, `buildlog/ledger/entries.jsonl` and `buildlog/LEDGER.md`. Zero semicolon tokens (tokenize).

## 4. Tests, mutants, measurement
v1 prototype results (kept for the record; single box run, Python 3.13.5, UNVERIFIED, not H2), on a scratch copy of the PR-1a-1 v4 prototype plus the v1 runner:
- `SB_SYMPY_MODE=on`: baseline PASS, M01 KILLED (T04), M02 KILLED (T04), M03 KILLED (T04), M04 KILLED (T03), M05 KILLED (T03), M06 KILLED (T03), M07 KILLED (T02), M09 KILLED (T05), M11 KILLED (T05), M12 KILLED (T05), M13 KILLED (T05), M14 KILLED (T06), M15 KILLED (T07), M16 KILLED (T07), M17 KILLED (T07), M25 KILLED (T10), M26 KILLED (T11), M27 KILLED (T12); `mutants=18 killed=18 survived=0`; exit 0.
- `SB_SYMPY_MODE=off`: identical, exit 0. With sympy blocked through `sys.meta_path`: identical in both modes, exit 0.
- M27 planted alone: only `FAIL: test_12_subprocess_meta_path_isolation`, child assertion `VIOLATIONS == []` sees `['json', 'json', 'json']`, in both modes.
- `--expect-mutants 17`: exit 1. `--expect-mutants 19`: exit 1. `--expect-mutants` missing: exit 1. `--expect-mutants` with no value or a non-integer: exit 2. `--expect-tests 10`: baseline fails, exit 1. Broken baseline test: exit 1, no mutant planted.
- `--self-test`: no-op refused, equivalent rewrite SURVIVED, `self-test PASS`, exit 0.
- Negative probes on edited copies of the runner, both SymPy modes, each exit 1: M27 expected test changed to T04 (NOT KILLED BY EXPECTED TEST); M11 made a SyntaxError (refused by `ast.parse`); M11 made to raise SyntaxError at run time (rejected by the output check); M01 old_exact missing (count 0); M11 old_exact `require(` (count 21); M11 no-op (new == old).

v2 results (single box run, Python 3.13.5, UNVERIFIED, not H2), scratch copy of the PR-1a-1 v4 prototype plus the v2 runner:
- Honest `--expect-mutants 18 --expect-tests 11`: `SB_SYMPY_MODE=on` and `off` each baseline PASS, 18 KILLED lines, `mutants=18 killed=18 survived=0`, exit 0; on and off outputs identical. SymPy blocked by a `sitecustomize` meta_path finder (confirmed `import sympy` fails): same in both modes, exit 0.
- `--self-test`: `self-test PASS`, exit 0. `--expect-mutants 17`, `19`, missing: exit 1.
- P1: M25 relabelled to expect T04 plus `print('test_04_question_hash_answer_binding')`: `M25 NOT KILLED BY EXPECTED TEST`, `killed=17 survived=1`, exit 1, both modes. Control (relabel, no print): same, exit 1.
- P2: M01 replaced by a behaviour-neutral mutant that only prints the T04 name at import (stdout shows that name; the only stderr header is `FAIL: test_12_subprocess_meta_path_isolation`): `M01 NOT KILLED BY EXPECTED TEST`, exit 1, both modes.
- P3: M25 relabelled to expect T04 plus `print('FAIL: test_04_question_hash_answer_binding (')` (stdout starts with that forged header; stderr header is `FAIL: test_10_public_entry_fails_closed`): `M25 NOT KILLED BY EXPECTED TEST`, exit 1, both modes.
- P4: M25 filename `../../victim.py`: `M25 INVALID: mutant filename is not a plain name inside the temp package copy`, exit 1, victim file unchanged, both modes.
- P5: M25 filename an absolute path to a scratch file: same INVALID line, exit 1, no traceback, target file unchanged, both modes.
- P6: M11 replaced by `exec` mixing tab and spaces (runtime `TabError` in output): `M11 INVALID: syntax error in test output`, exit 1, both modes.
- Re-run negative probes, both modes, each exit 1: missing anchor (count 0), duplicate anchor (count 21), no-op, SyntaxError mutant, M27 relabelled to T04.

Measure commands (repo root, pinned env, planned, NOT RUN on repo code, DE-23):
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 SB_SYMPY_MODE=on uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 18 --expect-tests 11`, exit 0 and `mutants=18 killed=18 survived=0`.
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 SB_SYMPY_MODE=off uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 18 --expect-tests 11`, exit 0 and `mutants=18 killed=18 survived=0`.
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 uv run --frozen python scripts/stage1_v2_checker_mutants.py --expect-mutants 17 --expect-tests 11`, exit 1; repeat with `--expect-mutants 19`, exit 1.
- `BRAIN_VAULT_DIR=/nonexistent-vault PYTHONDONTWRITEBYTECODE=1 uv run --frozen python scripts/stage1_v2_checker_mutants.py --self-test`, exit 0 and `self-test PASS`.
- `BRAIN_VAULT_DIR=/nonexistent-vault SB_SYMPY_MODE=on uv run --frozen python scripts/stage1_v2_checker_tests.py --expect-tests 11`, exit 0 and `tests 11`; repeat with `SB_SYMPY_MODE=off`.
- `wc -l scripts/stage1_v2_checker_mutants.py scripts/stage1_v2_checker/*.py scripts/stage1_v2_checker_tests.py` and `git diff --numstat <base>...HEAD` recorded; counted diff <= 285 forecast, <= 300 hard; `git diff --name-only <base>...HEAD` shows no change to the checker package or its tests.
- `BRAIN_VAULT_DIR=/nonexistent-vault uv run --frozen python -m unittest scripts.reason_engine_tests -q` in both SymPy modes, 0 HARD, frozen 132 unchanged.

Test wiring (4abfd058 ruling 3): if PR-1a-2 lands before PR #198 (A1a-2a) merges, run standalone and label it standalone under DE-23/L-0080 in the PR text, with wiring in the immediate follow-on registry PR; once PR #198 merges, register in `scripts/test_all.py` and add to `expected_suites` in `scripts/system_safety_tests.py`.

Disclosure (Q3 condition 2): the PR-1a-1 + PR-1a-2 pair accepts nothing yet and claims ZERO Step 5 gate pass. Q3 condition 1 is met only by the pair, and only after independent reproduction.

## 5. How it could fool us, LIMITS
- A runner that counts any non-zero exit as a kill can be fooled by syntax errors or unrelated crashes. Caveats 2 and 3 state the stricter rule and its remaining limits, including a forged header written to stderr.
- A mutant list written by the same author as the tests shares blind spots; Red-team should plant its own mutants.
- 18 mutants do not cover the extra probes named in caveat 1, nor the T12 limits in caveat 6.
- Tests passing is not verification (DE-06). The prototype is a design model outside the repo, single run, UNVERIFIED. Windows and laptop behaviour NOT MEASURED. Gates 2, 6, 7 NOT MEASURED.

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
- do_not_retry_unless: the new card cites a written Overseer ruling, cites the landed PLAN.md line 60 Option A amendment, cites the landed PR-1a-1, keeps all three 50c531ed Q3 conditions, keeps exactly the 18 mutants M01 to M07, M09, M11 to M17, M25 to M27 unless a written Overseer ruling changes the list and the expected count, keeps M27 as a dynamic `__import__("json")` inside `envelope.py` or `__init__.py` killed by T12, keeps the kill rule that requires a unittest FAIL or ERROR header for the expected test on stderr and rejects SyntaxError, IndentationError and TabError output, keeps 0 survivors in both SymPy modes by a command that asserts its counts, keeps zero edits to the checker package and its tests, and shows a measured counted diff <= 300 (forecast <= 285) with no semicolon packing.
