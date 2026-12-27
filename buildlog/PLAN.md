# Second Brain build plan (rethought, 2 Dec 2026)

Status: a proposal from the parent assistant, now in the repo. The Overseer should check it. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; other bots still never merge.

## 1. Honest starting point

- **What works today, measured:** the exact-maths/date/unit engine at PR #9 `80d3172` answers 132 of 160 "should answer" questions with **0 hard failures** in both SymPy modes, and declines the rest (L-0007). Memory capture on the laptop improved on one held-out set but collapsed on an unseen one (L-0016). **PR #11 and #10 merged on 2 Dec 2026 and PR #9 at 3:56 AM NZDT on 3 Dec, each with an Overseer WORKED verdict (review files in gork's workspace; ledger drafts in buildlog/ledger/drafts/). #9: reviewed at f51d45a, merged at 3d11c555 (+316 files); WORKED at 3d11c555 only on CI 12/12 plus a Red-team GO. #10: reviewed at 03a7d4c6, merged at ea4f2628 (+5 lines of ci.yml); WORKED at ea4f2628 with a ci.yml-bypass residual. #11: reviewed and merged at ab0e650b. #9's caveat: its fb57089 harness numbers hold only for a non-adversarial engine (L-0012). PR #8 is still open and conflicting.**
- **What 5 days of work taught us** (22 review rounds, 0 merges): the bottleneck was never ideas. It was builders over-claiming, narrow patches reopening old bugs, gates that could be cheated, and too many agents producing more claims than one reviewer could check (L-0004, L-0006, L-0011, L-0012, L-0023).
- **What a 3B laptop model can and can't do** (brutally honest):
  - It **can't** be trusted to check anything: contradiction judging came out 9/20, with 9 of 11 flagged contradictions false (L-0020). Self-critique without an outside signal doesn't help small models. It's slow on CPU, so multi-sample voting and tree search cost seconds to minutes per question.
  - It **can** propose, rank, route, fill templates, write short programs for a checker to run, and turn a verified result into a readable answer.
  - So the brain's intelligence has to live **around** the model: deterministic parsers and tools, memory with exact sources, an independent checker, and the discipline to say "I don't know".
- **What "world-leading" can realistically mean here:** not beating frontier models at general reasoning, which no 3B system will do. It means (a) **almost never being confidently wrong** about your own life and notes, (b) **finding the right note when you need it**, and (c) **remembering the right things without being asked**. All three are achievable and measurable, but only against questions **you** write. Without owner-written held-out data, no claim of "world-leading" means anything (OQ-9).

## 2. How we build from now on: the loop

Every piece of work goes through the same small loop. The full rules are in AGENTS-READ-FIRST.md.

```
card (1 page, gates fixed) -> commit card -> Builder makes the smallest change
-> Measurer runs the fixed command (CI / laptop script) -> Red-team attacks it
-> Overseer reproduces + rules -> ledger entry (always) -> gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP
```

- **Measure first.** No step starts until its baseline number is in the ledger.
- **One hypothesis per PR**, aiming for under ~300 changed lines.
- **Gates are fixed before code.** Gate changes need an Overseer ruling plus no Risk Gate STOP, recorded via buildlog.py add. The Overseer still never changes a gate on its own.
- **Max 2 fix rounds**, then log FAILED and rethink. This stops the 7-round and 9-round loops of PR #9 and #10.
- **One worker at a time.** Each step costs roughly one Builder run, one Red-team pass and one Overseer review.
- **Forecasts are never gates** (L-0019).

## 3. Ordered steps, with exit criteria

Each step is DONE only when every exit criterion is met, reproduced by a bot other than the builder, and logged in the ledger.

### Step 0: Adopt the build log
- Do: a PR adding `buildlog/`, `AGENTS.md`, `.cursor/rules/buildlog.mdc`, and a CI job running `python buildlog/tools/buildlog.py check`.
- Exit: CI check job green; gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.

### Step 1: P0, sandbox fails closed (PR #11, plus small P0 items)
- Do: PR #11 makes attach_and_resume terminate the child and return failure on any job-object error, and makes run_sandboxed_python refuse to run. Then a separate small PR for keep_alive, num_ctx and counters (D3/D8/D9 in the redesign review), so each change gets its own verdict.
- Exit: the Windows fault-injection test (forced AssignProcessToJobObject failure, no code runs, error returned) is green in the windows crlf CI job; the Red-team reproduces it; gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.

### Step 2: PR #9 (engine) at its new sha
- Do: rebase on the merged P0. Code that passes tests is capped at `supported`, confidence < 1.0.
- Exit: 0 HARD in both modes on the fb57089-pinned suites; 132/132 frozen ids, no per-id regression; the wrong-is_prime test is not verified in both modes; CI green; gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.
- Caveat for the Overseer to confirm: the harness can still be cheated by a *malicious* engine (L-0012). For PR #9 that risk is covered by the Overseer's diff review, but no later large engine change should be gated until Step 4 lands.

### Step 3: Laptop measurement, plus starting the owner data (cheap; mostly the owner's time, not credits)
- Do: the Measurer prepares one PowerShell/Python script. You run it once and paste the output back. It records RAM, CPU, hermes3:3b tok/s, load_ms, `/api/ps`, effective num_ctx, and embedder and cross-encoder p50/p95 while Ollama is idle and while it's generating.
- At the same time, you start writing, in your own words: ~100 questions you'd actually ask the brain (with answers); ~100 "find the note" questions, each with the note that answers it; and optionally the 100-fact "findable yes/no" labels (OQ-3). These are sealed in the bot store and only their hashes go in the repo.
- Exit: laptop numbers in the ledger (machine=laptop). The sealed set commitment hashes are recorded **before** any Step 5+ code is frozen.

### Step 4: Harness isolation (PR #10, required changes a-f)
- Do: run the worker as a separate unprivileged user or in bwrap/a container; take the frozen floor, manifest and baseline from a pinned clone made before any worker starts; set GIT_NO_REPLACE_OBJECTS=1; use a separate no-SymPy interpreter that the scorer checks itself; give each mode a private tmp; keep the pinned env read-only with before/after hashes; add one bypass test per attack.
- Exit: all 5 new bypass variants plus every old variant in variants_summary.txt exit non-zero; the honest engine's numbers are unchanged (0 HARD, 132/160 both modes); Red-team reproduces; Overseer APPROVE. Then gork runs the original order. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. That order is: set PINNED_HARNESS_SHA and tag it, set up the signing key or owner-approvals.json, merge, turn on master protection, commit the 0-tuple baseline. The laptop agent still refuses these steps. A result of the sealed holdout run is labelled 'bot-controlled holdout' and cannot by itself reach 'verified'.
- If isolation can't run on Windows (OQ-14), gates run in Linux CI only, and the laptop does latency checks only. Accept that.

### Step 5: Stage 1 v2, a real parser, in shadow mode (PR-A), then the switch (PR-B)
- Do: lexer, closed grammar, typed IR, exact rational evaluator, certificates, and an independent pure-stdlib checker package (`scripts/stage1_v2_checker/`, allowed stdlib imports only: `fractions`, `hashlib`, `math`, `types`, `datetime`; zero imports from parser, `scripts/*`, `sympy`, `re`, `json`, `os`, or `sys`), split into single-responsibility modules of `<= 300` physical lines each and `<= 1,600` total physical lines across all 7 families (no code-golfing or semicolon packing) behind `exact_router="shadow"`. The old engine still answers.
  *(Amended 2026-12-27 16:56 NZDT per owner Option A approval `t1517s5608`; proposal `12beb9c8`; Brain Overseer rulings `bddac73d` & `fe87c71e`.)*
- Exit PR-A (the Overseer's gates): 0 HARD in both modes; `checker_accepts_tampered == 0` over ≥ 200 mutants; `verified_without_certificate == 0`; `verified_with_model_provenance == 0`; zero per-id regressions on the frozen 132, with every newly answered id listed; 0 fires on hijack rows plus ≥ 1,000 generated must-not-fire items from templates the Red-team wrote **independently of the grammar**; laptop warm parse+check p95 ≤ 50 ms; CI suite < 60 s.
- Exit PR-B (switch on): owner held-out IR families give precision 1.0 and recall ≥ 70%.
- Recall above 132 is measured, never promised.

### Step 6: Memory read path ("find what's needed in the vault")
- Why here: this is the part of "world-leading" you care about most, and it's measurable cheaply. Recommendation for the Overseer: the *baseline* measurement here is one cheap run and could happen right after Step 3.
- Do: first measure the baseline recall@5 and @10 on the owner "find the note" set over the vault COPY. Then one hypothesis per PR: keyword+embedding hybrid search, then date-aware search, then cross-encoder re-ranking. Each is kept only if it beats the previous one on the owner set.
- Exit per PR: recall@5 improves over the ledger baseline beyond the noise for that n (state the n); no regression on the frozen reasoning suites; laptop read p95 ≤ 400 ms; memory never calls online models.
- Cross-encoder re-ranking (Brain Overseer ruling on PR #14, 2 Dec 2026, Step 6 ≤400 ms paragraph). This is the Overseer's proposal for that one hypothesis. It takes effect when gork merges it: gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. The recall@5 exit above stays. For the cross-encoder hypothesis, "laptop read p95 ≤ 400 ms" means the idle 12-doc gate below, and the rerank does not run during generation.
  1. The rerank runs strictly before generation, never concurrently with an Ollama generation.
  2. The gate is cross-encoder 12-doc p95 ≤ 400 ms on the owner's laptop, measured idle with no generation running. It must come from the controlled PR #14 re-runs: 3 runs, n ≥ 20 trials per metric, raw arrays saved, and run-to-run drift ≤ 20%. Until those re-runs exist, the gate is unmet. The two PR #14 runs (git sha d3fec62, n=30, raw trial arrays not saved) are the evidence for this ruling, and they are not those re-runs: idle ONNX 12-doc p95 228.926 ms and 204.841 ms; concurrent with hermes3:3b generation 785.585 ms (run 1) and 469.462 ms (run 2), both over 400 ms. Author claim status UNVERIFIED. The Overseer's REPRODUCED label means numbers were recomputed from the committed files where that was possible; the laptop was not re-run, and these cross-encoder p95 figures were trusted from stats_summary.
  3. Requirement on the future implementation: the code must enforce that no rerank starts while an Ollama generation is active. The test for that enforcement is still to come. This PR does not write engine code.
  4. Fallback: if the idle p95 is still over 400 ms, use fewer docs or a smaller cross-encoder, whichever is chosen by measurement on the laptop, never by assumption.

### Step 7: Memory write path ("know what to remember")
- Do: memory PRs 1-2 from the memory spec. Facts are copy-only atoms (PP-03). Dedupe is by identity (same text + note + position), never by cosine (L-0021), which also fixes the "Meeting moved to 3pm." over-merge. Facts are never silently dropped. Supersession is a *proposal* to you, using your answers to OQ-1, OQ-2 and OQ-4. Fix the §6.1 "carries the tool's verified flag" leak.
- Exit: G1 (unsafe auto atoms) = 0 and G2 (over-merge) ≤ 1 on a sealed blind set committed before the freeze; `memory_verified_set == 0`; DUP family test passes; sufficiency thresholds tuned on dev but gated on the owner held-out set with a multiplicity correction.

### Step 8: Distiller v2.5
- Do: family-level fixes for the blind-2 failure families, each with generated tests; OM-4 extended to semicolon clauses; OM-5 generalised for gapping. The run script refuses to run unless the blind-3 commitment predates FROZEN-v2.5. Use one stated code hash.
- Fallback if blind-3 fails G1: route every modal, underspecified date and cross-sentence conditional to your review queue. Being safe beats being automatic.
- Exit: blind-3 ALL G1 = 0 and G2 ≤ 1, then one owner held-out run; the laptop retest with an **enforced** bar (L-0016).

### Step 9: Knowledge packs over MCP
- Needs your subject list (OQ-8). Defensive security only.
- Exit per pack: source list with licences; retrieval recall on a pack question set you approve; pack answers labelled `supported` with citations, never `verified`; Red-team sign-off.
- **Owner goal (2 Dec):** when you ask a plugged-in AI to build something and the brain holds expert knowledge on it, the AI must pull that knowledge (packs, skills, your notes) in before building and produce top-spec, non-generic work on the first try.
- **Gate for that goal:** on a set of build tasks you approve, a brain-connected build is compared blind against the same model building with no brain; the brain build must win on a fixed checklist (spec coverage, use of pack-cited practices, tests passing, no generic boilerplate) and the retrieval log must show the right pack sections were pulled. Logged in the ledger either way.

### Step 10 onwards: stages 2-5, each behind a kill row
- Stage 2 (model writes programs, sampling and voting with calibration), stage 3 (solver-delegated search only; general tree search on a CPU 3B is expected to fail), stage 4 (tools), stage 5 (distillation into rules).
- Each stage is a separate hypothesis card with a pre-registered minimum gain on the owner held-out set **at laptop latency**. It is killed if it doesn't reach that. A calibration claim like "wrong 1 in 20" needs ≥ 59 answered with 0 errors at the effective (cluster-adjusted) sample size, on owner-style questions.

## 4. What I'd stop doing
- Specs over ~300 lines (L-0017). Use cards and split PRs instead.
- Parallel specialist teams (L-0023).
- Any review round that starts without a complete required-change checklist (L-0013).
- Treating the agent-written 160-item suite as the measure of the brain. It's a safety floor, not the goal.
