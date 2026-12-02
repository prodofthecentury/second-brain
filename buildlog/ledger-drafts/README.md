# Ledger drafts (not the chain)

The Antigravity queue worker writes one file per task in this folder:

`buildlog/ledger-drafts/<Q-id>-<short-slug>.json`

Example: `buildlog/ledger-drafts/Q-012-cross-session.json`

The file uses the same fields as `buildlog/templates/entry-template.json`. It has no `id`, no `prev_hash` and no `hash`. `claim_status` is the single word `UNVERIFIED`.

`python buildlog/tools/buildlog.py check` does not read this folder. It only reads `buildlog/ledger/entries.jsonl`.

The Brain Ledger Keeper assigns the id and the chain at merge time with `python buildlog/tools/buildlog.py add --from-draft` on that file only. Plain `add` must not be used on a draft. The tool fills `id`, `prev_hash` and `hash`, forces the author and the date, refuses WORKED, REPRODUCED and VERIFIED, rewrites `LEDGER.md`, and deletes the draft. One draft becomes one chain entry. The handoff is in `buildlog/BOTS.md`, section 5.
