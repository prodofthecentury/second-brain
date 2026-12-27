# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261226-surfacing-date-baseline-v2
- Author bot: Specialist 9 (Surfacing Date Baseline Engineer)
- Area: memory
- Prior attempts checked: on origin/master `4fcd36122bd21ea0945cb3d940243adec37293dd`, `python3 buildlog/tools/buildlog.py check` -> `108 entries, 0 problems`. `search surfacing`, `search surface_dates`, `search fromisoformat` -> no entries. Dead-ends checked: DE-01, DE-04, DE-14, DE-17, DE-18, DE-21, DE-22, DE-23, DE-24. Patterns: PP-03, PP-04, PP-06, PP-10. PLAN.md has no surfacing step. Open PR #162 carries the earlier card H-20261216-surfacing-date-baseline and is not on master; this v2 card is a new file and does not edit that card. This card was not on master at `4fcd3612`; it is written here from the v2 brief before any code.

## 1. Hypothesis (one sentence)
If a read-only scan of a fake marked vault copy extracts explicit `YYYY-MM-DD` dates with the boundary regex `(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)`, accepts a hit only when `date.fromisoformat` round-trips to the same ASCII bytes, slices that span from the source line so the shown bytes equal the note bytes, and requires an explicit `--as-of` with no `date.today()` fallback, then 12 or more unit tests covering invalid calendar dates, digit-boundary neighbours, and timezone/`--as-of` edges pass with 0 misses.

## 2. Gates (fixed now; cannot be changed after code starts)
PLAN.md has no surfacing step. These gates are this card's own, copied from the v2 brief. They are not PLAN.md exit gates and they do not loosen any existing gate.
- G1: `python3 -m unittest scripts.surface_dates_tests -v` exits 0 with at least 12 tests run and 0 failures.
- G2: invalid calendar dates (`2026-02-30`, `2026-13-01`, `2025-02-29`, `2026-00-10`) are not extracted. Leap day `2024-02-29` is extracted when it is on or after `--as-of`.
- G3: digit-boundary neighbours `12026-12-26` and `2026-12-261` are not extracted. A date bounded by non-digits is extracted.
- G4: `--as-of` is mandatory. Missing `--as-of`, compact `20261226`, datetime, and timezone forms (`2026-12-26T00:00:00`, `2026-12-26T00:00:00+13:00`, `2026-12-26Z`) exit non-zero. The scanner source contains no `date.today(`.
- G5: a date equal to `--as-of` is shown; a date one day earlier is not. Each shown span is byte-equal to the source line slice at the reported offset.
- G6: tests use only a fake marked temp vault. An unmarked copy is refused. Note bytes are unchanged after the scan. No live vault path is read.
- G7: counted added lines from `git diff --numstat origin/master...HEAD`, excluding `buildlog/cards/`, are at most 300.
- Measure: `python3 -m unittest scripts.surface_dates_tests -v` and `python3 buildlog/tools/buildlog.py check`. Dataset: fake temp vaults written by the tests. No owner notes.
- Sample-size note: 0 failures on n tests only shows the miss rate on those tests is below about 3/n (95%). Usefulness on the owner's notes stays NOT MEASURED.

## 3. Smallest change that tests it
Commit this card alone first. Then add `scripts/surface_dates.py`, `scripts/surface_dates_tests.py`, and the smallest `scripts/test_all.py` / `scripts/system_safety_tests.py` wiring so CI runs the suite. Aim under 300 counted lines. No keyword lists, no model call, no write to any note, no `date.today()`. Each new rule has a generated family of valid dates plus must-not-fire neighbours (PP-04). Windows-safe: `tempfile`, `pathlib`, `HOME`/`USERPROFILE`/`LOCALAPPDATA`/`XDG_DATA_HOME` pointed at the fake home.

## 4. How it could fool us
- Accepting `fromisoformat` without the digit-boundary guard, so `12026-12-26` fires.
- Reconstructing the date with `isoformat()` and calling that a cited span.
- Defaulting `--as-of` to the wall clock, so the same vault prints different rows on different days.
- Accepting a timezone datetime as `--as-of`.
- Reading the live vault, or writing a shown-nudge log.
- Counting a generated family as proof the owner would want the nudge.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## do_not_retry_unless
Retry only with a new card that keeps strict `fromisoformat` plus the digit-boundary guard, byte-equal line slices, mandatory `--as-of`, fake temp vaults only, and 12 or more unit tests for invalid dates, boundary digits, and timezone/`--as-of` edges.
