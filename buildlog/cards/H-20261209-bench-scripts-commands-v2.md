# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-bench-scripts-commands-v2
- Author bot: Cloud Agent (cursor/bench-scripts-commands-v2-660b)
- Area: harness
- Prior attempts checked: `python buildlog/tools/buildlog.py check` on this branch's base (origin/master ec4cacf931dd0089a9432f890d8465328a6bb8c8) reported 76 entries, 0 problems. `buildlog.py search` for "fail closed", "BRAIN_VAULT_DIR", and "mutants" hits the FAILED live-vault guard attempts (PRs #66 and #67). Dead ends read: DE-17, DE-18, DE-20, DE-05. This card replaces #109, Overseer FAILED (round 2, final) at e42ae4201583c74b6e15c7362393381ae7d2940b, review pr109-e42ae42-review.md. That review file is not in the repo, /cursor/stores, /tmp, or the PR #109 comments or files (the close comment names it). The two survivor names below are the ones the mutant script prints.

## 1. Hypothesis (one sentence)
If the code and tests stay the bytes from e42ae420 and the measured commands are two separate exact lines, with no placeholder and no `&&`, then an Overseer can re-run them: strace visible kills every mutant (rc 0), and strace hidden by an explicit real PATH exits 1 with exactly two pointer-before-refuse survivors.

## 2. Gates (fixed now; cannot be changed after code starts)
- The only red gate on #109: the measured command contained the placeholder `PATH=<venv-bin-only>`, and the strace-hidden mutants step exits 1 by design, so the `&&` chain can never succeed. This card does not change that exit. It records two commands that can each be run.
- Line A, strace visible. The suite uses `shutil.which("strace")`; the mutant runner inherits PATH and does not look up strace itself. Expect rc 0 and all mutants killed.
- Line B, the same script. PATH is this machine's real PATH with the strace directory removed. `command -v strace` is `/usr/bin/strace`. `/bin` is a symlink to `usr/bin`, so `/bin` is that same directory and is removed too; otherwise `shutil.which("strace")` still finds `/bin/strace`. Expect rc 1. The two survivors are `evaluate_retrieval pointer-before-refuse` and `speed_benchmark pointer-before-refuse`.
- Code and test blobs stay identical to e42ae420. No edit to make them apply. No old card. No copied ledger rows.
- The ledger entry for this replacement PR is assigned by `buildlog.py add`. This card does not choose that number. claim_status stays UNVERIFIED. Verdict is not WORKED. `buildlog.py check` must report 0 problems.
- No force-push. No merge to master. No allowlist, gate, harness, QUEUE, or ci.yml edit.

Exact lines, not an `&&` chain. `python` is not on this PATH; the interpreter is `/usr/bin/python3`, so line B still starts when `/usr/bin` is absent from PATH.

1. strace visible, expect rc 0, all mutants killed:

`PATH=/usr/local/cargo/bin:/exec-daemon:/exec-daemon/tools:/usr/local/cargo/bin:/home/ubuntu/.nvm/versions/node/v22.23.4/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /usr/bin/python3 scripts/bench_vault_env_guard_mutants.py`

2. strace hidden, expect rc 1, survivors `evaluate_retrieval pointer-before-refuse` and `speed_benchmark pointer-before-refuse`:

`PATH=/usr/local/cargo/bin:/exec-daemon:/exec-daemon/tools:/usr/local/cargo/bin:/home/ubuntu/.nvm/versions/node/v22.23.4/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/sbin /usr/bin/python3 scripts/bench_vault_env_guard_mutants.py`

The ledger entry for this replacement PR also records the unittest as its own third line, not joined with `&&` (expect rc 0 where strace is visible):

`PATH=/usr/local/cargo/bin:/exec-daemon:/exec-daemon/tools:/usr/local/cargo/bin:/home/ubuntu/.nvm/versions/node/v22.23.4/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /usr/bin/python3 -m unittest -v scripts/bench_vault_env_guard_tests.py`

Sample-size note: these are generated mutant and env-value families, not a sample of real vaults. A pass shows those classes. It does not prove there is no other bypass.

## 3. Smallest change that tests it
No new logic. The following files are copied byte for byte from e42ae420: `scripts/evaluate_retrieval.py`, `scripts/speed_benchmark.py`, `scripts/bench_vault_env_guard_tests.py`, `scripts/bench_vault_env_guard_mutants.py`, `scripts/system_safety_tests.py`, `scripts/test_all.py`.

## 4. How it could fool us
A command that still has a placeholder, `$PATH`, `$(...)`, or joins the exit-1 step with `&&` is not re-runnable. rc 1 on line B is the expected result when the strace case is skipped, not a pass. Author numbers stay UNVERIFIED until someone else re-runs both lines. Same-user hooks (DE-05) and a `BRAIN_VAULT_DIR` set to the live vault are still outside this guard.

## 5. Kill condition
#109 already used the final fix round. If these two lines are still not runnable as written, stop. Do not edit the e42ae420 code to make a command pass.
