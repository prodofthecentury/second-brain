# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261211-host-stack-plan
- Author bot: Cursor cloud agent
- Area: laptop
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master `6ab91f7` -> 93 entries, 0 problems. `search host stack` -> no entries. `search hardware profile` -> no entries. `search ollama model` -> L-0037 (laptop measurement INCONCLUSIVE; do not retry unless 3 controlled passes with raw arrays), L-0066 (reason-bench needs a local Ollama; not a stack planner). Dead-ends checked: DE-07, DE-11, DE-14, DE-21, DE-22, DE-23. Patterns: PP-06 (this card, gates fixed, max 2 fix rounds), PP-10 (fail closed). Owner R6 override: parallel workers allowed for this push. `buildlog/HALT` is absent on origin/master.

## 1. Hypothesis (one sentence)
If the host stack is chosen by a fixed fit table from detected RAM headroom, CPU cores and GPU memory, preferring Ollama models already installed and only printing an owner-run weight command, then on the generated fit family (seed 20261211, n=48) every too-heavy neighbour is rejected, every socket stays on 127.0.0.1 or does not open, and no vault path is read.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. Network. A socket guard on `socket.socket.connect` and `socket.create_connection` sees no host other than `127.0.0.1`. Covered cases: default plan, `OLLAMA_HOST` not on 127.0.0.1, `HTTP_PROXY`/`HTTPS_PROXY` set, a loopback response that redirects off-box, and `--pull`/`--download`. Loopback paths are only `/api/tags` and `/api/ps`. No cloud host string (`https://`, huggingface, ollama.com, openai, anthropic) in the module.
  2. Downloads. `downloads_executed` is false. `--pull` and `--download` do not fetch weights; they print an owner instruction and exit 2. A safe offer command is `ollama pull <name>` with no URL and no shell metacharacters. No subprocess argv is `ollama` or contains `pull`.
  3. Vault (R2, R3). The module does not import `scripts.config`, `scripts.hardware_profile`, or a vault module. An open-tracer sees no `vault-path`, `0-raw`, `2-atoms`, or `notes` path, and no write.
  4. Fit family (the rule, plus must-not-fire neighbours). Seed 20261211, n=48. Budget B. A model at 0.90×B must not be selected when a model at 0.10×B is the only other installed model. A model at 0.60×B is selected over one at 0.10×B. Fixed neighbours: `hermes3:70b` is not selected when `hermes3:3b` fits; a catalog name whose reported byte size does not fit is not selected; F16 with no byte size is heavier than the Q4 table row and must not pass a budget that only fits the Q4 row.
  5. No Ollama and no GPU still returns a plan: chat unavailable, cross-encoder `builtin:interaction`, no exception. Memory parsers for Windows (byte counts), Linux (`/proc/meminfo` fixture) and macOS (`vm_stat` fixture) each return a positive pair.
  6. `latency` is the string `NOT MEASURED` on every plan. No numeric p95, tok/s, or SLO is emitted.
  7. Exit 0 when the host is loopback or Ollama is simply down. Exit 2 on a non-loopback host, a redirect, or `--pull`/`--download`. A raising memory probe selects no chat model.
- Measure: `python3 -m unittest scripts.host_stack_plan_tests` from the repo root. Dataset: generated family seed 20261211, n=48, plus the fixed neighbours in that file. No vault. Not registered in `scripts/test_all.py` (its suite list is a closed set); this PR does not claim CI runs the file.
- Sample-size note: 0 violations on 48 generated cases only bounds the family failure rate below about 3/48 (about 6%) at 95%. It proves nothing about laptop latency.
- NOT MEASURED (not gates): live laptop RAM, CPU, GPU, tok/s, load time, and cross-encoder p95. Live macOS and Windows probes are not run on this box.

## 3. Smallest change that tests it
New files only: this card, `scripts/host_stack_plan.py`, `scripts/host_stack_plan_tests.py`. No edits to `scripts/hardware_profile.py` (open PR #4) or `tools/measure_laptop.py`. No ledger row (task instruction). Expected size is over the ~300-line aim: detection, the fit table, printed offers, and the socket tests are one hypothesis. PP-10: a bad host, a redirect, or a probe error returns an error and does not pick a model or open another socket.

## 4. How it could fool us
A test that only mocks `urlopen` would miss a raw socket. The guard wraps `socket.socket.connect` and `socket.create_connection`. A family that imported the cutoff from the module would move with a loosened cutoff; the expected winners are hardcoded ratios (0.90 must not win, 0.60 beats 0.10). Table GiB figures are not latency results. `hermes3:3b` is one catalog row, not a settled minimum.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Do not add a ledger row in this PR.

## 6. Open questions for the Overseer (listed, not answered)
1. Is `hermes3:3b` the reference config, or the minimum config, now that there is no fixed laptop spec (OQ-7, owner decision 11 Dec 2026)?
2. PLAN step 10 gates a gain "at laptop latency", and step 6 gates cross-encoder 12-doc p95 ≤ 400 ms on the owner's laptop. How do those gates apply per size tier when the host is no longer one laptop?
3. The shipped brain is fully local: no cloud calls and no external APIs. This program's only network touch is loopback Ollama at 127.0.0.1 (`/api/tags`, `/api/ps`). Optional weight installs are printed for the owner to run, and they are not executed. Whether an owner-initiated weight download counts as "online" is not decided here.
