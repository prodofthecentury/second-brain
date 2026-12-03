# Hypothesis card (one page max; committed BEFORE any other change in this PR)

- Card id: H-20261204-codex-second-runner-v2
- Author bot: gork (executor), at the owner's request ("lets set up codex the same as antigravity to help build", 3 Dec 2026; "you need to give them both instructions/tasks")
- Area: laptop (process; docs only, no engine code)
- Supersedes: the two cards of closed PR #81 (`H-20261203-codex-second-runner`, `H-20261203-codex-series-claim-guard`), which are not in this tree. #81 was FAILED final by the Overseer on a process gate (card not first in history); its tree 51391ed0 is the starting content here.
- Prior attempts checked: `python buildlog/tools/buildlog.py search second runner codex` (0 hits). Reviews read: Red-team `riskgate-81-5168caca.md` (GO-WITH-CHANGES: ls-remote rc gap, R9 not checkable, Q-043). Dead end avoided: a card added in the same commit as the change it gates, and editing the frozen v4 card.

## 1. Hypothesis (one sentence)
If the owner pastes the same buildlog/SHARED-RUNNER-GOAL.md into Antigravity and Codex, and AGENTS.md R6-R9, the QUEUE guards for Q-032 to Q-037 and Q-043, and an append-only allowlist block cover both runners with a fail-closed claim read and a checkable one-measurement-at-a-time scan, then the two runners never work the same series task and never run two measurements at once, as far as instructions can bind them.

## 2. Gates (fixed now; cannot change after the content commit)
- Hard: this card is the only change in commit 1; the content commit is commit 2, on top of origin/master `2d26f6cd`. `git diff --stat origin/master` lists only this card, `AGENTS.md` and files under `buildlog/`. Nothing under `scripts/`, `.github/`, the harness, gates, ledger, HALT, pins or sealed data. No ledger entry is added.
- Hard: `buildlog/loop-allowlist.txt` is a pure append: master's 82 lines are a byte-identical prefix (`cmp` prints nothing) and there are no deleted lines. The append adds only: (a) the `codex/status` and `codex/<task-id>-<short-name>` substitutions for the existing `status-update` and `feature-branch-pr` actions, and (b) three read-only commands, `git fetch origin codex/status "refs/heads/codex/*:refs/remotes/origin/codex/*"`, `git show origin/codex/status:STATUS.md`, `git ls-remote --heads origin "refs/heads/codex/*"`, for the series tasks only.
- Hard, fail closed: if ANY of the three codex read commands fails or is refused (exit code rc != 0, `git ls-remote` included), the task writes STATUS BLOCKED `precondition: claim state unreadable` and does not run. Empty `git ls-remote` output means no Codex claims ONLY when rc == 0 (then fetch and show are skipped). If any `codex/*` ref exists and fetch or show then fails, or `git show` finds no STATUS.md, the same BLOCKED applies. This sentence is in this card, in the allowlist block, and in every Q-032 to Q-037 and Q-043 guard sentence.
- Hard: `buildlog/SHARED-RUNNER-GOAL.md` is byte-identical to the owner's prompt (sha256 `98348ed4f116d3c29bfb0adf96d3342619627259f0c816194d588efe3f4b975d`). The v4 card and all other master cards are byte-unchanged.
- Hard, Q-043 (still BLOCKED): its claim-guard sentence gets the same both-runner guard as Q-032 to Q-037 (both STATUS files, `antigravity/q-?0*43` and `codex/q-?0*43` heads, rc rule). Its BLOCKED token and unblock condition are unchanged. The OPEN set stays exactly Q-032 to Q-037 and the 11 reason_bench command spans are byte-identical to master.
- Hard, R9 checkable: before starting any benchmark-local, reason-bench-local, laptop-measure or test-vault-copy run (every series task precondition says it, Q-032 included), the runner reads the WHOLE of both `antigravity/status:STATUS.md` and `codex/status:STATUS.md`, not only the newest line. A line for another measurement task with state CLAIMED, WORKING or TESTING and no later DONE, FAILED, BLOCKED, PR-OPEN or BACKED-OFF line for the same task id means a measurement is active: the runner writes STATUS BACKED-OFF and does not start. (PR-OPEN and BACKED-OFF also end a measurement: after PR-OPEN the run is finished, and otherwise a finished task that never gets a DONE line would block the laptop forever. The brief named DONE, FAILED and BLOCKED; this is the one addition.) Same fail-closed read rule applies; a missing `codex/*` ref set (rc 0, empty) is no Codex lines.
- Hard: `python buildlog/tools/buildlog.py check` exits 0 with 69 entries, 0 problems.
- Not measured: a live two-runner race, the 60-second claim re-read, clock skew between runners. UNVERIFIED.

## 3. Smallest change that tests it
Commit 2 only: shared goal file; AGENTS.md R6 owner exception, R7, R8, R9 and the enforcement sentence; matching R6/R7 wording in AGENTS-READ-FIRST.md and ANTIGRAVITY-LOOP-GOAL.md; QUEUE.md header plus the Q-032 to Q-037 and Q-043 guard and precondition sentences (no other task text); the allowlist append. No `runner:` exclusion.

## 4. How it could fool us
A failed `ls-remote` read as empty (the Red-team gap this card closes). Scanning only the newest STATUS line. Both runners passing the pre-claim read in the same window. Clock skew inverting "earlier" in the claim race. A crashed runner's start line blocking a measurement forever (only that runner's own branch can end it; gork or the owner must say so). Reading R9 as a lock: it is not one.

## 5. Honest limits
Push scope is prose-enforced: the allowlist names no exact `git push` command or destination refspec, so "push ONLY to `codex/*`, never to master or a non-`codex/*` branch" is an instruction, exactly as `antigravity/*` is today. Nothing in this repo enforces R2 to R9 (UNVERIFIED, AGENTS.md section 6). The bare `git fetch origin` in SHARED-RUNNER-GOAL.md is wider than the allowlisted forms; the series path uses tight refspecs.

## 6. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not edit allowlist lines 1 to 82 or any existing card in place.
