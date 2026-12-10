Evidence bar: a challenge to these classes needs strong evidence, meaning a measured result with the exact command, commit sha, dataset hash and output file (H1) that a different bot has re-run and marked REPRODUCED (H2), or a reproduced benchmark on data the proposer did not write or see (H6; agent-written held-out sets never count, DE-10), or a deterministic proof anyone can re-run. Vibes, forecasts (H4), single unreproduced runs, model self-checks and untested hypotheses do not qualify and stay ideas. This file is reference. Gates live in PLAN.md.

# Good patterns when reasoning over stored facts

Each class matches BRIEF.md. Figures are copied from `buildlog/LEDGER.md`. Review files cited under `/workspace/` are not in this checkout.

### 1. Supported or likely, with the tool certificate left on the tool

A chain across notes is labelled `supported` or `likely`. A calculator or date certificate stays on that tool run. Spot memory, graph edges and chat answers that stay off the verified label. R1. PLAN.md Step 7 requires `memory_verified_set == 0` and a fix for the §6.1 leak. L-0003 and L-0009 are the recorded failures of the opposite label. `scripts/reason_engine.py` lines 1173–1174 and 1217 keep caller-supplied tests at `verified: False` and call them supported.

### 2. Every hop is a copied span

Each step cites a verbatim span, chosen by index, checked by byte equality. The small model may propose the span, then rank, title and flag. L-0015: H-25 was 28/28 by byte equality (26 reject, 2 pass). The same entry says span selection is still open. A product test, not a ledger WORKED result: `scripts/system_safety_tests.py` lines 320–329 refuse the draft "JSON logging always prevents security incidents." `scripts/answer_policy.py` lines 630–635 require the Claim to be reproduced exactly, from current source bytes. Follows PP-03.

### 3. The small model proposes, ranks, titles and flags

hermes3:3b may suggest a link, order candidates, title, and raise a flag. It does not decide a clash, staleness, or truth. L-0020: 9/20, with 9 of 11 flagged contradictions false (DE-07). L-0014's do-not-retry line: claims are copy-only, and the 3B only ranks, titles and flags. PLAN.md section 1, lines 9–12. A dedicated NLI model may be retried for flags only. L-0020: a policy change needs about 200 and 200 owner-written pairs; anything automatic needs 299 clean cases per class. PLAN.md Step 7 and OQ-2 still keep supersession as a proposal (README.md).

### 4. Abstain when the chain breaks

A missing hop, a dropped condition, or notes that do not connect ends in "I don't know". L-0007: engine `80d3172` had 0 hard failures and 132/160 in both SymPy modes on the PR #10 harness; the rest were declines (PP-01). The same entry says approval was later withdrawn because of L-0008 and L-0009. The abstain result is what this class keeps. H5: 0 hard failures on 160 items only shows that rate below about 3/160 (under about 1.9%) at 95% confidence. PLAN.md section 4 calls the 160-item suite a safety floor. Under 1% would need 299 or more clean items.

### 5. Clashes and staleness are proposals

The owner sees a flag and chooses. Facts stay. The default cap is 5 proposals a day (OQ-1). Automatic supersession stays off (OQ-2). PLAN.md Step 7, lines 76–77. `scripts/knowledge_graph.py` `detect_contradictions` returns alerts. `dashboard/graph_view.py` line 122 calls it. That is a display path, not a WORKED measurement of clash precision.

### 6. Same fact means same text, same note, same position

Cosine may suggest candidates and must not merge or drop (DE-08). L-0021: MiniLM contradictions 0.946 against paraphrases 0.787. PLAN.md Step 7 names identity dedupe and the over-merge "Meeting moved to 3pm." OQ-16 asks whether a generated DUP family shows the fix. No WORKED ledger entry yet says it does.

### 7. Dates stay in the span; fuzzy cases go to the owner

An exact date is copied with the span. Underspecified dates, modals and cross-sentence conditionals go to review. A note with no date is shown as "as of when you wrote it" (OQ-4). A web clip stays its own source (OQ-5). L-0018: blind-2 failed on those families (G1 3/60, G2 2/60). PLAN.md Step 8 and OQ-15. The OQ-4 phrase appears in `buildlog/open-questions.md` and, on a repo search, nowhere else yet. `scripts/web_clipper.py` lines 16–17 store a separate snapshot under `brain/0-raw/note-snapshots/`, with a digest and `source_url`.

### 8. A new rule brings a generated family

Every new linking or clash rule ships with a generated family and must-not-fire neighbours. When the reasoning engine is on the path, both SymPy modes are compared string for string. L-0006: four rounds of narrow patches each reopened a neighbouring hijack, which is why PP-04 exists. R5, PP-04, PP-09.

### 9. A number has a command, a sha, a dataset and a file

The author marks it UNVERIFIED until another bot re-runs it. Gates use data the builder did not write. After L-0029 a holdout is labelled bot-controlled holdout and cannot by itself reach verified. L-0004: builder claims were false, and an Overseer re-run caught them (PP-07). L-0010: an agent-written, agent-visible held-out set measured memorisation (DE-10, PP-05, H6). Many early rows say the dataset hash was not recorded, so that part of H1 is unmet for those rows.

### 10. The graph stays on the laptop

Retrieval, distillation and the fact graph use local indexes and local models. R3, AGENTS.md line 19, PLAN.md Step 6 line 68 ("memory never calls online models").

### 11. A failed bar fails the run

If the bar is missed, the command exits non-zero. L-0016 is the opposite: `BAR_MET false` and the unittest still exited OK (DE-14). PP-10: a safety step that errors stops execution and returns an error. The pattern file still says the PR #11 fix is not yet reproduced. PLAN.md section 1 records PR #11 as merged. On that status, PLAN wins (README.md). This class is the fail-closed idea.

### 12. Disjoint dated windows are succession

When both facts have `valid_from` / `valid_until` bounds that do not overlap, the pair is succession, not a clash, and the dates are parsed as ISO-8601. `scripts/memory_format.py` lines 63–82 (`parse_temporal_bound`) and 175–195 (`temporal_windows_overlap`). `scripts/knowledge_graph.py` lines 1548–1555 skip the pair unless it was explicitly contested. Useful local pattern. No WORKED entry yet ties it to measured clash precision. A `ValueError` returns false (lines 187–188) and hides the pair; that hole is BAD.md section 8.

## Ideas, not escalated

1. A date and number check anyone can re-run, before a model sees the pair, so the 3B is never the judge. General practice, not yet tested in this repo as a gate. L-0020 already records DeBERTa-xsmall at 15/20, which that entry says is not policy-grade (H5).
2. Cache embeddings by the atom's revision hash so the laptop repeats less work. No reproduced recall@5 on an owner "find the note" set (PLAN.md Step 6, H1, H7).
3. Keep a condition such as "unless paid yearly" inside the same copied span. L-0015 names the hole. A fix needs a generated family (PP-04) and a gate on data the proposer did not write (L-0018, H6).
