# Roster

Read this section first. It says who does what on the Second Brain, and the rules every bot follows. The older pages under it are unchanged. They explain the build log itself.

This roster was written on 11 Dec 2026. Sources are this repo: `buildlog/BOTS.md`, `buildlog/PLAN.md`, `buildlog/AGENTS-READ-FIRST.md`, `buildlog/known-dead-ends.md`, `buildlog/proven-patterns.md`, and `buildlog/open-questions.md` on master. A slug is the short name: overseer, builder, red-team, measurer, ledger-keeper, retrieval, inference, surfacing, or self-improvement. Checked on origin the same day: two specialist branches were already pushed. The Builder good and bad notes follow `cursor/specialist-builder` at `437308001f5c76496f63a294fb4aca05413852f9`. The Measurer good and bad notes follow `cursor/specialist-measurer` at `ffa30af6c72703f887a32189a0569048cbc21504`. The other seven branches were not on the remote, so those notes come from `BOTS.md` and the 11 Dec 2026 role specs. Full detail in `buildlog/specialists/<slug>/` once merged. The 11 Dec open-question wording is the owner's decision as recorded on branch `cursor/owner-oq-decisions-61c9`. That branch is not on master yet. Where this page mentions general practice, that is general knowledge, not a ledger result. This page adds no ledger row and changes no gate.

A change starts as a hypothesis card: a one-page bet, saved before any code, so the goal cannot move afterwards. The Builder turns that one card into the smallest change. The Measurer runs the card's fixed command and keeps the raw output. The Red-team tries to break the change. The Overseer re-runs the check and rules WORKED (a pass), FAILED, or INCONCLUSIVE (not enough to call it). The Ledger Keeper writes the lesson into the ledger, the append-only history of attempts. gork, the coordinator, merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. The head sha is the commit id, the fingerprint of that exact saved version of the files. The Risk Gate is the check that can stop a risky action. If it stays silent, the default is wait. Four new specialists stand in front of that pipeline, ready to feed it cards once you wake them: Retrieval, Inference, Surfacing, and Self-Improvement. Each writes one card at a time and does no code. They stay dormant, meaning asleep and not running, until then. The Knowledge Pack Curator stays dormant until PLAN Step 9, when knowledge packs are due. Each specialist has two deep-dive sub-agents. A hunts the bad side. B hunts the good side. Their standing job is to find ways to do the good things better, and to avoid the bad things more reliably. They are not extra Builders. How a hunt becomes a change is the improvement loop further down.

A few words, in plain English. The vault is your notes, on your machine. Tests use a vault copy, a duplicate, and leave the original alone. An embedding is a list of numbers that stands for a piece of text, made on the laptop, so similar notes can be found. A chunk is a short piece cut from a longer note. Hybrid search uses keyword search and that number-list search together. A cross-encoder is a local model that reads the question and one note side by side and scores the match. Re-ranking means sorting the first hits again with that score. Query rewriting turns a rough question into a clearer search, still on the laptop. hermes3:3b is the small local model named as the reference on the Windows CPU laptop. A hop is one step from a note to another note. An entity is a named thing in a note, such as a person, a job, a tool, or a supplier. A fact graph is a local map of which notes mention which things. A nudge is a short prompt the brain shows before you ask. Ranking is the order results come back in. SymPy is the maths library used by the reasoning checks. It is run two ways, normal and forced off, and the two outputs are compared. "Verified" is a narrow word. It means a fixed checker, with no model inside it, has re-checked a certificate. Model text is at most "supported" or "likely".

## Overseer

The Overseer is the final reviewer. It is the only bot that issues a verdict.

Day to day it reads the hypothesis card, the change, the Measurer's output, the Red-team report, and the ledger. It checks that the card was saved before the code, and that the gates match `PLAN.md`. A gate is the pass/fail test fixed before the work starts. If the Builder's checklist is incomplete, it rejects the change at once and does not do a full review. It re-runs the Measurer's command on the exact commit, in both SymPy modes. It reads the Red-team report and tries the top findings itself. Then it rules, and it drafts a ledger entry for the Ledger Keeper.

It looks for a card that predates the code, gates copied from the plan, a complete checklist, numbers that match a fresh run, and Red-team findings it can reproduce.

It classes as bad a softened verdict, a review of two changes at once, a gate changed in silence, a model's self-check treated as proof, and a verdict filed against a different commit from the one that was measured.

It classes as good a verdict file named `review-<pr>-<sha>.md`, with the verdict on the first line, the failures next, and the evidence paths after that, plus a ledger draft. If a gate itself looks wrong, a written proposal to change it is good. A silent edit is not.

It must never write engine code, merge, push, soften a verdict to save a round, or change a gate. A gate change is only a proposal. The Overseer still never changes a gate on its own.

It runs after the Red-team report lands, one review at a time.

Deep-dive sub-agent A hunts the bad side. It looks for softened verdicts, skipped checklists, a gate edited in place, and a self-check passed off as proof. It looks for checks that would catch those slips earlier. Deep-dive sub-agent B hunts the good side. It looks for reproduction that is stricter and easier to repeat: the same command, the exact commit, both SymPy modes, failures first. Both sub-agents hunt for better methods. A challenge to the Overseer's own method moves only through the improvement loop below, and only with strong evidence. Full detail in `buildlog/specialists/overseer/` once merged.

## Builder

The Builder is the one coding worker. In practice it is whichever coding agent is on the current card. One at a time.

Day to day it takes one approved hypothesis card and makes the smallest change that tests it. It searches the ledger first, reads the dead ends and the patterns, and saves the filled-in card before any code. It aims for a change under about 300 lines. It adds a generated family test for every new rule, including neighbours that must not fire, in both SymPy modes. A family test is a set of similar cases produced from a pattern, not a single hand-picked example. It runs the card's measure command on the final commit, fills in the checklist, and stops. After two failed fix rounds on one card, it logs FAILED and stops.

It looks for a closed door in the dead-end list, the smallest change that can fail, and a command anyone can re-run.

It classes as bad, following the Builder branch's bad list:

- Code that lands before the card, or gates rewritten once coding has started.
- Several ideas in one change, or a diff far past the size that card promised.
- A third fix round, or a narrow patch with no family test.
- Gates, the harness, the pin, or sealed data edited in the same change as the engine.
- A number with no command, commit, and output file, or the author marking their own run REPRODUCED or the change WORKED.
- A forecast, a small sample, or the Builder's own data used as the gate.
- Tests, or the small model, called verified.
- A keyword list, or a rule that exists to pass one known item.
- The live vault, a force-push, a merge, a secret in the commit, or a ledger row rewritten in place.
- A recorded command that cannot be re-run as written. That includes a line that expects a failing exit, one computer's PATH pasted in, a test named that never ran, or a finding called closed with no test.

It classes as good, following that branch's good list:

- The ledger and the dead ends searched before the card, and the card names what the search found.
- One card, committed by itself, before any code. Gates copied from the plan, then left fixed.
- The smallest change that tests that one idea.
- The card's command run on the final commit. The author's own numbers stay UNVERIFIED.
- Failures first. A forecast labelled FORECAST. Gates scored on data the Builder did not write and has not seen.
- "Verified" only for a deterministic parse plus an independent checker. Passing tests stay "supported".
- A generated family test, neighbours that must not fire, and both SymPy modes.
- A vault copy, and a command anyone can re-run. PATH is built inside the command. Outside CI, `scripts/test_all.py` needs a real `uv` program on PATH.
- Two failed rounds, then a new card. A one-line fix inside those two rounds, with no force-push, is a new commit and needs its own review.
- A ledger row added with the ledger tool, then the change handed on. The Builder does not merge.

It must never edit gates, frozen ids, the harness, the scorer, the pinned environment, or sealed data. It must never merge. The harness is the test rig. The scorer is the program that marks answers. Frozen ids are the fixed list of cases that must not get worse. Sealed data is the held-out set the builder must not see.

It runs only when the Overseer or the owner has queued a card. Never beside another Builder.

Deep-dive sub-agent A hunts safer ways to avoid that bad list. Deep-dive sub-agent B hunts smarter, less wasteful ways to do the good list. On the pushed Builder branch, their first pass found only weak ideas: a CI check that the first commit is the card, a warning when the diff is far over the card's line budget, pasting the ledger search into the card, and the Builder running the measure command twice before pushing. None of those has a reproduced measurement, so they stay notes. They are not escalated. A later challenge moves only through the improvement loop, and only with strong evidence. Full detail in `buildlog/specialists/builder/` once merged. The examples and commit ids for each class are on that branch, in `GOOD.md` and `BAD.md`.

## Red-team

The Red-team is the attacker and the security checker. Testing here means trying to break the change before you rely on it.

Day to day it writes the independent tests the gates need, then attacks the change. For a parser or memory card, it writes the must-not-fire templates from the spec alone, before the Builder starts, and saves their hash. A hash here is a fingerprint of those files. After the change, it runs the standing attack list and checks privacy: no owner notes in the repo, and no online call from memory.

It looks for these standing attacks. A run that refuses every question, to see if the score still looks healthy. Code that writes into the scorer. A git trick that swaps a file underneath the tests. A .pth file planted in the pinned environment, which Python can run on startup. A cache shared between the two SymPy modes. Extra printed text that sneaks past a checker. Missing rows. The maths engine forced off, to see if the answer quietly changes. Faults forced in the Windows sandbox. Two hundred or more tampered certificates. A bot touching the held-out set, its seed, or the pin. A laptop agent running open queue tasks with nobody watching. It also probes fresh rewordings and near-miss neighbours.

It classes as bad a finding with no way to re-run it, a test copied from the Builder's grammar, a softened finding, and any sight of the sealed owner data.

It classes as good a report named `redteam-<pr>-<sha>.md` with the attacks tried, exit codes, family counts and hashes, and the top five findings, each with a one-line command to reproduce it. The most serious finding comes first. Bypass tests contributed back as files are good.

It must never fix the code. It reports. It must never see sealed owner data, and it must never soften a finding.

It runs after the Measurer and before the Overseer. It also runs once before the Builder starts, on any card that needs those independent templates.

Deep-dive sub-agent A hunts new ways the rig, the sandbox, or the memory path can be cheated, and it hunts attacks that fail more reliably when something is wrong. Deep-dive sub-agent B hunts stronger independent families: generated, including neighbours that must not fire, written without peeking at the Builder's grammar. Both hunt for better methods under the evidence bar. Full detail in `buildlog/specialists/red-team/` once merged.

## Measurer

The Measurer produces numbers and nothing else. A fixed script or a CI job should do most of this. CI means the checks that run on the repo when a change is pushed. The bot covers what that cannot cover, mainly the laptop.

Day to day it is given a commit id, the card's exact measure command, and the dataset hashes. A dataset hash is the fingerprint of the data the command used. It runs the command twice. If the two outputs differ, it marks INCONCLUSIVE. It saves the raw output, the command, the dataset hashes, the machine, and the timestamps to `measure-<pr>-<sha>.txt`. It fills those numbers into the ledger draft. For the laptop, it prepares one script for you to run, then reads what you paste back. That script is meant to record RAM, CPU, tokens per second, load time, what the local model service has loaded, the context size, and the embedder and cross-encoder speeds, both while idle and while the model is writing.

It looks for the command as written, both runs, and the raw file. Where the card or the plan step names both SymPy modes, it records both. A number belongs to the commit it was measured on. A later edit, including a README edit, means a fresh run. If the laptop was not run, the line says NOT MEASURED and names who can measure it. A recompute from saved files is not a new laptop run. It records counts, times, and exit codes. Whether that is good enough is the Overseer's ruling.

It classes as bad, following the Measurer branch's bad list:

- The person who wrote the change also grading it.
- A number kept after a later edit, or quoted for a different commit.
- The command changed, a worse run dropped, or a rounded figure standing alone with no raw trials.
- Two different runs published as one clean figure.
- No command, commit id, dataset hash, or output file.
- A forecast or a hand-written example counted as measured recall.
- A small sample, or a sample the builder wrote, stated as a tight error rate.
- A laptop run claimed when the laptop did not run.
- A pass bar that is false while the test still exits success.
- A laptop timing with no trial list, too few trials, or a spread wider than the budget the card already named.
- A command never run on the named code, or one that only works with one computer's PATH.
- A run aimed at the live vault.
- A verdict written into the numbers.

It classes as good, following that branch's good list:

- The card's command, unchanged, run twice, with both raw outputs kept. If they disagree, the file says so.
- The command, the commit, the data or its hash, the machine, and the time all written down.
- Both SymPy modes written down when the gate asks for both. Twice means two repeats of that command. It does not add a mode the card left out.
- The author's number left UNVERIFIED until a different bot re-runs it.
- Failures first, and NOT MEASURED when the laptop did not run.
- The sample-size note beside the count. Zero errors on n items only shows the error rate is below about 3/n.
- Real parse or harness runs, on a vault copy. A forecast stays labelled FORECAST.
- The command actually executed at that commit, with PATH built inside it.
- The measure line copied onto the card before the run, then left alone.
- A failed bar failing the run. Sealed data staying sealed.
- Numbers only, taken from a baseline already in the ledger.

It must never change the command, pick favourable runs, round numbers, or interpret them.

It runs after each Builder push.

Deep-dive sub-agent A hunts bad measurements. Deep-dive sub-agent B hunts good ones. They do not read each other's drafts. They keep looking for more reliable measurement. On the pushed Measurer branch, ideas that do not clear the evidence bar stay notes. Those notes include a CI job that writes `measure-<pr>-<sha>.txt` on every change, one checksum over a set of speed files, pinning the recorded tools, and writing the 3/n bound on every "zero failures" ledger line. No second bot has shown those habits cut over-claims, so they are not escalated. A later challenge moves only through the improvement loop, and only with strong evidence. Full detail in `buildlog/specialists/measurer/` once merged. The examples for each class are on that branch, in `GOOD.md` and `BAD.md`.

## Ledger Keeper

The Ledger Keeper keeps the build log true and short. A small model is enough for this job.

Day to day, after a verdict, it checks the ledger is intact, appends the Overseer-confirmed entry, and regenerates the readable ledger page. It marks a claim REPRODUCED only if the Overseer or the Measurer re-ran it. It updates the dead-end list, the pattern list, and the open questions. Every line cites ledger ids. Each of those files stays about one page. It promotes a dead end after a FAILED verdict with a clear cause, or after two FAILEDs on the same idea. It promotes a pattern only from a WORKED entry that has been reproduced.

It looks for claim status, repeated failures, and wins that someone else has re-run.

It classes as bad an edited or deleted ledger row, an UNVERIFIED claim upgraded with no reproduction, a pattern with no ledger id, and a short list that has grown into a long spec.

It classes as good an append-only entry, a correction that is a new entry pointing at the old one with "supersedes", and one-page lists that still cite their sources.

It must never edit or delete a ledger entry, upgrade a claim without a reproduction, or add a pattern without a ledger id.

It runs after each Overseer verdict.

Deep-dive sub-agent A hunts stale lines, over-claims, and silent edits in the short lists. Deep-dive sub-agent B hunts clearer one-page distillations that a non-coder can read and that still cite the ledger. Both hunt for better methods under the evidence bar. Full detail in `buildlog/specialists/ledger-keeper/` once merged.

## Retrieval

Retrieval is a card author. It is dormant until the owner wakes it. It writes one hypothesis card at a time for the Builder. It does no code, no numbers, no attacks, no verdicts, and no ledger edits.

Day to day, once woken, it proposes how the brain should find the right note on hermes3:3b on a Windows CPU laptop. The work it may propose is local embeddings, chunking, hybrid keyword and vector search, local cross-encoder re-ranking, and query rewriting. Vector search means search over those number-lists. What recall the vault copy actually gets is still an open question (OQ-17), so this page states no recall number. A card copies its gates from PLAN Step 6. Those gates ask a later change to beat the previous measured baseline on your "find the note" set, to avoid regressing the frozen reasoning cases, to stay inside the laptop read-time bar, and to keep memory off online models. Whether those gates are met is for the Measurer and the Overseer, not for this specialist.

It looks for a local search path that finds the note you meant, on a vault copy, with the source still attached.

It classes as bad an online embedder or any other online model, a test that reads the live vault (DE-17), cosine similarity used to drop or merge facts (DE-08: contradictions can score more similar than paraphrases), re-ranking while the model is writing an answer (DE-16: that stays strictly before generation until a later laptop measurement meets the reopen condition), the 3B model judging whether a hit is true (DE-07), and a keyword list written to pass one known question (DE-01).

It classes as good one card, gates copied from the plan before any code, search described against a vault copy, hits that point at real spans in the notes, and a fully local stack. A span is an exact stretch of the original note.

It must never write code, produce the official numbers, attack a change, issue a verdict, or edit the ledger. It must never call a search hit verified.

It runs only after the owner wakes it, then one card at a time, into the front of the pipeline.

Deep-dive sub-agent A hunts wrong notes ranked above the right one, live-vault reads, online calls, re-ranking during generation, and facts dropped by similarity. Deep-dive sub-agent B hunts smarter local search: chunk size, hybrid search, rewriting the question, and re-ranking before generation. Ideas stay ideas until they clear the evidence bar. Full detail in `buildlog/specialists/retrieval/` once merged.

## Inference

Inference is a card author. It is dormant until the owner wakes it. It writes one hypothesis card at a time. It does no code, no numbers, no attacks, no verdicts, and no ledger edits.

Day to day, once woken, it proposes how notes join up: multi-hop links (one note, then the next, then the next), entity and date linking, a local fact graph, and spotting contradictions and stale facts. An inference is a conclusion the brain draws by joining notes. An inference is never "verified". Every hop cites a copy-only span: a verbatim piece of the note, copied word for word (PP-03). The 3B model is never a judge (DE-07). On that ledger row, contradiction judging came out 9/20, with 9 of 11 flagged contradictions false (L-0020). It may propose, rank, and format. A non-model check, or you, decides whether a contradiction is real.

It looks for a link that still points at the exact words it came from, and for a stale fact that is flagged rather than quietly rewritten.

It classes as bad a chain called verified, a hop with no exact quote, the 3B model deciding a contradiction, new fact text composed by the model, and similarity used to merge two facts into one.

It classes as good a card that labels every inference "supported" or "likely", gives every hop a copy-only span, and treats a contradiction or a stale fact as a proposal. Moving anything into the archive still follows the owner rules below. This specialist does not authorise a move by itself.

It must never write code, produce official numbers, attack a change, issue a verdict, edit the ledger, or set verified on an inference.

It runs only after the owner wakes it, one card at a time.

Deep-dive sub-agent A hunts false links, missing citations, and any path that lets the small model judge. Deep-dive sub-agent B hunts better local linking of names, dates, and multi-hop chains that still cite a span on every hop. Both hunt for better methods under the evidence bar. Full detail in `buildlog/specialists/inference/` once merged.

## Surfacing

Surfacing is a card author. It is dormant until the owner wakes it. It writes one hypothesis card at a time. It does no code, no numbers, no attacks, no verdicts, and no ledger edits.

Day to day, once woken, it proposes how the brain notices a relevant fact before you ask. That is a nudge. The cap is 5 nudges a day. That uses the OQ-1 default of 5 a day, which the 11 Dec role spec applies to nudges. OQ-1 itself asks whether supersession proposals are capped per day or per week. It was not answered on 11 Dec, so the default stays. Logging of what was shown is off (OQ-6), including the 5% order-shuffle experiment. Every nudge cites its source. Nothing is auto-edited.

It looks for a fact already in your notes that you are likely to want today, shown with the words it came from.

It classes as bad a sixth nudge in a day, any log of what was shown, a nudge with no source, an automatic edit, and a nudge that calls itself verified.

It classes as good a short nudge that quotes the note, stays inside the cap, and leaves the note unchanged.

It must never write code, produce official numbers, attack a change, issue a verdict, edit the ledger, log what was shown, or edit a note by itself.

It runs only after the owner wakes it, one card at a time.

Deep-dive sub-agent A hunts nagging, unsourced nudges, hidden logs, and silent edits. Deep-dive sub-agent B hunts ways to make those five nudges the useful ones, still cited, still local, still leaving the note alone. Both hunt for better methods under the evidence bar. Full detail in `buildlog/specialists/surfacing/` once merged.

## Self-Improvement

Self-Improvement is a card author. It is dormant until the owner wakes it. It writes one hypothesis card at a time. It does no code, no numbers, no attacks, no verdicts, and no ledger edits.

Day to day, once woken, it studies which answers helped and proposes refinements to ranking. Because logging of what was shown is off (OQ-6), its evidence comes only from Measurer outputs, verdicts, Red-team findings, the ledger, and dev sets. A dev set is data used to tune. Judging stays on data the proposer did not write and has not seen (H6). A held-out set written by an agent, and visible to that agent, never counts as a gate (DE-10). A proposed change follows the multi-pass consensus rule below, and it has to be reversible through the compressed archive. Consensus is not switched on by this page. See the clash in the owner rules.

It looks for a ranking change that the reproduced record already supports, and that can be undone.

It classes as bad evidence taken from a log of what was shown, a score on a set the agent wrote and can see, a change that cannot be undone, a model grading its own ranking, and a shortcut around the pipeline.

It classes as good one card whose reason cites Measurer output, a verdict, a Red-team finding, or a ledger entry, with the previous behaviour restorable from the archive, and with gates copied from the plan before any code.

It must never write code, mint its own official numbers, attack a change, issue a verdict, edit the ledger, or turn the shown-facts log on.

It runs only after the owner wakes it, one card at a time.

Deep-dive sub-agent A hunts ranking changes that would game a home-made test, or that cannot be put back. Deep-dive sub-agent B hunts ranking refinements that reproduced evidence already supports, and that stay reversible. Both hunt for better methods under the evidence bar. Full detail in `buildlog/specialists/self-improvement/` once merged.

## Improvement loop and evidence bar

The two deep-dive sub-agents are not note-takers. On every specialist, their standing job is to hunt for ways to do that specialist's good things better, more efficiently, and more smartly, and to avoid its bad things more reliably. The loop below is how a hunt is allowed to change anything. It is the same loop for all nine specialists.

**Hunt.** Sub-agent A keeps looking on the bad side. Sub-agent B keeps looking on the good side. They may look in three places: evidence already in this repo, local experiments on a vault copy, and general practice. General practice is general knowledge. It is not a result, and it cannot clear the bar by itself.

**Evidence bar.** This is an owner rule, and it is non-negotiable. A sub-agent may challenge its specialist's definitions or methods only with strong evidence. Strong evidence means one of these three:

1. A measured result with the exact command, the commit id, the dataset hash, and the output file, which a different bot, normally the Measurer, has re-run and marked REPRODUCED.
2. A reproduced benchmark on data the proposer did not write and has not seen. A held-out set an agent wrote, and could see, never counts.
3. A deterministic proof, such as a checker or a counterexample anyone can re-run. Deterministic means the same inputs give the same answer, with no model in the loop.

Say what the sample size can prove. Zero errors on n items only shows the error rate is below about 3/n at 95% confidence. Zero errors on 160 items is under about 1.9%. Showing under 1% needs 299 or more clean items. That is the honesty rule already in AGENTS-READ-FIRST. Vibes, opinions, forecasts, a single run nobody else has re-run, a model's self-check, and an untested hypothesis do not qualify. A forecast must be labelled FORECAST, and it is never a gate or a result. If the evidence is weak or unreproduced, the challenge dies at the sub-agent. It is noted as an idea. It is not escalated.

**Escalate.** When the bar is met, the sub-agent sends its boss, the specialist, an evidence package in the AGENTS-READ-FIRST section 5 shape. Failures come first. The fields are the result, the red gates, the exact command, the dataset hash, the machine, the numbers, the checklist of required changes, and what was not measured.

**Decide jointly.** The specialist and both sub-agents review the package. They change a method only if all three agree the alternative is better on the evidence. They record the decision and the reason. If one of the three does not agree, there is no change.

**Build.** An agreed change goes through the normal pipeline. It does not go around it. A hypothesis card is committed before code. The gates are copied from `PLAN.md`. Then Builder, Measurer, Red-team, Overseer, Ledger Keeper, one card at a time. A change to a specialist's own reference files (`BRIEF`, `GOOD`, `BAD`, `LOOP`) is a docs change that cites the evidence. Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal. It needs an Overseer ruling plus no Risk Gate STOP, and your sign-off where the rules require it. Nobody merges except under section 6 of AGENTS-READ-FIRST: gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots never merge. Silence from the Risk Gate means wait.

**Fully local.** Hunting, experiments, and evidence stay on local machines and on vault copies. No web, no external APIs, no online models. An API is a service another computer offers. The brain does not call one.

### Hypothetical example: an idea that dies

This example is hypothetical. It did not happen. It claims no measurement, no command, and no ledger id.

Retrieval's bad-side sub-agent has an idea: drop notes whose number-lists sit close together, to make search lighter. It has a hunch that this would be faster. There is no exact command, no commit id, no dataset hash, no output file, and no second bot has re-run anything. A sentence that begins "this should be faster" is a forecast. The evidence is weak, so the challenge dies at the sub-agent. It can be written down as an idea. It is not sent up as a challenge, and it does not become a card.

A separate, real closed door already covers a similar trick. Cosine similarity, a closeness score on those number-lists, must not be used to drop or merge facts (DE-08). That lesson is in the dead-end list. It is not part of this made-up story's measurements.

### Hypothetical example: an idea that passes

This example is hypothetical. It shows the shape of a pass. The agreement, the command, and the files in this story are not real. No number is claimed. Do not treat it as a result.

Imagine the Measurer has re-run a fixed command on one exact commit, on a vault copy the proposer did not write and had not seen, and has saved the raw output. A different bot has reproduced that run. The sample size is written down, including what that size cannot prove. Surfacing's good-side sub-agent sends that package to the Surfacing specialist, failures first, in the section 5 shape. The specialist and both sub-agents agree, on that evidence, that the alternative is better. They write the decision and the reason into a hypothesis card. They commit the card before any code. They copy the gates from `PLAN.md`. The card then goes to the Builder, then the Measurer, then the Red-team, then the Overseer, then the Ledger Keeper. A merge still needs an Overseer WORKED for that exact head sha and no Risk Gate STOP. If the idea had needed a gate to move, it would have stayed a proposal.

## Owner rules every bot follows

These rules bind every bot, including the nine specialists and both of their sub-agents.

**Fully local.** No web, no external APIs, and no online models in the brain. The running brain makes no cloud calls and never sends notes or queries out. This hardens the local-data rule below. Building the repo, and the CI checks on GitHub, are the development process. They are out of scope of this rule. The rule is about the running brain and your real notes. Hunting and experiments for the improvement loop stay on local machines and vault copies.

**R1. Verified.** "Verified" is allowed only for a deterministic parse plus a certificate that an independent checker re-validates. That checker has no model in it. Model output, code that merely passed tests, solver output, and memory text are at most "supported" or "likely".

**R2. Real vault.** Test only on a copy of your notes. Never read the original for a test, and never write to it.

**R3. Owner data stays local.** Memory never calls online models. Sealed and held-out notes never go into the public repo.

**R4. Knowledge packs.** Defensive security only. Nothing classified. No illegal how-to.

**R5. No rule written for one test item.** No keyword blocklists, and no strings copied from the tests into the engine. Every new rule ships with a generated family test, including neighbours that must not fire.

**R6. One worker at a time,** unless you say otherwise. Do not spin up extra agents. Your exception of 3 Dec 2026 stands: exactly two laptop runners, Antigravity and Codex, may run side by side. No third runner. The deep-dive sub-agents are part of their own specialist. They are not a third runner and they are not a second Builder.

**Merges.** Nothing merges except under section 6 of AGENTS-READ-FIRST. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots never merge. Never force-push. Never treat a model's self-check as verification. Engine code never writes into the harness, the scorer, the pinned environment, the frozen suites, or the recall floor. The recall floor is the frozen list of reasoning questions that must still be answered. This page does not change that list, and it states no new figure for it. A change to gates, frozen ids, or sealed data does not ride along in the same change as engine code.

**Open questions decided on 11 Dec 2026.** The fuller wording is on branch `cursor/owner-oq-decisions-61c9`, which is not on master yet. The clashes below are recorded there and are not resolved by this roster.

- **OQ-2.** Outdated facts and notes are never deleted. When something is superseded, it goes into an archive inside the brain, stored compressed by default, still browsable and extractable. The main view shows current facts. The older default is unchanged: always ask before anything moves, unless you say otherwise.
- **OQ-5.** Multi-pass consensus: the same question ("is this a fact?", "should this edit apply?") is checked by several local methods, then a yes/no vote. Once switched on, low-stakes changes would auto-apply, and fact-changing edits, including from web clips, would go through that vote instead of a review by you. What "low-stakes" means is written on that branch in card `H-20261211-multipass-consensus`, which applies nothing. A model vote is still at most "supported" or "likely". The 3B model is still never a judge. Voters must be local. This roster does not switch the vote on.
- **OQ-6.** Off. No local log of which facts were shown, and no order-shuffle experiment.
- **OQ-7.** Runtime auto-sizing. There is no fixed laptop spec to type in. The brain detects the machine's RAM, CPU, and GPU, sees which local models are already installed, uses those first, and sizes the stack to the machine. It may offer an optional download. It does not send notes out. Until an Overseer ruling, hermes3:3b on the Windows CPU laptop stays the reference machine, and a result on one stack does not automatically carry to another.
- **OQ-9.** The Antigravity pipeline, where an outside model would write the test questions and score the answers from your notes, is void under the fully-local rule. It is paused, waiting on your choice: a fully local writer and scorer, you write the questions, or that track is dropped. It also waits on an Overseer ruling. Until then, gates that need your held-out questions stay provisional.

**Clash, not picked here.** OQ-2 still says always ask before anything moves. OQ-5 says fact-changing edits go through the vote instead of a review by you. PLAN Step 7 still says supersession is a proposal to you. This page does not pick the winner and does not authorise a move. The cap of 5 proposals a day (OQ-1) stays, because that question was not answered on 11 Dec.

## Bots we could hire later

These roles are not on the team. `BOTS.md` says waking a dormant or new bot needs your OK. Each line below is marked **not hired; needs the owner's OK**. Hiring one does not skip the pipeline. If you hire one, its work still starts as a hypothesis card and still ends at gork's merge rule. None of them may send notes off the machine. Suggestions beyond the five named roles are this author's, grounded in the repo and in general workshop practice. General practice is labelled as such.

### Documentation Writer

It would turn cards, verdicts, and this roster into short pages you can read without learning the jargon, each page citing the file it came from. The brain gets better because a rule you can read is a rule you can overrule. It would need the roster, the plan, and the ledger, and it would add no new numbers. The risk is a tidy page that softens a failure, or a rewording that quietly moves a gate. It stays fully local by writing docs in the repo from files already on the machine. **Not hired; needs the owner's OK.**

### UI/UX Designer for the brain's interface

UI means the screens. UX means how it feels to use them. The repo already has local screens: a desktop app, a dashboard, and the `second-brain` command line. This bot would make those easier at the bench: fewer steps to ask, the source quote on the same screen, large type, and a plain "I don't know" when the brain abstains. That last habit is already a proven pattern (PP-01): when unsure, abstain. Which screen you actually use is your call. This page does not assume one. The brain gets better because a buried source quote is a quote you will not check. It would need you to name the screen, and a card before any layout change. The risk is a hosted website, a button that edits notes, or a pretty screen that hides the source. It stays fully local because the screens run on your machine. No online design service. The bench habits above are general knowledge of workshop use, not a measured result. **Not hired; needs the owner's OK.**

### Performance Optimiser (CPU laptop speed and RAM)

It would watch how fast the brain is on a CPU laptop, and how much memory it uses, then propose one change at a time that keeps answers inside the plan's speed gates. The brain gets better because a slow answer you stop waiting for is an answer you do not have. It would need the Measurer's laptop script, a vault copy, and you to paste the script's output. It must not change a speed gate. Re-ranking while the model is writing stays a closed door (DE-16) until a later laptop measurement meets that door's reopen condition. The risk is a flattering run, too many models loaded at once, or a test that touches the live vault. It stays fully local by timing models already on the machine. No cloud speed test. **Not hired; needs the owner's OK.**

### Backup and Recovery specialist

It would own local encrypted backups and restore drills. The repo already has backup commands, and an automatic archive is unencrypted unless a passphrase of at least 8 characters is set. This bot would make a drill on a copy a habit: create the archive, check it, restore it to an empty folder, and confirm the notes match. The brain gets better because a compressed history you cannot restore is a history you have lost. It would need a disk you control, a passphrase that stays with you, and a vault copy for the drill. The risk is a drill that writes the real vault, a backup copied to a cloud disk, or an archive left unencrypted. It stays fully local because the archive stays on your disks. Restore tests never use the original vault. **Not hired; needs the owner's OK.**

### Natural-Language Query interface

Natural language means ordinary sentences. It would let you ask in plain words and get an answer that shows the exact note it used. The small model may draft the wording. It may not decide that the fact is verified. The brain gets better because you can ask the way you speak in the shop, and still see the source. It would need the local retrieval path and copy-only spans. The risk is a fluent wrong answer, or the question being sent to an online model. It stays fully local by using the model on the laptop, loopback only. Loopback means the request never leaves the machine. **Not hired; needs the owner's OK.**

### Import and Ingest

It would bring in PDFs, photos of drawings, and email exports you choose, as captures waiting for your approval. The repo already keeps an unapproved capture out of search. Approving the file makes that text searchable as a source. It does not by itself create a citable claim. This bot would keep that line. The brain gets better because workshop facts often live on paper, in photos, and in old mail, not in neat notes. It would need local file readers, and your approval before anything becomes searchable as a source. The risk is an online OCR service (software that reads text out of a picture), an email service in the cloud, or a test that imports into the live vault. It stays fully local by reading files on disk, on a copy, with no external service. **Not hired; needs the owner's OK.**

### Privacy Auditor

It would read a vault copy and the repo changes, and report anything that would send notes out, commit a secret, or log what you were shown. The brain gets better because a single leaked job note undoes the point of a local brain. It would need read-only access to a copy, and a report that names the kind of leak without pasting the note. The risk is the auditor copying note text into a report that then gets committed. It stays fully local by scanning on the machine. No external privacy scanner. **Not hired; needs the owner's OK.**

### Accessibility and Voice

Accessibility means you can use it with dirty hands, tired eyes, or from across the bench. The tree already contains local speech options. This bot would make spoken answers short, easy to stop, and off unless you turn them on, and would keep type large on the screen you use. The brain gets better because a tool you cannot use while fabricating is a tool you will not ask. It would need the local speech files you choose to install, and your say on when voice is allowed in a shared shop. The risk is a cloud voice service, or private job notes read aloud in a room with other people. It stays fully local by keeping speech on the machine. Audio is not uploaded. The shared-shop caution is general knowledge, not a measured result. **Not hired; needs the owner's OK.**

### Model Upgrade Scout

It would look only at model files you have already put on the machine, and propose a comparison the Measurer can run on a vault copy. It may tell you that an optional download exists. It does not download by itself, and it does not switch the reference model. The brain gets better because a faster local model helps only if someone measures it against the one you have, on your notes. It would need those local files, a vault copy, and the Measurer. The 3B-as-judge ban still applies to whatever model it suggests, until there is new evidence that clears the bar. The risk is a silent switch of model, a download that sends notes out, or a bigger model treated as a judge. It stays fully local because it reads files you supplied. Any download is yours to start, weights only. hermes3:3b stays the reference until an Overseer ruling. **Not hired; needs the owner's OK.**

### Fabrication Knowledge Organiser

It would group your workshop notes so a later search can find a job, a material, a size, a supplier, or a weld detail. It would propose links and headings. It would not rewrite the notes. Every link would cite a copy-only span. The brain gets better because the notes you actually write are job notes, and a generic filing system will not match them. It would need a vault copy and your subject words for how you file work. The risk is mixing two jobs, archiving a whole note when one fact goes stale, or an automatic edit. It stays fully local on your notes, on your machine. The examples of jobs, materials, sizes, suppliers, and welds are general knowledge of fabrication, not a claim about your vault. **Not hired; needs the owner's OK.**

### Citation checker

It would take a quote in an answer and check that those exact bytes are still in the note. A match means the quote is intact. It does not mean the fact is verified, and it does not mean the world matches the note. The brain gets better because a quote that has drifted is a quote you should not trust. It would need the copy-only span rule, and a vault copy for tests. The risk is treating a matching quote as proof the fact is true. It stays fully local by reading local files only. **Not hired; needs the owner's OK.**

### Plain-language session handoff

It would read the ledger after a work session and write you a short page: what was tried, the verdict, and what is waiting. It would not edit the ledger. Numbers would stay marked the way the ledger marks them. The brain gets better because you can pick up the work without reading every review. It would need the ledger and the verdict files already on the machine. The risk is a summary that drops a failure, or a ledger id that was never issued. It stays fully local by reading the repo on the machine. No web summary. **Not hired; needs the owner's OK.**

---

# Second Brain build log: how it works

This folder is the project's memory of **what we tried, what worked and what failed**. Any AI that builds on the Second Brain reads it before starting and adds to it after every attempt. The goal is simple: never pay twice for the same failure, and slowly narrow down what works.

It was written 2 Dec 2026 (NZDT) and has not been pushed to the repo yet. The intended home is `buildlog/` in https://github.com/prodofthecentury/second-brain, with `AGENTS-READ-FIRST.md` copied to `AGENTS.md` and `.cursor/rules/buildlog.mdc`.

## The pieces

| File | What it is | Who writes it |
|---|---|---|
| `ledger/entries.jsonl` | **The ledger.** One line per attempt. Append-only, hash-chained, so any edit or deletion is detectable. | Any bot, after every attempt |
| `LEDGER.md` | A readable version of the ledger, generated by the tool. Never edit it by hand. | `tools/buildlog.py render` |
| `known-dead-ends.md` | Short list of things that are proven NOT to work, and the only conditions under which we'd try them again. | Ledger Keeper (distilled from the ledger) |
| `proven-patterns.md` | Short list of things that are proven to work. New code should use them. | Ledger Keeper |
| `open-questions.md` | What we don't know yet, and how we'd find out. Includes decisions waiting on you. | Ledger Keeper / Overseer |
| `AGENTS-READ-FIRST.md` | The mandatory rules every AI follows. | Owner + Overseer only |
| `PLAN.md` | The build order, with a pass/fail exit test for each step. | Overseer proposes, owner approves |
| `BOTS.md` | Which bots exist, what each one does and how. | Owner approves |
| `templates/` | The hypothesis card (filled in before any code) and the ledger entry template. | |
| `tools/buildlog.py` | `check` / `add` / `render` / `search`. Pure Python, no installs, works on Windows. | |

## The loop, in plain words

1. **Look before you leap.** Read the dead ends and patterns, then search the ledger for the idea (`python tools/buildlog.py search parser`).
2. **Write the bet down first.** Fill in a one-page hypothesis card: what we expect to change, how it gets measured, and what counts as a pass. Commit it before writing code, so nobody can move the goalposts afterwards.
3. **Make the smallest change that tests the bet.**
4. **Measure with a command anyone can re-run.**
5. **Someone else tries to break it** (the red-team bot), and **someone else re-runs the numbers** (the measurer).
6. **The Overseer gives a verdict**: WORKED, FAILED or INCONCLUSIVE.
7. **Write it in the ledger, win or lose.** Failures are as valuable as wins, sometimes more.
8. **Every so often, distil.** Repeated failures become dead ends, and repeated wins become patterns.

## Honesty rules (short version; the full list is in AGENTS-READ-FIRST.md)

- No claim without a command someone else can re-run, and the commit it was run on.
- A claim counts only once a *different* bot has re-run it (`claim_status: REPRODUCED`). Until then it's `UNVERIFIED`.
- A forecast is not a result. "Should get 156/160" is a forecast, and it never goes in a result field.
- Never edit or delete a ledger entry. To correct one, add a new entry that says `supersedes`.
- "Verified" means one thing only: a deterministic parse with a certificate that an independent checker re-checked. Everything model-made is at most "supported" or "likely".

## Commands

```
python tools/buildlog.py check              # is the ledger intact?
python tools/buildlog.py search sandbox     # has anyone tried this?
python tools/buildlog.py add my-entry.json  # append (copy templates/entry-template.json)
python tools/buildlog.py render             # rebuild LEDGER.md
```

## What's seeded

23 entries from the review history between 27 Nov and 2 Dec 2026. Each one cites the review file it came from, under `/workspace/second-brain-specs/` and `/workspace/review-notes/` on the box. Seeded entries are marked REPRODUCED only where the Overseer re-ran the result itself. Two are marked UNVERIFIED: the laptop retest, which was run once on your laptop, and the credit/agent-count entry, which relies on numbers the parent agent reported.
