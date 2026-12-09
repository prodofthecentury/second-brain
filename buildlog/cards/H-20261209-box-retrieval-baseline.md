# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-box-retrieval-baseline
- Author bot: Cloud Agent (cursor/box-retrieval-baseline-660b)
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search evaluate_retrieval` -> L-0031, L-0032 (Q-003 kept BLOCKED because `BRAIN_DIR` could resolve to the live vault on the laptop; it has never run). `search speed_benchmark` -> L-0052, L-0056, L-0058..L-0061, L-0063, L-0064 (all laptop, INCONCLUSIVE). Dead-ends checked: DE-17 (no live vault: this is a cloud VM with no owner vault; `BRAIN_VAULT_DIR` is a fresh empty dir under `/tmp`), DE-14, DE-18, DE-20. No QUEUE.md, allowlist, gate, harness or ledger edits. This is NOT Q-003 and NOT a laptop baseline.

## 1. Hypothesis (one sentence)
If we run `python scripts/evaluate_retrieval.py` 3 times and `python scripts/speed_benchmark.py` 3 times (no extra arguments) from a clean detached `origin/master` worktree (`e2a0de64`) on a cloud box, with `BRAIN_VAULT_DIR` set to a fresh, empty `second-brain install` vault under `/tmp`, then each script's output is stable across the 3 runs within the tolerance below.

## 2. Gates (fixed now; no gate is being claimed, this is a stability check only)
- No PLAN.md gate is tested or claimed. Result is at most INCONCLUSIVE / UNVERIFIED, `machine=box`.
- Tolerance (fixed now, reused from Q-006/Q-010 cards, not chosen from data):
  - `evaluate_retrieval.py`: exit code, and every retrieval-quality number (recall@k, MRR, nDCG, expected-atom recall, trap false positives) identical in all 3 runs; if it refuses, the exit code and the stderr text must be identical in all 3 runs. Latency keys, if printed: `(max-min)/min <= 0.20`.
  - `speed_benchmark.py`: `(max-min)/min <= 0.20` on each of `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, `claim_ms`. Invariants `texts=200`, `uncached_vectors=400`, `jobs_enqueued=50`, `jobs_claimed=50`. `uncached_double_embed_ms` recorded, not gated.
- No run may be excluded or replaced.
- Measure: commands above; dataset `docs/retrieval-evaluation-proposed.json` sha256 `dbf9f8bcd325f2df3860c948c73c36fcbcbda6f7f495d269c52de6fc5d7c843e` (90 agent-drafted queries, pending owner review, bound by SHA-256 to atoms in the owner's 78-atom vault, which is not in the repo).
- Sample-size note (H5): n=3 runs on one VM in one session. That can show gross instability, not steady-state timing, and says nothing about the laptop.

## 3. Smallest change that tests it
This card, then 6 run files `buildlog/measurements/box-{evaluate-retrieval,speed-benchmark}-2026-12-09-run{1,2,3}.txt` (provenance header + verbatim stdout/stderr + exit code), plus a ledger draft under `buildlog/ledger/drafts/`. Zero code edits.

## 4. How it could fool us
- Disclosure: one preliminary set of all 6 runs was executed on the same worktree before this card was committed (retrieval: exit 2 x3, identical stderr; speed: exit 0 x3). The tolerance above is copied from the Q-006/Q-010 cards, not tuned on those runs. Those preliminary outputs are not committed and not used; all 6 committed runs are re-run after this card's commit.
- Expected: with an empty vault, `evaluate_retrieval.py` refuses at dataset validation (the 90 queries name atoms that do not exist). "Stable" then means only "refuses the same way", NOT a retrieval-quality number.
- A cloud Xeon VM with fast disk is not the Windows laptop; speed numbers here must never be compared to laptop gates.
- Ollama and `nomic-embed-text` are not installed here; ONNX weights are absent (fallbacks). Any dense number would be impossible regardless.

## 5. Kill condition
If a worktree is not clean, or any run's spread is over tolerance, report it first (H3) and keep INCONCLUSIVE; do not re-run to replace it.

## 6. Note added after the runs (Risk Gate GO-WITH-CHANGES on PR #101 @ 735a214a; sections 1-5 unchanged)
- **Never run these scripts on the laptop without `BRAIN_VAULT_DIR` pointing at a vault COPY.** With it unset or blank, both scripts resolve the REAL vault. `scripts/config.py:198` reads `BRAIN_VAULT_DIR`, and only if it is empty does `:201` fall back to the persisted `vault-path.txt` pointer (then the installed default). `:243` sets `BRAIN_DIR` from that at import time, and `:249`, `:273` and `:275` derive `ATOMS_DIR`, `CHROMA_PATH` and `LEXICAL_INDEX_PATH` from it.
  - `scripts/evaluate_retrieval.py:36` imports those paths. It reads atom files at `:120` (dataset validation), the index manifest at `:126` and Chroma at `:130`. Checked on a decoy (not a real vault): with `BRAIN_VAULT_DIR` unset and a `vault-path.txt` pointing at a decoy vault that held one atom, an audit hook logged `open <decoy>/2-atoms/structured-logging.md`.
  - `scripts/speed_benchmark.py:42` imports `scripts.job_queue`, which imports `scripts.config` (`job_queue.py:22`). That resolves the real vault path and stats it (`config.py:190`). Its SQLite work is redirected to a temp dir (`speed_benchmark.py:51-52`). In the same decoy check it opened nothing inside the vault, but the audit hook cannot see `stat`/`lstat` calls.
  - A fail-closed refusal for both scripts is a separate card and PR (`cursor/bench-scripts-fail-closed-660b`), not this one.
- **The speed "RED on all four keys" result is VM-specific.** The Red-team's own re-run on its VM saw 3 of the 4 spreads under 0.20. n=3 on a shared cloud VM does not settle whether the timings are stable, and none of it applies to the laptop.
- The three retrieval run files had the 143 stderr lines naming 69 vault atom filenames replaced with counts and the untrimmed stderr's sha256. A fresh re-run of the same command on a new VM at `e2a0de6` reproduced that sha256.
