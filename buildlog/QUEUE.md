# Work queue (gork adds tasks here; Antigravity takes them top-down)

Rules: follow the REQUIRED steps R1-R7 in AGENTS.md §6 first. Read this file only from origin/master (`git fetch origin master` then `git show origin/master:buildlog/QUEUE.md`, never a bare `git pull`). Claim the top OPEN task only with a `CLAIMED` line in STATUS.md on branch `antigravity/status`, never with a commit to master; mark it `DONE <PR link>` or `FAILED <ledger id>` inside that task's PR. Never take a task marked `gork-only`. Never reorder, delete or edit task text; only gork adds tasks.

## Q-001 DONE https://github.com/prodofthecentury/second-brain/pull/14: Laptop measurement baseline (PLAN Step 3)
See buildlog/ANTIGRAVITY-GOAL-STEP3.md for the full brief and done-checklist.

## Q-002 OPEN: 3 controlled laptop re-runs of measure_laptop (AC power, fixed power plan, no background apps)
Save raw trial arrays with n>=20 per metric. Blocked until the measure_laptop.py safety fixes from the PR #14 review are merged and the script is pinned (L-0029).
