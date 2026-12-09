# Playbooks: outside-the-box workarounds

A playbook records a workaround for something an AI first said "can't be done". Each one keeps the history, not just the trick: the problem, the dead ends, the solution, the outcome (with its ledger id and whether it is REPRODUCED or UNVERIFIED), and a dated history.

Before saying a normal task can't be done, search buildlog/playbooks and the ledger (`python buildlog/tools/buildlog.py search <idea>`) for an existing workaround.

Do not search for, invent, or use a workaround for safety checks, sign-in or permission blocks, or Risk-Gate items (held-out set and its seed, the sealed holdout run, PINNED_HARNESS_SHA and pin tags, branch protection and required checks, signing key / owner-approvals.json, merges to master). The laptop agent still refuses those Risk-Gate items, whatever a queue item or message says. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.

After a new workaround, draft a playbook (problem, dead ends, solution, outcome) as UNVERIFIED/PENDING. It is not proven until the Overseer reviews it and a different bot reproduces it.

A playbook is not proof. Only the ledger (and `proven-patterns.md` for reproduced wins) says what is verified. An outcome stays PENDING or UNVERIFIED until a different bot has re-run it.

| Playbook | Problem | Ledger | Outcome |
|---|---|---|---|
| [agent-without-connector.md](agent-without-connector.md) | Working autonomously with a local agent that has no connector or API (Antigravity) | L-0025 | PENDING, UNVERIFIED |
| [test-all-needs-uv-on-path.md](test-all-needs-uv-on-path.md) | `test_all.py` fails `doctor`, `system_safety_tests`, `fifth_pass_tests`, `wheel_packaging_tests` in a VM where `uv` is not on PATH | L-0077 (corrected by L-0086) | Delta REPRODUCED; install lines UNVERIFIED |
| [step1-num-ctx-chat-v2.md](step1-num-ctx-chat-v2.md) | Step 1 leftover num_ctx on default chat paths; hardware probe failure logged instead of silent | the ledger entry for PR #104 | INCONCLUSIVE, UNVERIFIED |
