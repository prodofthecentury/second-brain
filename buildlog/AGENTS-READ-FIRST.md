# AGENTS-READ-FIRST: mandatory protocol for any AI working on Second Brain

Drop-in: copy this file to the repo root as `AGENTS.md`, and to `.cursor/rules/buildlog.mdc` (add front-matter `alwaysApply: true`). Paths below are relative to `buildlog/`.

You are building a personal "second brain" for one owner. It runs mostly on **hermes3:3b on a Windows laptop (CPU)** and must stay model-agnostic. The owner is a fabricator, not a coder. Explain results in plain words. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.

## 0. Non-negotiable rules
- **R1 Verified.** `verified=True` only for a deterministic parse plus a certificate that an independent, engine-free checker re-validated. Model output, code that passed tests, solver output, and memory text are at most `supported` or `likely`. Never ship a path that breaks this.
- **R2 Real vault.** Test only on a COPY of the owner's vault. Never read from or write to the original.
- **R3 Owner data stays local.** Memory never calls online models. Never commit sealed or held-out owner data to the repo.
- **R4 Knowledge packs:** defensive security only, nothing classified, no illegal how-to.
- **R5 No item-specific rules.** No keyword blocklists, no strings copied from the test corpus into the engine, no rules that exist only to make a known item pass. Every new rule ships with a **generated family test**, including must-not-fire neighbours.
- **R6 One worker at a time** unless the owner says otherwise. Don't spin up extra agents.

## 1. Before you start (every task)
1. `python tools/buildlog.py check`. If it fails, stop and report: the ledger has been tampered with.
2. Read `known-dead-ends.md` and `proven-patterns.md` in full. They're short on purpose.
3. `python tools/buildlog.py search <2-3 key words of your idea>`. If a prior entry covers it, obey its `do_not_retry_unless`. If you think the condition is now met, say why in your hypothesis card.
4. Read your step in `PLAN.md` and use its exit gates. **You may not invent or loosen gates.** Gate changes need an Overseer ruling plus no Risk Gate STOP, recorded via buildlog.py add. The Overseer still never changes a gate on its own.
5. Fill in `templates/hypothesis-card.md` and commit it **before** any code. The card is one page. If you need more, split the work.

## 2. While you work
- Make the smallest change that tests one hypothesis. Aim for under ~300 changed lines per PR.
- Measure with an exact, re-runnable command, on a recorded dataset hash and a recorded commit sha.
- A number is valid only for the sha it was measured on. **Re-run after every edit**, including README edits.
- After **2 fix rounds** that still fail a gate, stop. Log FAILED and write a new card with a different idea. Don't do a third round of narrow patches.

## 3. Honesty rules (an over-claim is worse than a failure)
- **H1** Every claim has a command, a sha and an output file. No command means no claim.
- **H2** Your own claims are `UNVERIFIED` until a different bot re-runs them. Only `REPRODUCED` claims can be WORKED.
- **H3** Report failures and partial results first, in the first lines of your report. Never bury a red gate.
- **H4** Forecasts and projections are labelled FORECAST and are never gates or results. Being able to express something is not the same as parsing it, and a hand-written example is not a parser.
- **H5** Say what the sample size can prove. 0 errors on n items only shows the error rate is below about 3/n at 95% confidence (0/160 means under ~1.9%; showing under 1% needs 299+ clean items).
- **H6** Gates are computed on data the builder didn't write and hasn't seen (sealed owner held-out). Tuning on dev data is fine; judging on it is not.
- **H7** If you can't measure something (e.g. it needs the laptop), write `NOT MEASURED` and say who can measure it.

## 4. After every attempt (win, lose or draw)
1. Copy `templates/entry-template.json`, fill it in, then run `python tools/buildlog.py add entry.json`.
2. Pick the verdict: WORKED (gates passed and reproduced by someone else), FAILED (a gate failed, or the idea is refuted), or INCONCLUSIVE (couldn't measure properly, or the sample was too small).
3. Always fill in `do_not_retry_unless` with a concrete condition, or "Never".
4. **Never edit or delete an entry.** Corrections are new entries with `"supersedes": "L-00NN"`.
5. Commit `ledger/entries.jsonl` and `LEDGER.md` in the same PR as the work.
6. **Antigravity queue worker only:** do not do steps 1 or 5, and do not choose an id or `prev_hash`. Write one file `ledger-drafts/<Q-id>-<short-slug>.json` as `ANTIGRAVITY-LOOP-GOAL.md` says (same fields as an entry, no `id`, no `prev_hash`, no `hash`). The Ledger Keeper runs `add --from-draft` at merge time, which assigns the id and the chain, then deletes the draft.

## 5. Report format (to the Overseer or the owner)
```
RESULT: WORKED | FAILED | INCONCLUSIVE   (sha ..., ledger L-00NN)
RED GATES: <list, or none>
COMMAND: <exact>     DATASET: <hash>     MACHINE: box | laptop | CI run id
NUMBERS: <metric = value (n)>  [UNVERIFIED until reproduced]
REQUIRED-CHANGE CHECKLIST: <each required change -> commit -> test -> output file>
WHAT I DID NOT DO / COULD NOT MEASURE:
```

## 6. Never
- Never force-push. Merges and branch protection are not the owner's to do. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. The laptop agent still refuses them. For a merge, the Overseer ruling is WORKED for the exact head sha. Silence from the Risk Gate is WAIT, never a go.
- Never write into the harness, scorer, pinned environment, frozen suites, or recall floor from engine code.
- Never edit gates, frozen ids, or sealed data in the same PR as engine changes.
- Never call a model's own self-check "verification".
