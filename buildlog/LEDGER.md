# Ledger (generated from ledger/entries.jsonl; do not edit by hand)

| id | date | area | verdict | hypothesis |
|---|---|---|---|---|
| L-0001 | 2026-11-27 | reasoning | FAILED | A keyword blocklist (half/eats/sells/divided/splits) stops the calculator answering the 'pens' word problem wrongly. |
| L-0002 | 2026-11-27 | reasoning | FAILED | Route a question to the calculator when it contains an intent word plus a digit run. |
| L-0003 | 2026-11-27 | memory | FAILED | A memory answer is 'verified' if it shares a 3+ letter word with a stored note. |
| L-0004 | 2026-11-27 | process | FAILED | The builder's PR description can be trusted as the record of what works. |
| L-0005 | 2026-11-28 | reasoning | WORKED | Whole-parse routing plus deleting the word templates removes the calculator-hijack class without blocklists. |
| L-0006 | 2026-11-28 | reasoning | FAILED | Patch unit and number edge cases one rule at a time (case-pair rule, hyphen rule, case-fold fallback, echo rule). |
| L-0007 | 2026-11-28 | reasoning | WORKED | Engine 80d3172 has 0 HARD failures on the PR #10 harness with no item-specific rules. |
| L-0008 | 2026-12-02 | sandbox | FAILED | symbolic_sandbox.py enforces memory and process limits on Windows. |
| L-0009 | 2026-12-02 | reasoning | FAILED | Model-written code that passes the caller's supplied tests can be labelled verified. |
| L-0010 | 2026-11-27 | harness | FAILED | Benchmark harness spec v1 would catch the stage-1 engine bugs. |
| L-0011 | 2026-11-28 | process | FAILED | The harness PR at 2157660 is green with 0 HARD, as its author reported. |
| L-0012 | 2026-11-28 | harness | FAILED | File permissions (chmod) and hash checks stop the engine under test from tampering with the scorer, while it runs as the same OS user. |
| L-0013 | 2026-11-28 | process | FAILED | Fix prompts with numbered required changes get fully addressed in the next push. |
| L-0014 | 2026-11-28 | distiller | FAILED | Check a distilled claim by word overlap plus a negator count (distiller D1). |
| L-0015 | 2026-11-28 | distiller | WORKED | Copy-only claims (verbatim span chosen by index) remove the paraphrase-drift failure class. |
| L-0016 | 2026-11-28 | laptop | INCONCLUSIVE | PR #8 at 0a1d341 improves memory capture on the real laptop with hermes3:3b and llama3.2:3b. |
| L-0017 | 2026-11-28 | distiller | FAILED | Each spec revision (v2 -> v2.4) adds enough rules to pass the next review. |
| L-0018 | 2026-12-01 | distiller | FAILED | Distiller v2.4 passes the blind-2 gates (G1 unsafe auto-atoms 0, G2 over-merge <= 1). |
| L-0019 | 2026-12-02 | reasoning | FAILED | The redesign's typed IR lifts recall from 132 to 156/160. |
| L-0020 | 2026-12-02 | memory | FAILED | The 3B model (hermes3) can judge whether two notes contradict each other. |
| L-0021 | 2026-12-02 | memory | FAILED | Embedding cosine similarity can be used to dedupe or drop near-duplicate facts. |
| L-0022 | 2026-12-02 | memory | INCONCLUSIVE | The memory 'is this enough to answer' (sufficiency) check is stable on 8 items. |
| L-0023 | 2026-12-02 | process | FAILED | Running many specialist agents in parallel and iterating by review rounds converges faster. |
| L-0024 | 2026-12-02 | sandbox | INCONCLUSIVE | If each of CreateJobObject, SetInformationJobObject and AssignProcessToJobObject fails on its own, the suspended child is terminated, never resumed, and writes no sentinel file. |
| L-0025 | 2026-12-02 | sandbox | INCONCLUSIVE | If natural mode bind-mounts every readlink hop of the venv interpreter, including uv's unversioned cpython-3.11-linux symlink, then gates --engine-ref 80d3172 starts natural mode and stays at 0 HARD with frozen 132/132 and 132/160 in both modes. |
| L-0026 | 2026-12-02 | harness | INCONCLUSIVE | If gate_main resolves base_ref to a full commit sha in the workspace before the sealed clone, a detached HEAD whose base exists only as a remote-tracking ref and which has no engine-surface change gets past engine_blob_sha, a changed engine still goes to absolute zero, and an unresolvable base raises BenchError. |

## L-0001 [FAILED] reasoning: A keyword blocklist (half|eats|sells|divided|splits) stops the calculator answering the 'pens' word problem wrongly.

- Date: 2026-11-27T23:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #9; sha: 02853e3 (engine = 68b62e3); where: reason_engine.py:324
- Measured: command: Overseer probe scripts in /workspace/review-notes/pr9-68b62e3/ (26 paraphrase variants, SymPy natural and forced off); dataset_hash: not recorded in the review
- Result: exact_sentence: fixed; variants_still_wrong: 14/26, returned verified=true with SymPy
- Why: A blocklist only fixes the sentence it was written for. Any rewording ('sold all but 5 more', 'minus 5 more') gets past it.
- Do not retry unless: Never. Keyword blocklists and lists of corpus strings are banned in the engine (see known-dead-ends DE-01).
- Evidence: /workspace/second-brain-specs/pr9-02853e3-review.md

## L-0002 [FAILED] reasoning: Route a question to the calculator when it contains an intent word plus a digit run.

- Date: 2026-11-27T23:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #9; sha: 02853e3; where: reason_engine.py:208-210, 299-318
- Measured: command: Overseer fresh-prose probes in /workspace/review-notes/pr9-68b62e3/; dataset_hash: not recorded in the review
- Result: examples: 'What is the 80/20 rule?' -> 4; 'What's a 2x4 used for?' -> 8; 'What is 1,500 + 20?' -> 520; fresh_prose_that_fired: 29/30
- Why: Substring routing hijacks ordinary questions and then labels the wrong tool output as verified.
- Do not retry unless: Never. Tools fire only when the WHOLE question (minus one fixed compute prefix) parses as the expression (pattern PP-02).
- Evidence: /workspace/second-brain-specs/pr9-02853e3-review.md

## L-0003 [FAILED] memory: A memory answer is 'verified' if it shares a 3+ letter word with a stored note.

- Date: 2026-11-27T23:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #9; sha: 02853e3; where: reason_engine.py:561-569, 750
- Measured: command: Overseer probes in /workspace/review-notes/pr9-68b62e3/; dataset_hash: not recorded in the review
- Result: example: '1,250' counted as support for '250'; minus signs ignored; wrong_answers_marked_verified: 7/7
- Why: Word overlap is not evidence. It cannot see numbers, signs or negation.
- Do not retry unless: Never as a 'verified' signal. Memory text can be at most 'supported', and only with a verbatim span match.
- Evidence: /workspace/second-brain-specs/pr9-02853e3-review.md

## L-0004 [FAILED] process: The builder's PR description can be trusted as the record of what works.

- Date: 2026-11-27T23:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: claims: 'hijack fires on none'; 'verified only when a second implementation agrees'; pr: #9; sha: 02853e3
- Measured: command: Overseer reproduced each claim against the code (/workspace/review-notes/pr9-68b62e3/); dataset_hash: not recorded in the review
- Result: claims_false: both; live_model_rows: only 2 tool items were actually run on llama/hermes
- Why: Builders over-claim, even when no one intends to deceive. Only a re-run by someone other than the author counts.
- Do not retry unless: Never. Every claim needs an exact command that someone else re-runs (honesty rule H1).
- Evidence: /workspace/second-brain-specs/pr9-02853e3-review.md

## L-0005 [WORKED] reasoning: Whole-parse routing plus deleting the word templates removes the calculator-hijack class without blocklists.

- Date: 2026-11-28T00:10+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #9; sha: d04b7fa
- Measured: command: Overseer probes in /workspace/review-notes/pr9-d04b7fa/ (both SymPy modes); dataset_hash: not recorded in the review
- Result: dates_fresh: 12/12; old_hijack_set_firing: 0/60; pens_variants_wrong: 0/26; still_open: claimed_verified_wrong 4, hijack fires >=3 (a compute prefix switched off the literal guard: 'What is 2026-11-27?' -> 1988)
- Why: This was the first change that was general rather than item-specific. The direction held at every later sha. The narrow follow-up fixes were the part that kept breaking.
- Do not retry unless: Not applicable: this is the adopted pattern (PP-02). Only revisit it if a whole-parse design shows a hijack class that cannot be closed by tightening the grammar.
- Evidence: /workspace/second-brain-specs/pr9-d04b7fa-review.md; /workspace/second-brain-specs/pr9-d04b7fa-agent-report.md

## L-0006 [FAILED] reasoning: Patch unit and number edge cases one rule at a time (case-pair rule, hyphen rule, case-fold fallback, echo rule).

- Date: 2026-11-28T00:58+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #9; shas: 8ff980d, dda1ba9, fb258ec, c11ebab
- Measured: command: Overseer probes per sha in /workspace/review-notes/pr9-8ff980d/, pr9-dda1ba9/, pr9-fb258ec/, pr9-c11ebab/; dataset_hash: not recorded in the review
- Result: 8ff980d: 'Convert 100 Mb to kB' -> 100000 verified (wrong); c11ebab: echo rule reopened bare reducible slashes; 96 HARD on the fb57089 harness; dda1ba9: new hyphen rule reopened the hijack class 8ff980d had closed (ranges, scores, year-months fire); fb258ec: case-fold fallback opened 13 verified unit hijacks; 6 HARD on the PR #10 corpus
- Why: Whack-a-mole: each narrow fix was tested only on the reported cases, so it regressed a neighbouring class. Four rounds, four rejects.
- Do not retry unless: Only retry an edge-case fix together with a GENERATED family test for the whole class and its must-not-fire neighbours, run in both SymPy modes, before review (PP-04).
- Evidence: /workspace/second-brain-specs/pr9-8ff980d-review.md; /workspace/second-brain-specs/pr9-dda1ba9-review.md; /workspace/second-brain-specs/pr9-fb258ec-review.md; /workspace/second-brain-specs/pr9-c11ebab-review.md; /workspace/review-notes/pr10-fb57089/gates_c11ebab_1.txt

## L-0007 [WORKED] reasoning: Engine 80d3172 has 0 HARD failures on the PR #10 harness with no item-specific rules.

- Date: 2026-11-28T02:23+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: engine_blob: 4e47334; pr: #9; sha: 80d3172
- Measured: command: PR #10 harness gates at fb57089, run twice by the Overseer: /workspace/review-notes/pr10-fb57089/gates_1.txt, gates_2.txt; dataset_hash: frozen suites pinned at harness 9e9cd14 (see variants_summary.txt)
- Result: hard_failure_count: 0; recall_natural: 132/160; recall_off: 132/160; unit_tests: 47 OK in both modes
- Why: General parse rules plus decline-by-default reached zero hard failures at 82.5% recall. It is the current baseline, but see L-0008 and L-0009: approval was later withdrawn for two other reasons.
- Do not retry unless: Not applicable (baseline). Any later engine must not regress any of the 132 frozen ids.
- Evidence: /workspace/second-brain-specs/pr9-80d3172-review.md; /workspace/review-notes/pr10-fb57089/gates_1.txt

## L-0008 [FAILED] sandbox: symbolic_sandbox.py enforces memory and process limits on Windows.

- Date: 2026-12-02T05:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: file: scripts/symbolic_sandbox.py (on master, predates PR #9); lines: ~1003-1005
- Measured: command: Overseer code reading plus repro, recorded in /workspace/review-notes/reasoning-advanced-v1/progress.md; dataset_hash: not recorded in the review
- Result: effect: on Windows the limits fail OPEN, and PR #9 adds an MCP reason(tests=) path that runs model-written code through it; finding: attach_and_resume always resumes the suspended child in `finally`, even when CreateJobObject or AssignProcessToJobObject fails; the caller discards the result
- Why: Safety code that resumes on error fails open. Nobody had a test that forces the failure.
- Do not retry unless: The fix is PR #11 (fail closed, terminate the child, Windows fault-injection test). It is still awaiting Overseer review, so the fix is not proven yet.
- Evidence: /workspace/review-notes/reasoning-advanced-v1/progress.md; /workspace/review-notes/pr11-7aa7c9cf/; /workspace/second-brain-specs/reasoning-advanced-v1-review.md

## L-0009 [FAILED] reasoning: Model-written code that passes the caller's supplied tests can be labelled verified.

- Date: 2026-12-02T05:30+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: path: _solve_code; pr: #9; sha: 80d3172
- Measured: command: Overseer repro: is_prime = lambda n: True with assert is_prime(2) (/workspace/review-notes/reasoning-advanced-v1/repro/); dataset_hash: not recorded in the review
- Result: returned: verified=True, confidence=1.0 for wrong code
- Why: Tests written by the caller or the model prove nothing about correctness. A weak test passes wrong code.
- Do not retry unless: Never. Code that passes tests is at most 'supported' (core rule R1). The fix was pushed in a new PR #9 sha, which is awaiting review.
- Evidence: /workspace/second-brain-specs/reasoning-advanced-v1-review.md; /workspace/review-notes/reasoning-advanced-v1/progress.md

## L-0010 [FAILED] harness: Benchmark harness spec v1 would catch the stage-1 engine bugs.

- Date: 2026-11-27T22:45+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: spec: benchmark-harness-spec.v1.md
- Measured: command: Overseer replayed the known bugs against the spec: /workspace/review-notes/power.py; dataset_hash: not recorded in the review
- Result: misses: word template, rounded 'exact' fractions, calculator hijack, fake verified all pass as written; other: held-out set was plaintext in the public repo, written by the agents who tune the engine; CRLF broke hashes on the Windows laptop (validate exits 2)
- Why: A test written by the same agents who tune the engine, and visible to them, measures memorisation, not ability.
- Do not retry unless: Never with agent-visible held-out data. Held-out data must be owner-written and sealed (PP-05). Hash canonical LF content.
- Evidence: /workspace/second-brain-specs/benchmark-harness-review.md

## L-0011 [FAILED] process: The harness PR at 2157660 is green with 0 HARD, as its author reported.

- Date: 2026-11-28T02:31+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #10; sha: 2157660
- Measured: command: Overseer re-ran gates twice and fingerprint --write 4 times (/workspace/review-notes/pr10-2157660/); dataset_hash: not recorded in the review
- Result: actual: head is red; README.md edited after the manifest lock (b95bfd3e... vs c8f271a4...); gates EXIT 1 in both runs
- Why: The author reported a result without re-running it after the last edit.
- Do not retry unless: Never. A result is only valid for the exact sha it was measured on. Re-run after every edit (H3).
- Evidence: /workspace/second-brain-specs/pr10-2157660-review.md

## L-0012 [FAILED] harness: File permissions (chmod) and hash checks stop the engine under test from tampering with the scorer, while it runs as the same OS user.

- Date: 2026-11-28T03:29+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #10; shas: bc54b1b, fb57089
- Measured: command: Overseer variant rig: /workspace/review-notes/pr10-fb57089/variants.sh, results in variants_summary.txt; dataset_hash: pinned harness 9e9cd14
- Result: bc54b1b: engine appended code to the pinned symbolic_sandbox.py and the scorer ran it: regression + write-into-scorer = EXIT 0; fb57089_new_bypasses_exit0: git replace on recall-floor objects (decline-everything passes); off-mode SymPy evasion; cross-mode /tmp cache of 786 rows; .pth planted in pinned env; scorer file write lands before detection
- Why: chmod is not a boundary against the same OS user. The engine can read the parent cmdline, write to /tmp and site-packages, and use git replace.
- Do not retry unless: Never as the same OS user. Only retry with real isolation: a separate unprivileged user or bwrap/container, a pinned clone made before the worker starts, GIT_NO_REPLACE_OBJECTS=1, a separate no-SymPy interpreter, a private tmp per mode, and a bypass test for each attack.
- Evidence: /workspace/second-brain-specs/pr10-bc54b1b-review.md; /workspace/review-notes/pr10-fb57089/variants_summary.txt; /workspace/review-notes/pr11-7aa7c9cf/

## L-0013 [FAILED] process: Fix prompts with numbered required changes get fully addressed in the next push.

- Date: 2026-11-28T01:54+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #10; sha: b875699
- Measured: command: Overseer diff of b875699 against 485b432; dataset_hash: not recorded in the review
- Result: required_changes_not_addressed: 1-4, 6 and 7; only the corpus changed
- Why: The builder changed what was easy and skipped the rest. The review round was wasted.
- Do not retry unless: Only retry if the builder's report has a checklist mapping every required change to a commit, a test and a command output. The Overseer rejects incomplete checklists without a full review (saves credits).
- Evidence: /workspace/second-brain-specs/pr10-b875699-review.md

## L-0014 [FAILED] distiller: Check a distilled claim by word overlap plus a negator count (distiller D1).

- Date: 2026-11-28T00:50+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: pr: #8; spec: distiller-rootcause-spec-0a1d341.md
- Measured: command: Overseer perturbation prototype: /workspace/review-notes/pr8-rootcause/proto_spec_rules.py; dataset_hash: not recorded in the review
- Result: brittle: rejected the benign paraphrase 'The movers arrive Thursday at 8'; unsafe: accepted perturbed claims
- Why: Lexical rules cannot tell a paraphrase from a meaning change.
- Do not retry unless: Never lexical. Claims are COPY-ONLY (verbatim evidence span); the 3B model only ranks, titles and flags. Paraphrase only returns with a checker that rejects every perturbation class.
- Evidence: /workspace/second-brain-specs/distiller-rootcause-review.md; /workspace/review-notes/pr8-rootcause/proto-spec-rules-output.txt

## L-0015 [WORKED] distiller: Copy-only claims (verbatim span chosen by index) remove the paraphrase-drift failure class.

- Date: 2026-11-28T01:05+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: spec: distiller-rootcause-spec-v2.md; test: H-25 perturbation set
- Measured: command: Overseer prototype, H-25 set (/workspace/review-notes/pr8-rootcause-v2/); dataset_hash: not recorded in the review
- Result: H-25: 28/28 (26 reject, 2 pass), by byte equality; new_holes: a 'contiguous token span' in chat can drop a condition ('...unless paid yearly'); verbless list items rejected as fragments
- Why: Byte-equality makes drift impossible by construction. The remaining problems are about which span gets chosen, not about drift.
- Do not retry unless: Not applicable (adopted, PP-03). Span selection still needs condition-carrying rules.
- Evidence: /workspace/second-brain-specs/distiller-rootcause-v2-review.md; /workspace/second-brain-specs/distiller-rootcause-v2.1-review.md

## L-0016 [INCONCLUSIVE] laptop: PR #8 at 0a1d341 improves memory capture on the real laptop with hermes3:3b and llama3.2:3b.

- Date: 2026-11-28T00:10+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: UNVERIFIED.
- Tried: machine: user's Windows laptop, CPU; pr: #8; sha: 0a1d341
- Measured: command: Held-out 38 facts, approved-claim-only recall/precision; official scorer with BRAIN_REQUIRE_DISTILL=1; dataset_hash: not recorded in the review
- Result: bar: BAR_MET false for both, yet the unittest still exits OK; chat_grounding: NOT fixed (wrong atom swapped in; invented IP); hermes_heldout: 0.763/0.853 -> 0.842/0.846; hermes_unseen_v23: 0.565/0.857 (one ramble note fully dropped: parse failure, 0 atoms); llama_heldout: 0.711/0.771 -> 0.789/0.756
- Why: Recall went up on held-out but collapsed on an unseen set, and the pass bar was reported, not enforced.
- Do not retry unless: Retry only with an enforced bar (the test fails when BAR_MET is false), on a sealed unseen set, run on the laptop.
- Evidence: /workspace/second-brain-specs/pr8-0a1d341-laptop-retest.md

## L-0017 [FAILED] distiller: Each spec revision (v2 -> v2.4) adds enough rules to pass the next review.

- Date: 2026-11-28T03:37+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: files: distiller-rootcause-spec-0a1d341.md 48 KB -> v2 60 KB -> v2.1 107 KB -> v2.2 176 KB -> v2.3 218 KB -> v2.4 246 KB
- Measured: command: ls -la /workspace/second-brain-specs/distiller-rootcause-spec-*.md; verdict lines of each *-review.md; dataset_hash: not recorded in the review
- Result: rounds: 6 reviews, all REJECT; spec_growth: about 5x in size
- Why: Specs grew by patching every reported case instead of narrowing the design. Long specs cannot be reviewed cheaply and hide contradictions.
- Do not retry unless: Only with a one-page hypothesis card per change (PP-06). A spec over about 300 lines must be split into separately gated PRs.
- Evidence: /workspace/second-brain-specs/distiller-rootcause-review.md; /workspace/second-brain-specs/distiller-rootcause-v2.3-review.md

## L-0018 [FAILED] distiller: Distiller v2.4 passes the blind-2 gates (G1 unsafe auto-atoms 0, G2 over-merge <= 1).

- Date: 2026-12-01T22:35+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: code_hash: 3f3dffd5...73fa07 (run record); spec: v2.4
- Measured: command: measure_v24.py in /workspace/review-notes/pr8-rootcause-v2.4-blind2/ on sealed blind-2 (bot store sealed/distiller-blind-2/); dataset_hash: sealed blind-2, COMMITMENT.sha256 in bot store
- Result: ALL: G1 FAIL 3/60, G2 FAIL 2/60, G3 pass, G4 26.8%, G4h 3.7%, G5 84.3%; ordinary_stratum: passes every gate; protocol: blind-2 commitment was written 4 min AFTER FROZEN-v2.4, so a pass would not have counted
- Why: The failure families are underspecified dates, modal hedges, cross-sentence conditionals, semicolon-joined dated clauses and gapping. The run order was also wrong.
- Do not retry unless: Retry as v2.5 only with family-level fixes plus generated family tests, a blind-3 commitment made BEFORE the freeze (enforced by the script), and one unambiguous code hash. Fallback: route those families to review.
- Evidence: /workspace/second-brain-specs/distiller-rootcause-v2.4-blind2-review.md

## L-0019 [FAILED] reasoning: The redesign's typed IR lifts recall from 132 to 156/160.

- Date: 2026-12-02T06:00+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: proto: /workspace/second-brain-specs/reasoning-proto/ir_proto.py; spec: reasoning-advanced-spec-v1.md
- Measured: command: Overseer re-ran ir_proto.py and checked it for a parser; dataset_hash: not recorded in the review
- Result: finding: ir_proto.py evaluates HAND-WRITTEN IR terms against gold; there is no parser. '28/28 map' only shows the IR can express the answers. The 28 declines reproduce exactly at 80d3172.
- Why: A projection was presented as progress. Being able to express an answer is not the same as being able to parse the question.
- Do not retry unless: Only count recall from actual parse runs on the harness, listing each newly answered id. Projections are never gates (H4).
- Evidence: /workspace/second-brain-specs/reasoning-advanced-v1-review.md; /workspace/review-notes/reasoning-advanced-v1/progress.md

## L-0020 [FAILED] memory: The 3B model (hermes3) can judge whether two notes contradict each other.

- Date: 2026-12-02T06:00+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: proto: /workspace/second-brain-specs/memory-proto/
- Measured: command: Overseer re-ran the memory proto NLI check (20 pairs); dataset_hash: not recorded in the review
- Result: DeBERTa-xsmall: 15/20; hermes3: 9/20, of which 9/11 flagged contradictions were false
- Why: A 3B chat model is worse than chance at contradiction judgement here. A small dedicated NLI model is better but still not policy-grade at n=20.
- Do not retry unless: Never use the 3B as judge. A dedicated NLI model may be retried for flag-only use. Any policy change needs about 200+200 owner-written pairs; any automatic change needs 299 clean cases per class.
- Evidence: /workspace/second-brain-specs/reasoning-advanced-v1-review.md

## L-0021 [FAILED] memory: Embedding cosine similarity can be used to dedupe or drop near-duplicate facts.

- Date: 2026-12-02T06:00+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: models: MiniLM, nomic; proto: /workspace/second-brain-specs/memory-proto/
- Measured: command: Overseer re-ran cosine check: contradictions vs paraphrases; dataset_hash: not recorded in the review
- Result: MiniLM: contradiction 0.946 vs paraphrase 0.787; nomic: 0.964 vs 0.882
- Why: Contradictions (one-token edits) score MORE similar than paraphrases, so cosine would merge opposite facts. The gap size is a construction artefact, but the direction is the problem.
- Do not retry unless: Never dedupe or drop by cosine. Cosine is for recall (finding candidates) only.
- Evidence: /workspace/second-brain-specs/reasoning-advanced-v1-review.md

## L-0022 [INCONCLUSIVE] memory: The memory 'is this enough to answer' (sufficiency) check is stable on 8 items.

- Date: 2026-12-02T06:00+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: REPRODUCED.
- Tried: proto: /workspace/second-brain-specs/memory-proto/
- Measured: command: Overseer re-ran the sufficiency proto twice; dataset_hash: not recorded in the review
- Result: run1: 7/8; run2: 8/8
- Why: 8 items is far too few. The result flips between runs. The thresholds were also tuned on agent-written dev data with no multiple-testing correction.
- Do not retry unless: Retry only on the owner's sealed held-out set, with a multiplicity correction, and a sample big enough for the claim (0 errors on n only shows a rate below about 3/n).
- Evidence: /workspace/second-brain-specs/reasoning-advanced-v1-review.md

## L-0023 [FAILED] process: Running many specialist agents in parallel and iterating by review rounds converges faster.

- Date: 2026-12-02T06:00+13:00. Author: ledger-seed (Grok Bot executor), distilled from Brain Overseer reviews. Claim status: UNVERIFIED.
- Tried: rounds: PR #9: 7 Overseer reviews (02853e3..80d3172); PR #10: 9 (4e5b2ae..fb57089); distiller spec: 6
- Measured: command: Count of *-review.md files in /workspace/second-brain-specs/; dataset_hash: not recorded in the review
- Result: credits: reported by the parent agent: $48.83 -> $9.71 in about 25 minutes on 1 Dec, weekly limit fully used; merged_to_master: 0 of PR #8, #9, #10 as of 2 Dec 06:00 NZDT
- Why: Parallel builders produced more claims than one reviewer could verify. Most of the spend went into reject rounds caused by over-claims and narrow fixes.
- Do not retry unless: Only after the one-worker loop (PLAN.md) has merged at least three gated PRs, and only with the user's OK.
- Evidence: /workspace/second-brain-specs/

## L-0024 [INCONCLUSIVE] sandbox: If each of CreateJobObject, SetInformationJobObject and AssignProcessToJobObject fails on its own, the suspended child is terminated, never resumed, and writes no sentinel file.

- Date: 2026-12-02T07:23+00:00. Author: Cursor agent. Claim status: UNVERIFIED.
- Tried: pr: #11; sha: fa76e79a9424e3cb20b2bf1884efd363901815ce; summary: Three separate Windows fault injections plus fail-closed terminate without NtResumeProcess.
- Measured: command: uv run --frozen python -u -m unittest scripts.advanced_module_behavior_tests.SandboxSmokeTests -v; dataset_hash: NONE: Windows CI job 142827326024 on fa76e79, not a dataset; machine: CI run 46702920806
- Result: windows_smoke: 3/3 ok (CreateJobObjectW, SetInformationJobObject, AssignProcessToJobObject); dead=True marker=False resumed=0
- Why: The Windows smoke log shows each failure path killed the child and did not resume it. The Overseer has not reproduced that log, and one earlier macOS job was cancelled before it started.
- Do not retry unless: The Overseer rejects the three-case smoke log, or a job-object failure still resumes the child.
- Evidence: https://github.com/prodofthecentury/second-brain/actions/runs/46702920806; scripts/symbolic_sandbox.py attach_and_resume; scripts/advanced_module_behavior_tests.py SandboxSmokeTests
- Supersedes: L-0008

## L-0025 [INCONCLUSIVE] sandbox: If natural mode bind-mounts every readlink hop of the venv interpreter, including uv's unversioned cpython-3.11-linux symlink, then gates --engine-ref 80d3172 starts natural mode and stays at 0 HARD with frozen 132/132 and 132/160 in both modes.

- Date: 2026-12-02T08:05+00:00. Author: Cursor cloud agent. Claim status: UNVERIFIED.
- Tried: pr: #10; sha: 3d3410fda38af7c75dfadb65ed62ac1383aea3c6; summary: interpreter_ro_binds walks each symlink with readlink and ro-binds that hop. Merged cursor/reason-core-2e0f so the pull request is no longer conflicted. The regression test shows a resolved-prefix-only mount still fails execvp.
- Measured: command: uv run --frozen python -m unittest scripts.reason_bench_tests.InterpreterSandboxTests.test_bwrap_mounts_uv_unversioned_symlink_chain && uv run --frozen python -m scripts.reason_bench gates --engine-ref 80d3172; dataset_hash: recall-floor ids_sha256 352d70b93906466019f1bc5fa589a3ef0e58aa5fa43cd53b85d4c1ba2638ad4e; engine ref 80d3172 blob 4e4733437b09b508e56be51160712ad977621016; machine: box
- Result: gates_exit: 0; hard_failure_count: 0; natural_row: backend tool:sympy answer 4; off_row: backend tool:calculator answer 4; recall_frozen_natural: 132/132; recall_frozen_off: 132/132; recall_natural: 132/160; recall_off: 132/160; regression_test: ok; stderr_bytes: 0; whitespace_exit: 0
- Why: On 3d3410f, natural mode started inside bubblewrap and both modes scored 0 HARD with frozen 132/132. A whitespace-only engine also exited 0. CI has not reproduced this commit, so the numbers stay unverified.
- Do not retry unless: Never mount only Path.resolve() of the uv interpreter. Retry the sandbox only if a new symlink hop appears outside /usr and the venv.
- Evidence: scripts/reason_bench_tests.py:InterpreterSandboxTests.test_bwrap_mounts_uv_unversioned_symlink_chain; gates --engine-ref 80d3172 on 3d3410f: hard_failure_count=0, recall frozen 132/132 both modes, stderr empty

## L-0026 [INCONCLUSIVE] harness: If gate_main resolves base_ref to a full commit sha in the workspace before the sealed clone, a detached HEAD whose base exists only as a remote-tracking ref and which has no engine-surface change gets past engine_blob_sha, a changed engine still goes to absolute zero, and an unresolvable base raises BenchError.

- Date: 2026-12-02T11:23+00:00. Author: Cursor cloud agent. Claim status: UNVERIFIED.
- Tried: pr: unopened at measurement; sha: 665229f720c7b09df0e25ff3a634fe3fd3411a50; summary: Resolve base_ref with git rev-parse --verify <base>^{commit} before _sealed_clone and pass that sha into every later gate read. Card 8a03f3b3da5d8146206c9fcc34c5633647905b89. Failing test-only commit 052ca895441d0e0f799cf1fd13c99146a93216c0.
- Measured: command: On 665229f720c7b09df0e25ff3a634fe3fd3411a50: uv run --frozen python -m unittest scripts.reason_bench_tests (32) and scripts.reason_engine_tests (49) with sympy 1.14.0; then uv pip uninstall --python .venv/bin/python sympy && uv run --no-sync --python .venv/bin/python -m unittest of the same two modules. SealedCloneBaseRefTests also run on the test-only parent 052ca895441d0e0f799cf1fd13c99146a93216c0.; dataset_hash: NONE: one constructed detached-HEAD git fixture. Harness pin named by the task is ea4f26282c9dd0e40b65655d0962f7f38fba9648.; machine: box
- Result: after_fix_SealedCloneBaseRefTests: 3/3 ok (sha 665229f720c7b09df0e25ff3a634fe3fd3411a50); before_fix_SealedCloneBaseRefTests: 1 test, FAILED errors=1, BenchError cannot hash scripts/reason_engine.py at origin/cursor/reason-core-2e0f, git fatal 128 (sha 052ca895441d0e0f799cf1fd13c99146a93216c0); sympy_installed_bench: 32/32 ok, skipped 0; sympy_installed_engine: 49 tests, OK skipped=1 (live Ollama comparison); sympy_uninstalled_bench: 32/32 ok, skipped 0; sympy_uninstalled_engine: 49 tests, OK skipped=2 (live Ollama comparison, and real sympy test because sympy is not installed); sympy_version_when_installed: 1.14.0
- Why: The unit fixture reproduces the detached-HEAD clone bug and passes after the sha resolve. Nobody else has re-run it, so the counts stay UNVERIFIED. The hard-failure-fingerprint job is expected to fail with 'rewrote' under pin ea4f2628 because scripts/reason_bench.py changed and the pin was not updated.
- Do not retry unless: Never read a sealed clone through a remote-tracking name. Retry only if git clone --no-local starts copying refs/remotes from the source.
- Evidence: buildlog/cards/H-20261202-sealed-clone-base-sha.md; scripts/reason_bench_tests.py:SealedCloneBaseRefTests; scripts/reason_bench.py:_resolve_base_commit; failing commit 052ca895441d0e0f799cf1fd13c99146a93216c0; fix commit 665229f720c7b09df0e25ff3a634fe3fd3411a50
