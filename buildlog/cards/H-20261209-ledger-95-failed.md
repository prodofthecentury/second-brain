# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-ledger-95-failed
- Author bot: Cursor cloud agent (helper)
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on `cursor/vault-copy-refusal-family-660b` (#92 head ab1849c): 75 entries, 0 problems. Search `vault guard`: L-0034 FAILED (unresolved compare, DE-18), L-0072/L-0073 FAILED (#66/#67, DE-20), L-0075 (#92 family). Closed PR #95's own L-0076 (INCONCLUSIVE) never reached master and is not carried here. Dead-ends: DE-18, DE-20.

## 1. Hypothesis (one sentence)
If we append one FAILED / UNVERIFIED `process` row for closed PR #95 (smoke resolved vault guard, head 03ac110e) on top of #92's L-0075, with the Red-team Risk Gate binding STOP and its findings 1-5 in `why` and `measured.command` = `NONE: risk-gate STOP` (AGENTS.md section 7), then `buildlog.py check` reports 76 entries, 0 problems and `search vault guard` returns the row with its `do_not_retry_unless`.

## 2. Gates (fixed now; cannot be changed after the ledger edit starts)
- Hard gates: `python3 buildlog/tools/buildlog.py check` prints `76 entries, 0 problems`; the new row is L-0076, `prev_hash` = L-0075's hash; `search vault guard` lists L-0076. No edit to any existing row. No QUEUE.md, loop-allowlist, gate, harness, pin, sealed-data or code change. No merge of #95's branch.
- Measure: `python3 buildlog/tools/buildlog.py check` and `python3 buildlog/tools/buildlog.py search vault guard`. Dataset: NONE.
- Sample-size note: one row; proves the chain and the search hit only.

## 3. Smallest change that tests it
This card, `buildlog/ledger/entries.jsonl` (+1 row via `buildlog.py add`), regenerated `buildlog/LEDGER.md`. No dead-end line: DE-18 and DE-20 already cover the class, and the AGENTS.md protocol does not require one per STOP.

## 4. How it could fool us
Re-using #95's L-0076 row (different content, wrong verdict). A STOP logged as if we reproduced it: the findings are the Red-team's run, relayed by gork; this row says so and stays UNVERIFIED.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## Addendum (2026-12-09): this PR now also records #94
Appends L-0077: FAILED / UNVERIFIED `laptop` row for closed PR #94 (Step 1 num_ctx, head 2b5e403a), the Overseer's round-2 (final) FAILED verdict with its red gates in `why` and `measured.command` = `NONE: Overseer FAILED round 2`. Gate for this addendum: `buildlog.py check` prints `77 entries, 0 problems`; L-0077 `prev_hash` = L-0076's hash; `search num_ctx` lists L-0077. No edit to any existing row.
