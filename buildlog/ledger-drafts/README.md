# Ledger drafts (not the chain)

The Antigravity queue worker writes one file per task in this folder:

`buildlog/ledger-drafts/<Q-id>-<short-slug>.json`

Example: `buildlog/ledger-drafts/Q-012-cross-session.json`

The file uses the same fields as `buildlog/templates/entry-template.json`. It has no `id`, no `prev_hash` and no `hash`. `claim_status` is the single word `UNVERIFIED`.

`python buildlog/tools/buildlog.py check` does not read this folder. It only reads `buildlog/ledger/entries.jsonl`.

The Brain Ledger Keeper assigns the id and the chain at merge time: run `python buildlog/tools/buildlog.py add` on the draft (the tool fills `id`, `prev_hash` and `hash`, then rewrites `LEDGER.md`), then delete the draft in that same commit. One draft becomes one chain entry. The handoff is in `buildlog/BOTS.md`, section 5.
