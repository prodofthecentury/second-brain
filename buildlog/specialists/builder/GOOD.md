Evidence bar: a challenge to these classes is escalated only with strong evidence (a reproduced measurement, a reproduced benchmark on unseen data, or a deterministic proof). Weak ideas stay notes. See LOOP.md.

# Good Builder patterns

Patterns to copy. Not new gates. A WORKED row below is one the Overseer reproduced; an UNVERIFIED row is cited only for the habit it shows (honest labelling), not as a proven result.

### Search the ledger and the dead-ends first
- What it is: Run `python buildlog/tools/buildlog.py check` and `search`, and read the dead-ends and proven patterns, before writing the card. Obey `do_not_retry_unless`, or say why the "unless" is now met.
- How to spot it: "Prior attempts checked" names the search words, the ledger ids and the DE numbers.
- Example: `buildlog/cards/H-20261209-vault-copy-refusal-family.md` lists hits including L-0034 and closed PR #66, and dead-ends DE-04, DE-17 and DE-18. It says this card is the family test, not a revival of that failed guard.
- Rule: AGENTS-READ-FIRST section 1, steps 1–3; BOTS.md section 2.

### One card, committed alone, before any code
- What it is: One sentence, gates copied and then frozen, the exact command, what the sample can prove, and the kill condition. Commit that file by itself. A new attempt is a new card file.
- How to spot it: The first commit adds only the card, and that blob is unchanged at the head.
- Example: L-0051, PR #26: `8a03f3b` is card `H-20261202-sealed-clone-base-sha` (it does not change PLAN Step 4's gates), `052ca89` is the failing test, `665229f` is the fix. L-0090 committed `H-20261209-vault-copy-family-residuals` alone at `1cf414f`. Card-first is not enough by itself: L-0079 committed the card alone at `60d8f8ff` and still FAILED because the command text was wrong (DE-21, DE-22).
- Rule: PP-06; card template; BOTS.md section 2.

### The smallest change that tests that one idea
- What it is: Only the files the card named. If the write-up no longer fits one page, split before coding.
- How to spot it: The diff is in the range the card wrote down. No drive-by edits to gates, harness, scorer or sealed data.
- Example: L-0051's diff versus its base was +175/−1 in five files, no engine change, Overseer WORKED at `08badffc` (REPRODUCED). L-0090, PR #108, is tests only. When the card itself cites DE-20's about-300-line condition, a +2447-line diff fails the card (L-0093): size the work before writing it.
- Rule: PLAN.md section 2; DE-12; PP-12.

### Measure the final commit, and label your own numbers UNVERIFIED
- What it is: Run the card's command on the head under review. Record command, commit, dataset hash, machine and output file. Leave claim status UNVERIFIED until another bot re-runs it.
- How to spot it: The measured block can be pasted into a shell. REPRODUCED is on a row whose author is someone else.
- Example: L-0062, PR #52: card `H-20261203-q013-smoke-flake` at `6d28713` before the runs; output `buildlog/measurements/smoke-test-flake-2026-12-03.txt`. Zero failures in 80 runs is written as a bound under about 3/80, not as proof of zero (H5). The row stays INCONCLUSIVE / UNVERIFIED pending a second reader (OQ-18, H2).
- Rule: H1; H2; H5.

### Failures first, forecasts labelled, gates on unseen data
- What it is: The first lines say what failed or stopped early. A projection is marked FORECAST and is never a gate. Dev tuning is fine; the gate is sealed or frozen data committed before the freeze.
- How to spot it: Try 1 and try 2 are both described. "156/160" is not offered as a result.
- Example: L-0062 says try 1 stopped at 61 of 80 after a network failure and was not pooled into try 2 (H3). L-0019 is the forecast this avoids: hand-written IR, no parser (DE-11, H4). PLAN.md Step 5 and OQ-12 keep 156 as a FORECAST. A bot-controlled holdout is labelled that way and cannot by itself reach verified (L-0029, DE-10, PP-05).
- Rule: H3; H4; H6; DE-10; DE-11; PP-05.

### "Verified" only for a parse plus an independent checker
- What it is: Verified means a deterministic parse whose certificate an engine-free checker re-checks. Tests passed, model text and memory text stay supported or likely.
- How to spot it: The report says supported where tests passed. No "the model verified this".
- Example: PLAN.md Step 2 caps test-passing code at supported. L-0007 (0 HARD, 132/160 at `80d3172`, both modes, Overseer re-ran) is the measured baseline, and the same ledger points at L-0009: a wrong `is_prime` on that engine still came back verified (DE-06). Decline when unsure (PP-01).
- Rule: R1; DE-06; DE-07; PP-01.

### A generated family, neighbours, both SymPy modes
- What it is: New rules ship with cases generated from the rule's shape, neighbours that must not fire, and a string-for-string compare of SymPy on and SymPy off.
- How to spot it: Fixtures come from the grammar or the path geometry, not from corpus words. The card names both modes.
- Example: L-0090 at `5d9c99ed`: `python -m unittest scripts.measure_laptop_guard_tests.VaultCopyRefusalFamilyTests` was 3 tests OK, exit 0, with SymPy installed, absent and blocked. Overseer and Red-team both re-ran it (REPRODUCED). L-0089 and OQ-31 limit that to code the family actually runs. L-0051's new test fails at `052ca895` and is 3/3 at `665229f`, both SymPy states (PP-12).
- Rule: R5; PP-04; PP-09; PP-12; PP-14.

### A vault copy, and a command anyone can re-run
- What it is: Smoke and laptop work use a copy. The command builds its own PATH, exits 0 only on the exact result, and has been run at that commit. Outside CI, `scripts/test_all.py` needs a real `uv` on PATH.
- How to spot it: Temp fixtures, or `BRAIN_VAULT_DIR` pointed at a copy. No pasted home-directory PATH. A live-vault task stays BLOCKED.
- Example: L-0032, PR #16 at `9714560b` (WORKED): Q-003 is BLOCKED and the body starts "Do not run", after L-0031 FAILED the OPEN wording at `f2019827` (DE-17). L-0051's command is `uv run --frozen python -m unittest ...` in both SymPy states, re-run by the Overseer. DE-21 and DE-22 are the writing rules; PP-13 is the `uv` rule.
- Rule: R2; R3; DE-17; DE-21; DE-22; PP-13.

### Two failed rounds, then a new card
- What it is: Two misses, then FAILED and a different card. Inside those two rounds, a one-line fix with no force-push is a new commit, and the old verdict does not cover it.
- How to spot it: The pull request closes after round 2 and `do_not_retry_unless` names a new card. A delta review names only the new commit.
- Example: L-0072 and L-0073, PRs #66 and #67, FAILED after two rounds; DE-20 says the next try is a new card, one gate chosen up front, no force-push. PP-11: L-0046, PR #27, FAILED at `f686e075` and WORKED at `84be5db6` after a one-line fix, no force-push.
- Rule: PLAN.md section 2; PP-11; DE-20.

### Append the ledger, then hand the pull request on
- What it is: `python buildlog/tools/buildlog.py add`, and commit `entries.jsonl` with `LEDGER.md`. A correction is a new row with `supersedes`. Then stop for Measurer, Red-team, Overseer and Ledger Keeper. The Builder does not merge.
- How to spot it: The pull request adds a ledger line. A later row cites `supersedes` and leaves the old row untouched. The report uses the section 5 format, failures first.
- Example: L-0089 corrects clauses of L-0084 with `Supersedes: L-0084` and does not edit L-0084. L-0090 is the WORKED / REPRODUCED row for PR #108 at `5d9c99ed`, after a Red-team delta GO and an Overseer re-run. L-0074 states the same append-only rule for L-0070 to L-0073.
- Rule: AGENTS-READ-FIRST sections 4 and 5; BOTS.md run order; PP-07.

## Ideas not escalated

Notes only. Evidence is weak. Not a change to the classes above.

1. A CI job that rejects a branch whose first commit is not the card. PP-06 already requires the order. OQ-10 has not measured the effect on reject rounds. General practice, not yet tested here.
2. The Builder running the measure command twice before pushing, matching the Measurer's two-run rule (BOTS.md section 4). No reproduced drop in false claims from that local habit.
3. A script that runs `buildlog.py search` from the card's words and refuses an empty "Prior attempts" section. The sealed-clone card and the vault-copy card already paste the search by hand. No ledger comparison of missed dead-ends.
