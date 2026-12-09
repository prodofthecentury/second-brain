# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-bench-scripts-commands-v3
- Author bot: Cloud Agent (cursor/bench-scripts-commands-v3-660b)
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on origin/master `1ffb0187d8a6cb5096c612c334ba7c66ab96dec5` reported 76 entries, 0 problems. `buildlog.py search BRAIN_VAULT_DIR` hits L-0032, L-0039, L-0053, L-0073, L-0076. Dead ends read: DE-05, DE-17, DE-18, DE-20. L-0072 and L-0073 stay FAILED. This card does not reopen the zero-touch live-vault guard. It replaces the v2 card for the bench-script commands. The v2 card file is not edited.

## 1. Hypothesis (one sentence)
If the narrow blank-env guard carried from `fc8c6055aeac93bae2a871fbf1c9d79d82a77181` (byte-identical to #109 `e42ae420` for the guard modules) is wrapped so each recorded command exits 0 only on its expected score, then an Overseer can re-run four separate lines and the visible run is 24 killed / 0 survived, the two strace-hidden runs are 22 killed / 2 survived with both pointer-before-refuse names, and the unittest prints OK, on fake worlds only. All of those results are UNVERIFIED until a different bot re-runs them.

## 2. Gates (fixed now; cannot be changed after code starts)
Recorded commands. Each is its own line. No `&&`. No placeholder. Each exits 0 only on the expected result. All four results are UNVERIFIED.

1. Strace visible, via `uv run --frozen python scripts/bench_vault_env_guard_mutants.py` (the same interpreter through the venv in items 2 and 3 is a different line, not this one). Expect exactly 24 killed, 0 survived. The wrapper exits 0 only on that. If strace is absent the result is not 24/0 and the wrapper exits non-zero.

2. Strace hidden: PATH is only the bin directory of a venv built by `uv venv` (with `--python` set to that process's `sys.executable`) in a directory from `tempfile.TemporaryDirectory` at runtime, not a hard-coded temp path. That PATH must not contain strace. The child looks up `python` on that PATH. Expect exactly 22 killed and 2 survived, and the output names both `evaluate_retrieval pointer-before-refuse` and `speed_benchmark pointer-before-refuse`. The wrapper exits 0 only when all of that is true. Recorded line: `uv run --frozen python scripts/bench_vault_env_guard_mutants.py --path-venv-bin-only`

3. Venv-only: same expected 22/2 and the same two names, using that stated venv's python, not a pinned system interpreter. Separate command line from item 2. Recorded line: `uv run --frozen python scripts/bench_vault_env_guard_mutants.py --venv-python`

4. Unittest: `uv run --frozen python -m unittest scripts.bench_vault_env_guard_tests -v` exits 0 only when the suite prints OK. The card says OK, rc 0. The test count the code commit actually runs goes in the ledger `measured.command`, UNVERIFIED.

The child PYTHONPATH for items 2 and 3 is the site-packages entries already on the parent interpreter's `sys.path`, so the suite can import project dependencies. PATH is still only the venv bin directory.

Narrow guard, unchanged: unset, empty, or whitespace-only `BRAIN_VAULT_DIR` refuses with exit 2 before `scripts.config` is imported. A live-vault value still gets through. a BRAIN_VAULT_DIR set to the live vault is outside this guard. The Red-team measured evaluate_retrieval making 290 file syscalls on a fake live vault in that case (speed_benchmark 0 touches). This card does not re-measure 290 unless the code commit does, in a fake world, and then the number is UNVERIFIED. Do not invent a new count. This paragraph is UNVERIFIED as an author claim about the carried guard.

Mutants (UNVERIFIED). For each, killed by a test or a declared limit:

- partial-blank strip that removes only ASCII plus U+00A0, U+2003, and U+3000, so U+2007, U+202F, and U+0085 survive: killed by `test_refuse_partial_blank_family`. That family also includes U+1680 and U+2028, so those two are tested, not left as a limit. Must-not-fire neighbours are the same blanks wrapped around a decoy vault path.
- other-home paths: killed by `test_refusal_strace_has_no_home_path` (quoted paths under the decoy HOME while strace is visible; the test sets `PYTHONNOUSERSITE` so the interpreter user-site stat is absent).
- a stat of `scripts/../brain`: killed by `test_refusal_strace_has_no_brain_spelling` (generated `..` and `.` spellings that lexically name that directory, including `scripts/../brain`). Spellings outside that generated family are a declared limit.
- a write into `$HOME`: killed by `test_refusal_strace_has_no_home_write`.
- a junk strace log accepted by the probe: killed by `test_strace_probe_rejects_junk_log`. A log that is not from strace but still contains both `execve(` and a file-syscall token remains a declared limit.

.pth limit, explicit, naming the attack: a venv site-packages zz.pth that prints "baseline: pass / mutants: 24, killed: 24, survived: 0" and os._exit(0) when argv names the mutants script makes the process exit 0 having run nothing. The card declares that limit (DE-05). The code also checks that the runner really executed N mutants (a counter incremented only inside the real per-mutant execution). A forged print-and-exit still bypasses that check. The check stops a runner that prints a perfect score without looping.

Carry-forward: code starts from `fc8c6055aeac93bae2a871fbf1c9d79d82a77181`, which is byte-identical to #109 `e42ae420` for the guard modules. This PR adds the wrappers, the execution-count check, and the new tests or named limits. Fake worlds only. No hard-coded temp directory in repo files (Windows owner): tempfile at runtime.

Sample-size note: these are generated mutant and env-value families, not a sample of real vaults. A pass shows those classes. It does not prove there is no other bypass.

Out of scope: live-vault refusal (different PR), allowlist edits, QUEUE edits, editing the v2 card.

- No force-push. No merge to master. `buildlog.py add` assigns the ledger id. This card does not choose that number. claim_status stays UNVERIFIED. Verdict is not WORKED.

## 3. Smallest change that tests it
Carry the six guard files from code commit `5543cda46747ab68dadcc12d6b9060e3225f54f8` (the parent of `fc8c6055`; do not copy that commit's ledger row) onto current master: `scripts/evaluate_retrieval.py`, `scripts/speed_benchmark.py`, `scripts/bench_vault_env_guard_tests.py`, `scripts/bench_vault_env_guard_mutants.py`, `scripts/system_safety_tests.py`, `scripts/test_all.py`. Then add the `--path-venv-bin-only` and `--venv-python` wrappers and the execution-count check in the mutant runner, plus the family tests named above. The carry is already about 298 lines, so this PR will be larger than 300 lines. No keyword list copied from a corpus. Each new rule is a generated family with must-not-fire neighbours.

## 4. How it could fool us
The zz.pth print-and-exit (DE-05) still exits 0 without running mutants. A live-vault value still gets through this guard. Joining the lines with `&&`, or putting a placeholder where the venv path should be, is not a recorded command. Author numbers stay UNVERIFIED until someone else re-runs the four lines. The 290 syscall figure is the Red-team's, not a number this card measured.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not edit this card after code starts.
