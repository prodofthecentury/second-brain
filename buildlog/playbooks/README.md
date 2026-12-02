# Playbooks: outside-the-box workarounds

A playbook records a workaround for something an AI first said "can't be done". Each one keeps the history, not just the trick: the problem, the dead ends, the solution, the outcome (with its ledger id and whether it is REPRODUCED or UNVERIFIED), and a dated history.

Rule (also in the root `AGENTS.md`): before saying something can't be done, search this folder and the ledger (`python buildlog/tools/buildlog.py search <idea>`) for a workaround. After you find a new one, write a playbook entry here with problem, dead ends, solution, outcome, and add the ledger entry that backs it.

A playbook is not proof. Only the ledger (and `proven-patterns.md` for reproduced wins) says what is verified. An outcome stays PENDING or UNVERIFIED until a different bot has re-run it.

| Playbook | Problem | Ledger | Outcome |
|---|---|---|---|
| [agent-without-connector.md](agent-without-connector.md) | Working autonomously with a local agent that has no connector or API (Antigravity) | L-0025 | PENDING, UNVERIFIED |
