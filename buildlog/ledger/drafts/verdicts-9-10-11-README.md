# Draft ledger entries: Overseer verdicts for PR #11, #9, #10

Not on the chain yet. Card: `buildlog/cards/H-20261209-record-verdicts-9-10-11.md`.

Append these last, after #99 lands (open PRs #92, #91, #94, #97, #98, #99 take L-0075..L-0080), in this order:

```
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr11-ab0e650b.json   # intended L-0081
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr9-f51d45a.json     # intended L-0082
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr10-03a7d4c6.json   # intended L-0083
python3 buildlog/tools/buildlog.py check
```

`add` assigns id, date, prev_hash and hash, so the ids follow whatever is on master then. Delete the drafts in the same PR that appends them.

Source: Overseer rulings relayed by gork from off-repo review notes. The drafting author has not seen those notes; the sha facts in each draft were checked with git and `gh pr view`.
