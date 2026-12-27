Evidence bar: a challenge to these classes is escalated only with strong evidence (a reproduced measurement, a reproduced benchmark on unseen data, or a deterministic proof). Weak ideas stay notes. See LOOP.md.

# Bad Builder patterns

Patterns to recognise in a Builder pull request. Not new gates. Where a count below comes from a ledger row whose claim status is UNVERIFIED, it is quoted as recorded there, not as a fresh measurement.

### Code before the card, or gates changed after code starts
- What it is: Code lands before a one-page card is committed, or the card's gates are rewritten once coding has begun.
- How to spot it: The first commit touches `scripts/` or CI, with no earlier card-only commit. Or a later commit edits the card's gate section.
- Example: L-0072 and L-0073 (PRs #66 and #67). Round 2 narrowed the realpath gate to a lexical check after code had started (+14/−29 on the card). DE-20. Both rows are UNVERIFIED: the Overseer re-ran no command.
- Rule: PP-06; card template section 2; DE-20.

### Several ideas, or a diff past the size the card promised
- What it is: One pull request holds unrelated fixes, or grows far past the size that card named.
- How to spot it: One hypothesis sentence, then a diff many times the card's line budget, or a spec that gets longer every review.
- Example: L-0017: six distiller-spec reviews, all rejected, about 48 KB growing to about 246 KB (DE-12). L-0093 (PR #131 at `224b3eb9`, REPRODUCED): card alone at `77a5fec`, then +2447/−1 in eight files, past the about-300-line condition that card cited. A fix round could not cure it. The ledger row was measured on `e2d83644`, not the reviewed head.
- Rule: PLAN.md section 2; DE-12; DE-20; H1.

### A third fix round, or a narrow patch with no family
- What it is: After two failed rounds the same card is patched again, or each patch is tried only on the one case that just failed.
- How to spot it: "Round 3" on the same card file. A one-off branch with no generated neighbours.
- Example: L-0006, PR #9, four shas (`8ff980d`, `dda1ba9`, `fb258ec`, `c11ebab`): each narrow rule reopened a neighbouring hijack (DE-04). L-0034 records a line the Builder reported, which the Ledger Keeper did not independently check: a 3rd fail on PR #14 with both fix rounds used.
- Rule: PLAN.md section 2; card template section 5; DE-04.

### Gates, harness, pin or sealed data beside the engine change
- What it is: The same pull request edits reasoning or memory code and also edits exit criteria, frozen ids, the harness, the scorer, the pin, or sealed data.
- How to spot it: `PLAN.md` gate numbers, `PINNED_HARNESS_SHA`, or a held-out file move in the same diff as the engine.
- Example: L-0048, moving `PINNED_HARNESS_SHA` from `ea4f2628` to `4cee1449`, FAILED (DE-19). The later fix (L-0051) is a separate card, not a pin move inside an engine bet.
- Rule: BOTS.md section 2; AGENTS-READ-FIRST section 6; DE-19.

### A number with no command, commit and output file
- What it is: A metric the author did not measure on the final commit, or the author marks their own run REPRODUCED or the pull request WORKED.
- How to spot it: No command, no output path, or the measured commit is older than the head. `claim_status: REPRODUCED` on the author's own row.
- Example: L-0004, PR #9 at `02853e3`: "hijack fires on none" was false when the Overseer re-ran it. L-0011, PR #10 at `2157660`: the author said green with 0 HARD; gates EXIT 1 after a README edit. L-0013, same PR at `b875699`: required changes 1–4, 6 and 7 were skipped.
- Rule: H1; H2; H3; L-0013.

### A forecast, a small sample, or the Builder's own data used as the gate
- What it is: A hand-written example is reported as recall. Zero errors on a short list is sold as a tight rate. The gate is scored on text the Builder wrote and can see.
- How to spot it: "Should reach 156/160" with no parser run. A held-out file committed after the freeze, or sitting in the public repo.
- Example: L-0019: `ir_proto.py` scored hand-written IR; there was no parser, so 156/160 was a projection (DE-11, H4). L-0018: blind-2 was committed four minutes after `FROZEN-v2.4` (H6). L-0010: the held-out set was plaintext, written by the agents tuning the engine (DE-10). L-0080, PR #122: a bound on 200 swaps did not hold for a later swap that wrote the fake live vault (H5).
- Rule: H4; H5; H6; DE-10; DE-11; PP-05.

### "Verified" on tests or on the model
- What it is: Code that passes the tests it was given, or the 3B model's own judgement, is labelled verified.
- How to spot it: `verified=True` or confidence 1.0 on generated code. A self-check with no outside checker.
- Example: L-0009, PR #9 at `80d3172`: `is_prime = lambda n: True` with `assert is_prime(2)` came back verified, confidence 1.0 (DE-06). L-0020: hermes3 contradiction judging was 9/20, and 9 of 11 flagged contradictions were false (DE-07).
- Rule: R1; DE-06; DE-07.

### Keyword lists and one-item rules
- What it is: A blocklist or a copied sentence makes one known item pass, with no generated family and no must-not-fire neighbours.
- How to spot it: New branches on words taken from the failing question.
- Example: L-0001, PR #9 at `02853e3`: a blocklist on half/eats/sells/divided/splits. The exact sentence was fixed; 14 of 26 rewordings were still wrong and marked verified (DE-01). L-0002: an intent word plus a digit fired the calculator on 29 of 30 ordinary questions (DE-02).
- Rule: R5; DE-01; DE-02; DE-04; PP-04.

### Live vault, force-push, merge, secrets, or a rewritten ledger row
- What it is: Work runs against the real vault, history is force-pushed, the Builder merges, a secret is committed, or a ledger row is edited instead of appended.
- How to spot it: An OPEN task whose command has no vault-copy argument. `git push --force`. A diff that rewrites the middle of `entries.jsonl`.
- Example: L-0031, PR #16 at `f2019827`: Q-003 left OPEN would use the default vault via `vault-path.txt` (DE-17, R2). L-0073 records, as Builder-reported, that PR #67 was force-pushed with `--force-with-lease` (that row is UNVERIFIED). L-0074: do not edit L-0070 to L-0073; corrections are new rows with `supersedes`.
- Rule: R2; R3; AGENTS-READ-FIRST sections 4 and 6; DE-17.

### A recorded command that cannot be re-run as written
- What it is: The measure line expects a failing exit, pastes one computer's PATH, names a test that never ran at that commit, or calls a rule proven when nothing calls it.
- How to spot it: "Expect rc 1". A PATH full of one home directory. "Closed" or "proven" with no test name.
- Example: L-0079, PR #115 at `fc8c6055`: the card was committed alone (`60d8f8ff`) and still FAILED. Line B said "Expect rc 1", and three lines hard-coded the author's PATH (DE-21, DE-22). L-0080, PR #122 at `2c2a7af3` (six files, +1404/−0): the new tests were in neither `test_all` nor CI (DE-23), and the card called a rule proven though no run path called the guard (DE-24).
- Rule: DE-21; DE-22; DE-23; DE-24; H1.

## Ideas not escalated

Notes only. Evidence is weak. Not a change to the classes above.

1. A CI check that the first commit adds only `buildlog/cards/`. Good pull requests already do this by hand. OQ-10 has not counted whether that cuts reject rounds. General practice, not yet tested here as an enforced check.
2. A warning when the diff is far over the card's own line budget. Large failed diffs (L-0017, L-0080, L-0093) also failed for other reasons. No measured false-alarm rate.
3. Requiring `buildlog.py search` output pasted into the card before every push. The template already asks. No reproduced comparison of review rounds.
