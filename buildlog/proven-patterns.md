# Proven patterns (use these by default)

Only patterns with a WORKED, reproduced ledger entry, or a rule the Overseer has adopted after repeated failures, go here. Where the evidence is thin, it says so.

| id | Pattern | Evidence | Strength |
|---|---|---|---|
| PP-01 | **Decline by default.** When unsure, abstain instead of guessing. 0 HARD at 82.5% recall beats more recall with wrong "verified" answers. | L-0007: 80d3172 0 HARD, 132/160 in both modes | Strong (harness-measured) |
| PP-02 | **Whole-parse routing.** A tool fires only when the WHOLE question (minus one fixed compute prefix) parses into its grammar; anything extra means decline. | L-0005: pens 0/26 wrong, old hijacks 0/60 | Strong |
| PP-03 | **Copy-only memory claims.** A stored fact is a verbatim span from the note, chosen by index. The 3B only ranks, titles and flags. | L-0015: H-25 28/28 by byte equality | Medium (prototype; span selection still open) |
| PP-04 | **Generated family tests** for every rule, including must-not-fire neighbours, run in both SymPy modes | Inverse of L-0006; required by every Overseer review since d04b7fa | Adopted rule |
| PP-05 | **Owner-sealed held-out data for gates**, committed (hashed) before the code freeze | L-0010, L-0018 (the commit-after-freeze slip voided a would-be pass) | Adopted rule. 2 Dec 2026: owner delegated these to bots (L-0029); holdout results now labelled bot-controlled holdout |
| PP-06 | **One-page hypothesis card, gates fixed before code, max 2 fix rounds** | Inverse of L-0006, L-0013, L-0017 | Adopted rule (untested as a process; measure it, see OQ-10) |
| PP-07 | **Independent reproduction of every claim** by a different bot | L-0004, L-0011: author claims were false; Overseer re-runs caught them | Strong |
| PP-08 | **Attack the harness with variants** (decline-everything, write-into-scorer, missing rows, stdout injection) before trusting it | L-0012: variants_summary.txt caught 5+ bypasses | Strong |
| PP-09 | **Run in both SymPy modes** (natural and forced off) and compare outputs string-for-string | Every PR #9 review from 8ff980d on | Strong |
| PP-10 | **Fail closed.** Any safety step that errors stops execution and returns an error. | L-0008 (the opposite failed); PR #11 pending | Adopted rule; fix not yet reproduced |
| PP-11 | **Delta re-review at the exact sha after a narrow fix.** A head with one red gate gets a one-line or one-file fix without a force-push, then a delta review of that new sha, with CI and merge-tree re-checked. A verdict covers one sha only. | L-0042 (PR #19, one BOTS.md line), L-0046 (PR #27: FAILED at f686e075, WORKED at 84be5db6 after a one-line fix), L-0043 (PR #20), L-0045 (PR #24); all WORKED / REPRODUCED | Medium (four Overseer-reproduced cases on docs PRs; no code PR yet) |
| PP-12 | **Write the failing test first, then resolve the base ref to a commit sha before a sealed clone.** Prove the bug on a test-only commit, then show the fix in a CI-shaped detached clone and in both SymPy modes. | L-0051 (PR #26: SealedCloneBaseRefTests fails at 052ca895, 3/3 at 665229f; 0 HARD, 132/160); fixes the failure recorded in L-0048 | Medium (one case) |
