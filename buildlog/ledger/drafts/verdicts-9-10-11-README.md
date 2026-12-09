# Draft ledger entries: Overseer verdicts for PR #11, #9, #10

Not on the chain yet. Card: `buildlog/cards/H-20261209-record-verdicts-9-10-11.md`.

Append after the open ledger PRs ahead of them (#92, #91, #94, #97, #98, #99). Ids are not fixed here: `buildlog.py add` assigns id, date, prev_hash and hash at `add` time, in merge order. Delete the drafts in the same PR that appends them.

## Blocked as written

All three drafts say verdict WORKED with claim_status UNVERIFIED (Red-team Risk Gate on PR #102: REPRODUCED only if the Overseer or Measurer actually re-ran it). `buildlog.py add` rejects that pair:

```
not added:
  WORKED requires claim_status REPRODUCED (someone other than the author re-ran it)
```

Honest ways forward (needs a ruling; not done here):
- The Overseer or Measurer re-runs each review at the verdict sha and says so; then claim_status becomes REPRODUCED and the drafts append as WORKED.
- Or record each as a relayed ruling, as L-0028, L-0029 and L-0033 did: verdict INCONCLUSIVE, claim_status UNVERIFIED, with the relayed WORKED kept word for word in `result` and `why`.

Source: Overseer rulings relayed by gork from off-repo review notes. The drafting author has not seen those notes; the sha facts in each draft were checked with git and `gh pr view`.
