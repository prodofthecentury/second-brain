# Antigravity /goal prompt (paste everything below the line into Antigravity, starting with /goal)

---
/goal Complete PLAN.md Step 3 (laptop measurement) for the Second Brain repo on THIS Windows laptop, following AGENTS.md and buildlog/ exactly, and do not stop until every item below is verified with real output.

Context: gork's cloud agents are working on PR #9, PR #10 and PR #11 right now. Do NOT touch those branches, the reasoning engine, the harness, the scorer or the sandbox. Your job is measurement on the real laptop, which they can't do.

Steps:
1. Do R2 and R3 from AGENTS.md §6 (`git fetch origin master`; read files from origin/master, never a bare `git pull`), read AGENTS.md, buildlog/AGENTS-READ-FIRST.md, buildlog/known-dead-ends.md, buildlog/proven-patterns.md and PLAN.md Step 3. Search the ledger for prior laptop measurements.
2. Write and commit a hypothesis card for "laptop baseline measurement" on a new branch `antigravity/laptop-measure`.
3. Make a COPY of the owner's vault into a temp folder outside the repo. Never read from or write to the original vault after copying.
4. Write one script `tools/measure_laptop.py` (or .ps1) that records: total and free RAM, CPU model, Ollama version, `/api/ps` output, loaded models, num_ctx, keep_alive, hermes3:3b tokens/sec and load_ms (5 runs, report p50 and p95), nomic-embed-text embed latency p50/p95 for 100 notes, BM25/search latency on the vault copy, and whether hermes3:3b and nomic-embed-text can stay loaded together (OLLAMA_MAX_LOADED_MODELS=2) without swapping. Measure idle and while Ollama is generating.
5. Run it twice. Save raw output to `buildlog/measurements/laptop-<date>.txt` with the exact command, machine info and timestamps. If the two runs differ by more than 20%, mark INCONCLUSIVE and say why.
6. Add a ledger entry with `python buildlog/tools/buildlog.py add` (verdict WORKED/FAILED/INCONCLUSIVE, numbers marked UNVERIFIED until the Overseer re-checks), then `render`.
7. Push the branch (`antigravity/laptop-measure` only; never push to master) and open a PR to master titled "Laptop measurement baseline (Step 3)". Do NOT merge.

Done means ALL of these are true, each shown with real evidence:
- the PR exists and contains the card, the script, two raw output files and the ledger entry;
- `python buildlog/tools/buildlog.py check` passes;
- the original vault was never modified (show its file count and newest modified time before and after);
- the PR description lists every number with the command that produced it, plus anything that failed or couldn't be measured.

If something fails, fix it and retry up to 2 times, then log it FAILED in the ledger with the reason and finish the rest. Never merge, never force-push, never weaken a rule to finish.
