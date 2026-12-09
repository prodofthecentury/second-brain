# Notes for card H-20261209-ledger-95-failed: this PR now also records #94

The card itself is unchanged (committed in 768e99e); this note lives in its own file because committed cards are never edited.

Appends one more row after the #95 FAILED row: FAILED / UNVERIFIED `laptop` row for closed PR #94 (Step 1 num_ctx, head 2b5e403a), the Overseer's round-2 (final) FAILED verdict with its red gates in `why` and `measured.command` = `NONE: Overseer FAILED round 2`. Gate for this note: `buildlog.py check` prints `0 problems` with the #94 row last; its `prev_hash` = the #95 row's hash; `search num_ctx` lists it. No edit to any existing row. Ids are whatever `buildlog.py add` assigns on top of master at merge time.
