VERDICT: INCONCLUSIVE
Card committed before the code: no code in this pull request.
The card `buildlog/cards/H-20261203-q026-speed-fill-adjacency.md` is commit `c145fe863ed3` (3 Dec 2026, 4:42 pm NZDT). That commit contains only the card. The next commit, `f3be81e46a3a` (3 Dec 2026, 4:45 pm NZDT), edits `buildlog/ledger/entries.jsonl`. That is a ledger row, not a program.
Head reviewed: `abe10202b53a8bb634ee4524587c2ac97656b907` (PR #73).
This box is not the laptop. The last ledger row on this head records preflight `blocked_no_pin_prose`, runs 0, verdict INCONCLUSIVE. The 24 speed-benchmark runs were not executed.
Not measured: the 24 clean detached `origin/master` runs and the cache_fill_and_read_ms adjacency check. Those need the laptop.
