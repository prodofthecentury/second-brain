# Notes for H-20261209-step1-num-ctx-chat-v2 (not a card): the ledger entry for PR #104

Committed cards are never edited, so this note has its own file. The card stays byte-identical to its commit `c9e8b1fc7c09789b4dc1a4b6bef45695f1a5f516`.

- When the card was written, card G5 named the next free ledger id on origin/master. This bet is the ledger entry for PR #104.
- PR #92 (merge `eee6037`) took L-0075 on master first.
- In the merge of master `eee6037` into this branch (`4c85766`), the ledger entry for PR #104 was re-appended with `buildlog.py add`, unchanged except `id`, `prev_hash` and `hash`, chained on master's L-0075 (hash `2e2d4ca1f68937a6631094634e622cf562c881e57510f28629a41815e3607e54`).
- After origin/master `9177951` (PR #112) took L-0076, the ledger entry for PR #104 was re-appended again with `buildlog.py add`, chained on master's L-0076 (hash `952cf6e8c44f2120dba684f2371d3c5bb81a3e3322062ca9c69ff03d02fdf150`).
- G5: "Renumbering because an open ledger PR lands first is expected and is not a gate failure." It is still the bet's only ledger entry: verdict INCONCLUSIVE, claim_status UNVERIFIED.
- This note was first appended to the card as "## Addendum (merge of master eee6037)" in `4c85766`; that was an edit to a committed card, so it was removed from the card and moved here.
