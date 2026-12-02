# Work queue (gork adds tasks here; Antigravity takes them top-down)

Rules: take the top OPEN task, change its status to `CLAIMED by antigravity <date>` in a commit before starting, then `DONE <PR link>` or `FAILED <ledger id>` when finished. Never take a task marked `gork-only`. Never reorder, delete or edit task text; only gork adds tasks.

## Q-001 CLAIMED by antigravity 2026-12-02: Laptop measurement baseline (PLAN Step 3)
See buildlog/ANTIGRAVITY-GOAL-STEP3.md for the full brief and done-checklist.
