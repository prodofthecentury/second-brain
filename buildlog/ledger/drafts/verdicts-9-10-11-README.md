# Draft ledger entries: Overseer verdicts for PR #11, #9, #10

Not on the chain yet. Card: `buildlog/cards/H-20261209-record-verdicts-9-10-11.md`; round-2 changes: `buildlog/cards/H-20261209-record-verdicts-9-10-11-round2-note.md`.

Ids are not fixed here. `buildlog.py add` assigns id, date, prev_hash and hash at `add` time, in merge order. Append in this order, then delete the drafts in the same PR:

```
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr11-ab0e650b.json
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr9-f51d45a.json
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr10-03a7d4c6.json
python3 buildlog/tools/buildlog.py check
```

All three are recorded as relayed rulings, verdict INCONCLUSIVE with claim_status UNVERIFIED (owner decision; gork reported the Overseer re-ran all three reviews). Each keeps the relayed WORKED ruling word for word in `result` and `why`. Review files, in gork's `/workspace/second-brain-specs/`: `pr11-ab0e650-and-pr9-f51d45a-review.md` (#11, #9) and `pr10-03a7d4c6-review.md` (#10). The drafting author cannot read them; the sha and CI facts in each draft were checked with git, `gh pr view` and the check-runs API.

The #9 ruling at its merged head 3d11c555 is conditional on CI 12/12 plus a Red-team GO. CI 12/12 on 3d11c555 is shown in the draft; the Red-team GO is not shown.
