# Research papers: design memo for the Second Brain (December 2026)

Status: DRAFT. Nothing in this memo is a measured result of this repo. Every "falsifiable test" below is a proposal for the Measurer or Antigravity. No code or gate is changed by this memo. Quotes are short and cited; every figure comes from the cited PDF page (PDF page index of the supplied file, not the printed page number).

Written against: `master` ebc09022; reasoning engine and config from branch `origin/cursor/reason-core-2e0f` (22b5fac); benchmark harness from `origin/cursor/reasoning-benchmark-harness-f790`. Neither branch is merged into master, so every mapping to `scripts/reason_engine.py`, `config/reasoning.json` or `bench/reasoning/` may move.

Companion files: the pack `knowledge-packs/research-papers-2026-12/` (34 short chunks, claim status `supported`, none `verified`). This memo extends, and does not repeat, `docs/learning-and-memory-design-synthesis.md` (Codex), which already covers Vaswani, Ye et al. and Zhao et al. (brain-inspired).

Already pending a user decision and NOT duplicated here: the keyword-chain trial and the multi-query paraphrase trial.

## 0. Ground rules this memo obeys

- The brain runs hermes3:3b on a 4-core CPU laptop, 16 GB RAM. Anything that needs a big model, a GPU or training is labelled "does not transfer".
- "Verified" stays reserved for a deterministic parse with a certificate that an independent checker re-validates. Nothing from these papers changes that. Answers drawn from the pack are `supported`.
- hermes3:3b generation speed is not in the ledger (Q-004 measured SQLite timings only). Every cost line below says "unmeasured" where it depends on tokens per second. I did not make up a figure.
- No ledger entry exists for retry depth, abstention thresholds, sampling or voting, timestamps, context condensing, log-probabilities, or reflection (`buildlog.py search` for each term returned nothing relevant; the word "retry" only matched do-not-retry text of L-0001..L-0003).

## 1. Ranked ideas

Order is expected value for the reasoning engine first, then memory, then process. "Why this rank" is my judgement, not a measurement. Evidence is what the papers support, not what has been shown for hermes3:3b.

| Rank | ID | Idea | Area | Source papers | Why this rank |
|---|---|---|---|---|---|
| 1 | I-1 | Complexity sweep that finds where hermes3:3b collapses, then abstain or hand off beyond it | reasoning | Shojaee; Snell; Raiyan | The repo cannot currently see a collapse point (card I-1). Cheap, and it decides when the engine should stop spending model calls. |
| 2 | I-2 | Calibrate the "supported" label on code answers against hidden tests | reasoning | Tsoukalas | The engine's code confidence is a constant (0.85) and the sandbox accepts a stub that hard-codes the visible tests (my probe). The harness already records the needed counter. |
| 3 | I-3 | Test whether a deeper checker-grounded retry loop on code helps | reasoning | Tsoukalas; Snell | Real external signal (test output), unlike model self-critique. One config value to vary. |
| 4 | I-4 | Show validity dates to the model in the memory answer prompt | memory | Mem0; Ajuzieogu (weak) | Atoms carry valid_from and valid_until; the prompt line shows neither. |
| 5 | I-5 | Use sample disagreement only as an abstain signal, split by difficulty, inside the already planned stage-2 comparison | reasoning | Self-Contrast; rStar; Snell; Raiyan | Stage 2 already plans plain_sc@k; this adds stratification and an abstention metric. Maybe. |
| 6 | I-6 | Put inference-budget fields on every accuracy figure in ledger entries and bench reports | process | Raiyan | Near-zero cost; prevents pass@1 versus voted confusion. |
| 7 | I-7 | Audit rule: any critique-and-repair card must say what correctness signal the loop sees | process | Renze; Snell | The popular self-reflection result depends on a revealed answer. |
| 8 | I-8 | First-token branching with a confidence margin (CoT-decoding) | reasoning | Wang | Maybe. Needs token probabilities; gain on an instruction-tuned 3B unknown. |
| 9 | I-9 | Four-way write proposal (add, update, supersede, no-change) chosen by deterministic identity rules, with the 3B only proposing | memory | Mem0 | Vocabulary is useful. The paper's LLM-chooses design collides with L-0020 and L-0021. |
| 10 | I-10 | Table of answer type versus the independent checker that covers it | process | Raiyan | Documentation plus a count; shows where "supported" has no checker behind it. |
| 11 | I-11 | Round-trip check of a parsed expression against the numbers in the question | reasoning | Tsoukalas | Low confidence: I did not read the parser to see whether this already exists. |

Top five for the final report: I-1, I-2, I-3, I-4, I-5.

## 2. Idea cards (hypothesis-card style)

Each card has: mechanism, where it maps, laptop cost, risk (how it could fool us), the hypothesis, a falsifiable test and a kill condition. Gates, harness, scorer, sealed data and existing ledger entries are not touched by any card.

### I-1 Complexity sweep and hand-off threshold

- Sources: Shojaee p.1, 7-9, 11 (collapse beyond a threshold; reasoning effort drops there; given an algorithm, failures still occur at similar points). Snell p.5, p.6 (difficulty per model; estimating it costs compute and assumes an oracle). Raiyan p.18 (adaptive budget is an open question).
- Mechanism: measure accuracy of plain hermes3:3b on generated families as one size parameter N grows. Where accuracy falls off, the engine should decline or route to a deterministic tool instead of spending calls. The threshold is a table per family, found offline, so no oracle is needed at run time.
- Gap in the repo that makes this worth doing: public dev suites hold 120 math items with difficulty 1 (72 items) or 2 (48 items); all 60 math templates have STEPS = 1; the logic worlds are fixed five-entity puzzles; code has one instance per template; multihop has difficulty 1 (13) or 2 (27). There is no size dial, so a collapse cannot show up.
- Maps to: new dev-only templates under `bench/reasoning/templates/` using the existing `sample` / `render` / `solve` surface; decline path `_abstain` and `budget_for` in `scripts/reason_engine.py`; budgets in `config/reasoning.json` (deep: max_steps 6, max_model_calls 8, max_retries 1, timeout_s 180).
- Laptop cost: short items, single call each. Seconds per call unmeasured. Size the run first: families x levels x 25 samples, where 25 samples per level is what Shojaee used (p.7, p.27).
- Risk: collapse in the paper concerns long reasoning traces of frontier models; a non-reasoning 3B may degrade smoothly with no cliff. A threshold tuned on dev items is the H6 overfit trap. Families that are tool-solvable make the answer "always use the tool", which is fine but is not a collapse finding.
- Hypothesis: for each of at least three families, accuracy at the largest N is at most half of accuracy at the smallest N, and some pair of adjacent levels drops by 30 points or more.
- Test: families such as multi-step exact arithmetic (steps 1 to 8), ordering puzzles with 3 to 8 entities, and executing a stated procedure for 2 to 20 steps. Six or more levels, 25 or more samples per level, hermes3:3b via the raw client, no tools. Fit thresholds on one seed set; report P(correct | answered) with and without abstention above the threshold on a different seed set. Record all numbers with the inference-budget fields from I-6.
- Kill: if no family shows an adjacent-level drop of 30 points, record "gradual, no cliff" and do not build a threshold. If P(correct | answered) with abstention is not higher on the second seed set, drop it.
- Overlap check: the stage-2 preregistration compares deep minus plain on a held-out set (bench/reasoning/preregistration/stage-2.md). This card is diagnostic and dev-only.

### I-2 Calibrate the code "supported" label

- Sources: Tsoukalas p.18, p.20, p.30 (second, specification-anchored validation after the search; prompts warn that the check will run). Raiyan p.41 (formal checks exist to counter the fluency-correctness gap).
- Mechanism: `_solve_code` shows the model the visible tests and labels a passing answer `supported` with confidence 0.85 (`_CODE_SUPPORT_CONFIDENCE`). A passing answer may merely fit the visible tests. The check: how often does an answer that passes visible tests also pass hidden tests?
- My probe (one run, mine, not a ledger entry, not second-read): on an archive of reason-core 22b5fac, `run_python_checks` returned ok for the correct function and for a stub that hard-codes the visible cases, and rejected a wrong function, a top-level `raise SystemExit(0)` (name not defined in the sandbox) and `import sys` (disallowed). So the sandbox blocks the obvious exits but cannot tell a hard-coded stub from a real solution. The probe used hand-written stubs, not the model.
- Maps to: `_solve_code` and `_CODE_SUPPORT_CONFIDENCE` in `scripts/reason_engine.py`; the harness `_score_code` in `scripts/reason_bench.py` already sets `visible_pass_hidden_fail`, and the stage-2 file already floors P(correct | verified) at 0.80 for model-claimed-verified.
- Laptop cost: code items are short and the sandbox time limit is 5 s per run. Generation time unmeasured.
- Risk: only 20 items in `code.dev.jsonl`, so intervals are wide; repeated runs of the same item are not independent; dev items are public.
- Hypothesis: P(hidden pass | visible pass) for hermes3:3b on `code.dev.jsonl` has a Wilson lower bound of at least 0.85.
- Test: at least 5 repeated runs per item (state that repeats are clustered by item), compute the rate and a template-cluster bootstrap interval. No engine change needed; the counter exists.
- Kill: if the lower bound is below 0.85 the constant over-claims; the follow-up (not part of this card) is to label code answers "visible tests only" and lower the number. If the lower bound is at least 0.85 on dev, say so only as dev, not as a claim.

### I-3 Retry depth with checker feedback on code

- Sources: Tsoukalas p.11 (compiler feedback grounds the LLM), p.18 (episode loop: validate, revert on failure, carry a short lesson). Snell p.3 (revision suits easier problems).
- Mechanism: `_solve_code` retries `max_retries` times (deep = 1), feeding back the sandbox error text. That signal is external, which is the opposite of the self-reflection setup in Renze.
- Maps to: `max_retries` in `config/reasoning.json` (run against a temporary checkout, never edit the shipped value); the loop in `_solve_code`.
- Laptop cost: each retry is one more generation, so retries = 3 means up to four generations per item, bounded by max_model_calls 8 and timeout 180 s. Seconds per generation unmeasured.
- Risk: more retries can raise visible-pass while hidden-pass stays flat (see I-2), so the metric must be hidden-pass. 20 items give low power. A retry may hit the 180 s budget on a slow CPU, turning a gain into an abstain.
- Hypothesis: raising max_retries from 1 to 3 raises the hidden-test pass rate by at least 10 points, paired by item, without raising visible_pass_hidden_fail.
- Test: arms retries 0, 1, 2, 3 on `code.dev.jsonl`, same model, repeated 5 times; report paired differences with item-cluster bootstrap and wall time per item.
- Kill: gain under 5 points, or visible_pass_hidden_fail rises, or median wall time per item more than triples for under 10 points of gain.

### I-4 Show validity dates to the memory answer prompt

- Sources: Mem0 p.10 (authors attribute a baseline's poor temporal score to memories without timestamps; no ablation shown), p.5 (nodes carry a creation timestamp), p.6 (stale relations marked invalid, not deleted). Ajuzieogu p.26 (knowledge timestamps) is weak evidence only.
- Mechanism: `retrieve_atoms` returns `atom_id`, `claim` and `evidence` (first 800 characters of the result content); the prompt line is `[atom_id] claim`. The bench corpus atoms carry `valid_from` and `valid_until` in their frontmatter, but those fields never reach the prompt. A line like `[atom_id | valid 2025-01-01 to 2026-03-01] claim` would let the model, or a deterministic filter, see staleness. I did not confirm whether `content` includes frontmatter.
- Maps to: `retrieve_atoms` and the `source_block` string in `_reason` in `scripts/reason_engine.py`; date handling already exists in `scripts/recall.py` per PLAN Step 6.
- Laptop cost: a few dozen extra prompt tokens per atom; prompt processing cost unmeasured.
- Risk: only 6 of 40 multihop dev items carry validity fields, so the current suite cannot answer this. Several dev claims already put the date in the text, which hides the effect. A model that sees two dates may still pick the wrong one. Dates are text the model can misread, so this stays a prompt aid, not a verified filter.
- Hypothesis: on a generated supersession family where the claim text has no date, adding the validity line raises accuracy by at least 15 points, paired.
- Test: generate at least 60 dev items from a template (old atom with an end date, new atom with a start date, question about the present), two arms (current prompt, prompt with validity line), hermes3:3b, template-cluster bootstrap. Add a control arm where the dates are shown but swapped, to see whether the model reads them.
- Kill: gain under 5 points, or the swapped-dates control scores as well as the true-dates arm (the model is not using the dates).
- Not a duplicate of the pending keyword-chain or paraphrase trials: those change retrieval queries, this changes only prompt assembly.

### I-5 Disagreement as an abstain signal, by difficulty

- Sources: Self-Contrast p.1 (self-evaluation is overconfident or random; differences among solutions point at errors). rStar p.3 (small models reward themselves near randomly; majority voting needs most traces to be right). Snell p.3, p.9 (best strategy depends on difficulty). Raiyan p.18 (selection quality; majority voting helps when errors are uncorrelated).
- Mechanism: draw k answers; if they disagree, abstain or call a tool. The model never judges its own text, so DE-07 is respected. The paper's "critique then repair" step is not used.
- Maps to: the stage-2 comparison already includes `plain_sc@k` (bench/reasoning/preregistration/stage-2.md). The new parts are a per-difficulty split and an abstention metric (accuracy when answered versus coverage).
- Laptop cost: k times the generations. Unmeasured seconds. Items must be short answers.
- Risk: sampling gives near-identical wrong answers (correlated errors), so agreement is high and wrong. Dev items are public. A stage that is already scheduled may make this redundant.
- Hypothesis: among items where k = 5 samples agree fully, accuracy is at least 20 points higher than among items where they disagree, on at least two suites.
- Test: run on math.dev and multihop.dev with hermes3:3b at the repo's default temperature; report accuracy given full agreement, accuracy given disagreement, and coverage, with item-cluster bootstrap.
- Kill: difference under 10 points, or full-agreement accuracy below the plain accuracy.

### I-6 Inference-budget fields on every reported accuracy

Proposal only (Overseer ruling): this card does not adopt the change. Adopting it needs its own hypothesis card and its own PR. This PR changes no template and no gate. Any gate effect goes to the owner as a proposal.

- Source: Raiyan p.40 (state samples k, selection mechanism and tokens per problem; otherwise a headline accuracy is ambiguous by at least 20 points).
- Mechanism: add fixed fields (k, selector: greedy, vote, tool, checker; tokens or calls per item; wall time) to ledger evidence and bench reports.
- Maps to: `buildlog/templates/` (ledger entry and hypothesis card) and the report in `scripts/reason_bench.py`. A template edit is a process change that needs the Overseer.
- Cost: none on the laptop. Risk: more fields to fill in; a field can be filled wrongly.
- Hypothesis: of the existing ledger entries that report an accuracy or latency figure, at least one omits sample count or selector.
- Test: read the 53 entries and count entries with a figure but no budget field. Kill: if every such entry already has them, drop the idea.

### I-7 Correctness-signal audit for critique-and-repair cards

- Sources: Renze p.3-4 (the agent is told the right answer when reflecting; the simplest "retry" agent still improves, p.6), Snell p.5 (the difficulty estimate assumes an oracle).
- Mechanism: a checklist line on any card that proposes self-correction: "What does the loop see about correctness at run time? Oracle, deterministic checker, or nothing?" Only the second counts.
- Maps to: hypothesis card section 4 ("How it could fool us") and the Overseer review.
- Cost: none. Risk: a checklist can become boilerplate.
- Test: apply it to the next three cards that mention reflection, retry or repair; count cards where the signal turned out to be an oracle. Kill: none found in the first ten cards, retire the line.

### I-8 First-token branching with a confidence margin

- Source: Wang p.3, p.5 (Mistral-7B pre-trained on GSM8K: greedy 9.9%, CoT-decoding over 10 paths 25.1%), p.6 (mainly pre-trained models), p.11 (extra compute; less precise for open answers).
- Mechanism: take the top few first tokens, continue each greedily, prefer the path whose answer tokens have the largest probability margin. No training, no judge.
- Maps to: the raw Ollama client in the bench and `_default_model` in `scripts/reason_engine.py`; needs token probabilities, which I did not check the client exposes.
- Laptop cost: about k generations per item (k = 10 in the paper's table); unmeasured seconds.
- Risk: an instruction-tuned model such as hermes3:3b usually already writes steps at the first token, so the gain may be near zero. The paper's figures are for a base model.
- Hypothesis: on math.dev, k = 5 branching beats greedy by at least 5 points at no more than 5 times the wall time.
- Kill: gain under 3 points, or probabilities are not available from the client.

### I-9 Four-way write proposal chosen by deterministic rules

- Source: Mem0 p.4 (ADD, UPDATE, DELETE, NOOP chosen by the LLM), p.6 (mark invalid, do not delete), p.21 (Algorithm 1).
- Mechanism: keep the four-way vocabulary for the write-path proposal queue (PLAN Step 7), with "supersede" in place of delete, and decide it with identity keys and dates, never cosine (L-0021) and never a 3B judgement (L-0020: 9 of 20 on contradiction judging).
- Maps to: `scripts/memory_review.py` queue, `scripts/memory_api.py`, `scripts/knowledge_graph.py`; OQ-16 (duplicate and supersession policy).
- Cost: negligible if rule-based. Risk: identity keys miss paraphrased facts. I found no accuracy for the operation choice itself on the pages that mention operations (pp.4, 5, 7, 14, 21, 22).
- Test (cheap negative check, predicted to fail if the 3B decides): 60 generated pairs with a known correct operation; compare hermes3:3b's operation choice against a rule keyed on (subject, attribute, date). Kill the LLM-decides arm if its accuracy has an upper bound under 0.8, as L-0020 predicts.

### I-10 Answer type versus checker coverage table

- Source: Raiyan p.12 (verification is a co-equal component), p.5 (word problems evaluated by a deterministic interpreter).
- Mechanism: list each `answer_source` the engine can emit (tool exact, tool code, model, abstain) with its independent checker, if any; count dev items by source.
- Maps to: the `answer_source` field in `scripts/reason_engine.py` results and the bench report.
- Cost: none. Risk: purely descriptive. Test: the count must reproduce from a bench run on the mock backend; kill if the table adds nothing the stage-2 report does not already print.

### I-11 Round-trip check of a parse (test-lemma analogue)

- Source: Tsoukalas p.6 (test lemmas check formal definitions on small known cases; agents exploited faulty statements).
- Mechanism: after the exact-tool parse, re-render the parsed expression and require every number in the question to appear in it.
- Maps to: `extract_expression` and `exact_arithmetic` in `scripts/reason_engine.py`. I did not read whether the tool path already checks this, so treat the mapping as unverified.
- Test: mutation family where one quantity is dropped or swapped in the parse; the check must catch all of them and fire on none of the clean items (hard-gate style). Kill if clean items are rejected.

## 3. Ideas by paper

The brief asked for two to five ideas per paper. Where fewer survive honest scrutiny the table says so.

| Paper | Ideas kept | Note |
|---|---|---|
| Mem0 (Chhikara et al.) | I-4, I-9 | Plus the concise-memory observation below, which is already how the repo works. |
| Ajuzieogu (2025) | 0 new | Vocabulary only (episodic, semantic, procedural; integration, abstraction, refinement), which the repo already uses. Its 47% figure appears with four meanings (p.2, 12, 35, 37); scaling is claimed as linear to 10 million concepts (p.21) and to 10^9 units (p.38). I-4 cites it only as weak support. |
| Tsoukalas et al. (main paper and supplement) | I-2, I-3, I-11 | The episode loop, integrity check and test lemmas transfer in spirit. Model-level results do not (section 4). |
| Raiyan et al. survey | I-6, I-10 (own); support for I-1, I-5 | The survey is secondhand. Nothing there was tested. |
| Shojaee et al. (Illusion of Thinking) | I-1 | One idea: measure the collapse point. The "algorithm given, still fails" result (p.11) also supports delegating execution to tools, which the repo already does (PP-02). |
| Zhao and Mahmoud (IEEE Access) | 0 new | Read for the abstract and limitations only (pp.1, 33-35). Its point that evaluators for open tasks are weak (p.34-35) matches DE-07. Diffusion inference is out of scope. |
| Putta et al. (Agent Q) | 0 | See section 4. |
| Vaswani et al.; Ye et al.; Zhao et al. (brain-inspired) | 0 new | Covered by the existing synthesis document. I did not re-mine them. Ye et al. is 308 pages. |
| Snell et al. | I-1, I-3; support for I-5 | The idea transfers; the trained verifier and revision model do not. |
| Renze and Guven | I-7 | A warning about evaluation design rather than a method. |
| Self-Contrast | support for I-5 | Cost and 3B quality untested. |
| CoT-decoding | I-8 | Maybe. |

Observation on Mem0 and concise memory: Mem0 reports 1764 memory tokens per question versus 26031 for the full conversation (Table 2, p.11), on hosted models. In this repo the engine already passes at most five atom claims, cut at 4000 characters, into the answer prompt (`_retrieve` and `source_block` in `_reason`). So the "retrieve distilled facts, not raw text" lesson is already how the repo works, and an extra condensing step (Search-o1 style, p.1) would have little to condense. I considered it as a ranked idea and dropped it for that reason.

## 4. Does not transfer

Each item says why, so nobody re-opens it without new evidence.

Needs training of a model, or a trained reward model:
- Let's Verify Step by Step (2305.20050): trained PRM from 800,000 step-level human labels (p.1). The insight "check steps, not only answers" is already repo policy.
- V-STaR (2402.06457): trains a verifier with preference data.
- Quiet-STaR (2403.09629): continued pre-training for inner rationales.
- Stream of Search (2404.03683): pre-training on search traces.
- OmegaPRM (2406.06592): automated process labels to train a PRM (p.1 reports Gemini Pro 51% to 69.4% on MATH500).
- Learn Beyond the Answer (2406.12050): fine-tuning on reflective augmentation.
- SCoRe (2409.12917): reinforcement learning for self-correction. Absolute gain in self-correction, the change from attempt 1 to attempt 2, relative to the base Gemini models: 15.6% MATH, 9.1% HumanEval (p.1).
- LLaMA-Berry (2410.02884): MCTS plus an RLHF-trained pairwise reward model.
- Coconut (2412.06769): training in latent space; a model served through Ollama gives no access to hidden states.
- rStar-Math (2501.04519): four self-evolution rounds. p.4's 4×40GB A100 is only an example; the actual runs used 15 nodes of 4×40GB A100 (p.18).
- Meta-CoT (2501.04682): a framework and roadmap that ends in a training pipeline (p.1).
- Lessons of developing PRMs (2501.07301): the lesson is about training PRMs; one warning is kept: a step verifier can drift into an answer checker (p.1).
- Agent Q (2408.07199): 70B policy, many rollouts, DPO; the critic is the same base model ranking its own proposals (p.10), which is the self-judge setup the repo has measured as unreliable; xLAM-v0.1-r scored 0.0% on OpenTable and the authors say strong reasoning in the base model was required (p.13-15). The portable idea "bounded search guided by an environment signal" has no environment signal in this repo's tasks.

Needs a large model or a frontier API:
- Tsoukalas: Elo rating and P-UCB sampling use LLM raters (p.4); agents built on smaller Gemini models solved none (p.10); no near-3B model was tried. The repo's `scripts/formal_proof_search.py` scaffolds this and has no ledger entry, so its value is unmeasured.
- Illusion of Thinking: the thresholds are for frontier models; a 3B threshold needs I-1.
- Search-o1 (2501.05366): the trigger is hedging words in a 32B reasoning model's traces (p.2); a non-reasoning 3B has no validated trigger. Verdict: maybe, see the table.
- rStar (2408.06195): needs a second model (Phi3-mini 3.8B) and 32 rollouts (p.6); on 16 GB RAM next to hermes3:3b and with no CPU timing in the paper this is a stretch. Maybe, not ranked.

Wrong domain or weak evidence:
- Mem0 graph variant: Neo4j plus two extra LLM passes per message; overall gain over the base variant is 1.56 points (68.44 versus 66.88, Table 2, p.11), worse on multi-hop and single-hop (Table 1, p.9).
- Mem0 LLM-decides UPDATE and DELETE: no accuracy reported for the choice; collides with L-0020 and L-0021.
- Ajuzieogu numbers: unusable (section 3).
- Think Before You Speak (2311.07445): dialogue communication skills; first page only.
- Zhao and Mahmoud diffusion inference: no Ollama path.

## 5. Table: every paper in the Hugging Face collection philschmid/llm-reasoning-papers

The collection page and the Hugging Face API both listed 20 items; all 20 PDFs were downloaded and the first page of each read. Verdicts: adopt = at least one idea from the paper is in the ranked list; maybe = plausible but needs something unverified; doesn't transfer = needs training, a big model, or the wrong domain. Reasons come from the abstracts or first page unless the full text is named below.

| # | arXiv id | Title | Verdict | One-line reason |
|---|---|---|---|---|
| 1 | 2305.20050 | Let's Verify Step by Step | doesn't transfer | Needs a trained PRM and large human labelling; the step-checking insight is already policy. |
| 2 | 2311.07445 | Think Before You Speak: Cultivating Communication Skills of LLMs via Inner Monologue | doesn't transfer | Dialogue communication skills; not about checkable reasoning. |
| 3 | 2401.02009 | Self-Contrast: Better Reflection Through Inconsistent Solving Perspectives | maybe | Prompt-only, but several full generations per item; use disagreement only as an abstain signal (I-5). |
| 4 | 2402.06457 | V-STaR: Training Verifiers for Self-Taught Reasoners | doesn't transfer | Trains a verifier with preference data. |
| 5 | 2402.10200 | Chain-of-Thought Reasoning without Prompting | maybe | No training, but needs token probabilities and about k times the generations (I-8). |
| 6 | 2403.09629 | Quiet-STaR: Language Models Can Teach Themselves to Think Before Speaking | doesn't transfer | Continued pre-training. |
| 7 | 2404.03683 | Stream of Search (SoS): Learning to Search in Language | doesn't transfer | Pre-training on search traces. |
| 8 | 2405.06682 | Self-Reflection in LLM Agents: Effects on Problem-Solving Performance | adopt | As an audit rule (I-7): its gains rely on a revealed correct answer (p.3-4). |
| 9 | 2406.06592 | Improve Mathematical Reasoning in Language Models by Automated Process Supervision (OmegaPRM) | doesn't transfer | Training a PRM. |
| 10 | 2406.12050 | Learn Beyond The Answer: Training Language Models with Reflection for Mathematical Reasoning | doesn't transfer | Fine-tuning on augmented data. |
| 11 | 2408.03314 | Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters | adopt | Difficulty-dependent compute allocation (I-1, I-3); the PRM and revision model are not portable. |
| 12 | 2408.06195 | Mutual Reasoning Makes Smaller LLMs Stronger Problem-Solvers (rStar) | maybe | Second 3.8B model plus 32 rollouts; the near-random self-reward finding (p.3) is useful. |
| 13 | 2408.07199 | Agent Q: Advanced Reasoning and Learning for Autonomous AI Agents | doesn't transfer | 70B, DPO, same-model critic, no environment signal here. |
| 14 | 2409.12917 | Training Language Models to Self-Correct via Reinforcement Learning (SCoRe) | doesn't transfer | Reinforcement learning. |
| 15 | 2410.02884 | LLaMA-Berry: Pairwise Optimization for Olympiad-level Mathematical Reasoning via O1-like MCTS | doesn't transfer | RLHF-trained reward model plus tree search. |
| 16 | 2412.06769 | Training Large Language Models to Reason in a Continuous Latent Space (Coconut) | doesn't transfer | Training; needs access to hidden states. |
| 17 | 2501.04519 | rStar-Math: Small LLMs Can Master Math Reasoning with Self-Evolved Deep Thinking | doesn't transfer | Four self-evolution rounds; actual runs used 15 nodes of 4×40GB A100 (p.18). |
| 18 | 2501.04682 | Towards System 2 Reasoning in LLMs: Learning How to Think With Meta Chain-of-Thought | doesn't transfer | Framework and roadmap ending in a training pipeline. |
| 19 | 2501.05366 | Search-o1: Agentic Search-Enhanced Large Reasoning Models | maybe | Uncertainty-triggered retrieval and condensing, but the trigger comes from a 32B reasoning model and the condenser adds little here. |
| 20 | 2501.07301 | The Lessons of Developing Process Reward Models in Mathematical Reasoning | doesn't transfer | About training PRMs; one warning kept. |

Counts: collection total 20; reviewed 20; match. Verdicts: adopt 2 (rows 8 and 11), maybe 4 (rows 3, 5, 12, 19), doesn't transfer 14.

Depth of reading, stated plainly: full or near-full text for Snell (difficulty, results, limitations) and Renze (setup and results); targeted pages for CoT-decoding, rStar, Search-o1, Lessons, Let's Verify, rStar-Math and Agent Q; first page or abstract only for the rest (Think Before You Speak, V-STaR, Quiet-STaR, SoS, OmegaPRM, Learn Beyond, SCoRe, LLaMA-Berry, Coconut, Meta-CoT). Abstract-only verdicts for training methods are safe because the abstract states the training step. I did not test any claim in any paper.

Agent Q is in the collection (row 13) and is also one of the supplied PDFs; it is listed once. The supplied PDF has the same text as arXiv 2408.07199 as far as the first pages and the page count (22) show.

### Other supplied papers (not in the collection)

| Paper | Verdict | One-line reason |
|---|---|---|
| Mem0, arXiv 2504.19413 | adopt | I-4, I-9; vendor-authored, hosted models, adversarial category excluded (p.6-7). |
| Ajuzieogu 2025, long-term memory architectures | doesn't transfer | Numbers inconsistent and unverifiable from the PDF; vocabulary only. |
| Tsoukalas et al., formal proof search (main and supplement) | adopt | I-2, I-3, I-11; model-level results do not transfer. |
| Raiyan et al., arXiv 2606.08728 survey | adopt | I-6, I-10, support for I-1 and I-5. |
| Shojaee et al., arXiv 2506.06941 | adopt | I-1. |
| Zhao and Mahmoud, IEEE Access 2025 | doesn't transfer | Review; only the weak-evaluator point is useful and it is already DE-07. |
| Vaswani et al. 2017; Ye et al. 2603.18387; Zhao et al. 2023 | no new idea | Already in the Codex synthesis; not re-mined. |

Total works: 20 in the collection plus 9 other works (Tsoukalas main and supplement counted as one work) = 29. Adopted: 2 from the collection plus 4 of the other works = 6.

## 6. Things I could not do or did not verify

- Nothing was run on hermes3:3b. No figure in this memo is a measurement of this repo, apart from the one sandbox probe in I-2 and the repo counts read from the branches.
- I did not independently check the authors' replies to critics in Shojaee (p.19-20).
- Several mappings point to files on unmerged branches and to behaviour I read but did not execute; I-4 and I-11 each note an unconfirmed detail.
- Mem0's Table 1 and Table 2 numbers were read from a layout-preserving text extraction of pp.9 and 11.
- The pack is about published research, so it is benign, but the subject list in OQ-8 is still owner-pending; the owner should approve this pack subject before merge. The folder name `knowledge-packs/` is mine; the repo had no committed pack location.
