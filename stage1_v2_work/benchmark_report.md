# Stage 1 v2 Benchmark & Verification Report

- **Overall Status:** ALL 4 GATES PASSED
- **Python Version:** `3.12.16`
- **Runtime Platform:** `Linux-6.18.65-x86_64-with-glibc2.39`
- **Multiprocessing Context Tested:** `spawn` (`ProcessPoolExecutor`, Windows spawn-compatible)
- **Module Independence (AST verified):** `stage1_v2_checker.py` has zero imports from `stage1_v2_parser.py`
- **Encoding & Line Endings:** UTF-8, LF-only verified across all modules

## Mandatory Pass Gates Summary

| Gate | Metric | Measured | Requirement | Status |
| :--- | :--- | :--- | :--- | :--- |
| Gate 1: Positive Accuracy | Handled / Total (Hard Failures) | `179 / 179` (`abstained=0`, `hard_failures=0`) | `>=150` cases, `hard_failures == 0` | PASS |
| Gate 2: Adversarial Tamper | `checker_accepts_tampered` | `0 / 280` | `0 / >=200` | PASS |
| Gate 3: Must-Not-Fire | `false_fires` | `0 / 1120` | `0 / >=1,000` | PASS |
| Gate 4: Warm Latency & Spawn MP | Warm p50 / p95 / p99 / max (600 calls) | `0.262 ms` / `0.629 ms` / `1.012 ms` / `1.122 ms`; spawn MP `PASS` | `p95 <= 50 ms` over `>=500` calls + spawn MP pass | PASS |

## Gate 1: Per-Domain Breakdown

| Domain | Total | Handled | Abstained | Hard Failures |
| :--- | ---: | ---: | ---: | ---: |
| `arithmetic` | 30 | 30 | 0 | 0 |
| `percentage_ratio` | 29 | 29 | 0 | 0 |
| `rate_work` | 30 | 30 | 0 | 0 |
| `unit_conversion` | 36 | 36 | 0 | 0 |
| `date_calendar` | 27 | 27 | 0 | 0 |
| `linear_equation` | 27 | 27 | 0 | 0 |

## Gate 2: Adversarial Tamper Mutant Breakdown

| Attack Category | Mutants Tested | Checker Accepted |
| :--- | ---: | ---: |
| `cross_question_replay` | 18 | 0 |
| `dropped_step` | 20 | 0 |
| `extra_junk_fields` | 18 | 0 |
| `forged_literal` | 22 | 0 |
| `invalid_domain_constraint` | 12 | 0 |
| `off_by_one` | 24 | 0 |
| `resource_dos_tamper` | 12 | 0 |
| `self_consistent_forgery` | 12 | 0 |
| `sign_flip` | 20 | 0 |
| `spoofed_span` | 20 | 0 |
| `swapped_operands` | 18 | 0 |
| `tweaked_unit_factor` | 16 | 0 |
| `wrong_answer` | 30 | 0 |
| `wrong_domain` | 18 | 0 |
| `wrong_types` | 20 | 0 |

## Gate 3: Anti-Hijack Abstain Reason Distribution

| Abstain Reason | Count |
| :--- | ---: |
| `non_math_context` | 754 |
| `out_of_scope` | 248 |
| `ambiguous` | 106 |
| `input_limit` | 6 |
| `unicode_hostile` | 4 |
| `invalid_input` | 2 |

## Known Limits & Deliberate Abstain Boundaries

- **Ambiguous numeric dates** (`MM/DD/YYYY` vs. `DD/MM/YYYY`, e.g., `03/04/2026`): deliberately abstain (`ambiguous`). Use ISO `YYYY-MM-DD` or named months (`March 4, 2026`, `4 Mar 2026`).
- **Hedged / conversational / diary / code prompts**: any prompt with approximation words (`about`, `roughly`, `around`), subjective framing, reminders/meetings, relative dates (`yesterday`, `tomorrow`), or code/URL/path syntax abstains (`non_math_context`).
- **Resource & DoS caps**: input length capped at 2,000 chars, max 128 expression tokens, AST depth 24, max 64 certificate steps, exponent `|e| <= 1,000`, max rational digit length 2,000, date offsets `<= 100,000` days.
- **Unicode hostility**: leading BOM, NBSP, smart quotes, `−`, `×`, `÷`, and `·` are normalized; mid-token zero-width chars, combining marks, bidi overrides, and control chars abstain (`unicode_hostile`).
- **Physical & algebraic validity**: negative lengths/masses/volumes/energies/pressures/torques, temperatures below absolute zero (`< 0 K`), invalid calendar dates (`2023-02-29`), division by zero, non-linear equations (`x^2 = 9`), bare assignments (`x = 5`), underdetermined systems (`x + y = 20`), and singular 2x2 matrices abstain.
- **Business days**: standard Mon–Fri calendar days (no locale-specific public holidays).
- **Gallon convention**: bare `gal` defaults to exact US liquid gallon (`3.785411784 L`); `imp gal` (`4.54609 L`) is also supported explicitly.
