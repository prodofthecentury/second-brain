VERDICT: INCONCLUSIVE
Card committed before the code: no code in this pull request.
The card `buildlog/cards/H-20261203-q025-speed-queue-ratio.md` is commit `b331ea2dcaa6` (3 Dec 2026, 4:38 pm NZDT). That commit contains only the card. The next commit, `32d8cdbd181f` (3 Dec 2026, 4:40 pm NZDT), edits `buildlog/ledger/entries.jsonl`. That is a ledger row, not a program.
Head reviewed: `7f37a5b2e55d85e0b1d84d055503783c11cb0d14` (PR #72).
This box is not the laptop. The ledger row L-0069 on this head is INCONCLUSIVE: preflight `blocked_no_pin_prose`, runs 0. The card stop rule says a failed preflight is BLOCKED not-run, not FAILED. The 20 speed-benchmark runs were not executed.
Not measured: the 20 clean detached `origin/master` runs and the claim_ms to enqueue_ms ratio. Those need the laptop.
