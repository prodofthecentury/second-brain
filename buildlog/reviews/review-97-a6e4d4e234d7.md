VERDICT: FAILED
Card committed before the code: no code in this pull request.
The card `buildlog/cards/H-20261209-ledger-95-failed.md` is commit `768e99e1e9d7` (9 Dec 2026, 6:41 pm NZDT). That commit contains only the card. The next commit, `1fa22ade3f34` (9 Dec 2026, 6:41 pm NZDT), edits `buildlog/ledger/entries.jsonl`. That is a ledger row, not a program. A notes file, `buildlog/cards/H-20261209-ledger-95-failed-notes-94.md`, was added later in `cde508634e8e` (9 Dec 2026, 7:59 pm NZDT).
Head reviewed: `a6e4d4e234d762f2903a3fe8770a481f21c299ee` (PR #97).
Reproduction on this head failed the card gate.
`python3 buildlog/tools/buildlog.py check` exited 1 and printed `92 entries, 3 problems`: L-0085 id should be L-0091 and its prev_hash does not match, and L-0086 id should be L-0092. The card requires `76 entries, 0 problems`. `python3 buildlog/tools/buildlog.py search vault guard` did not list L-0076.
Not measured: nothing further. The ledger gate as written did not pass.
