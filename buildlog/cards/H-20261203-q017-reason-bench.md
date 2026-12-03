# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q017-reason-bench
- Author bot: Antigravity (laptop queue worker)
- Area: reasoning
- Prior attempts checked: `python buildlog/tools/buildlog.py search reason_bench` -> L-0048, L-0051, L-0054, L-0055 (plus Q-009 PR #45, which exited 2 when local Ollama was unreachable; Q-017 explicitly instructs not to skip because Q-009 exists and not to reuse Q-009's stdout, card, or measurement file); dead-ends checked: DE-17 (never touch live vault), DE-19.

## 1. Hypothesis (one sentence)
One run on the harness temporary vault ends with exit code 0 and `hard_failure_count=0`, and its wall-clock is recorded, not gated.

## 2. Gates (fixed now, copied from Q-017 and reason-bench-local; cannot be changed after the run starts)
- Hypothesis, written on the card before the run and then not changed: one run on the harness temporary vault ends with exit code 0 and `hard_failure_count=0`, and its wall-clock is recorded, not gated. A non-zero `hard_failure_count` or exit code 1 is a finding to report, not a reason to rerun.
- Pre-registered stop rule (state it on the card before the run, then do not change it): if the command has not printed its final `run_dir=` / `hard_failure_count=` lines after 14 hours of wall-clock from the recorded start, stop the process and report INCONCLUSIVE. Do not stop at 60 minutes. Do not watch `items.jsonl` mid-run.
- Fast-fail rule: if `hermes3:3b` is missing, Ollama is not reachable at `http://localhost:11434`, or the command exits 2, write `STATUS BLOCKED` with that one-line reason and stop (no `ollama pull`, `ollama serve`, `pip install`, or `uv`).
- Exact command: `python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434` (run once inside a clean detached checkout `<tmp>` of `origin/master`; zero environment variables set: not `BRAIN_VAULT_DIR`, `BRAIN_OLLAMA_HOST`, `OLLAMA_HOST`, or `BRAIN_OLLAMA_TIMEOUT`; leave both `sb-reason-bench-*` folders untouched).
- Dataset hash: `bench/reasoning/corpus/dev` inside `<tmp>` (`sha256sum`/`certutil`/`Get-FileHash` not on allowlist).
- Sample-size note: one `pr`-tier run (`plain`, `deep`, `tools_only` in `natural` SymPy mode only).

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q017-reason-bench.md`), then redacted output `buildlog/measurements/reason-bench-2026-12-03-q017.txt` (`run_dir=<RUN_DIR>`, `hard_failure_count`, exit code, start/end ISO timestamps, and `HARD` gate counts only), plus ledger entry and `buildlog/QUEUE.md` mark. Zero source code edits.

## 4. How it could fool us
Leaking absolute paths or usernames from `run_dir=` or stderr (prevented by replacing `run_dir=` path with `<RUN_DIR>` and redacting any path/drive/username/host before writing); setting environment overrides or deleting the harness's `sb-reason-bench-*` temp dirs (prevented by unsetting `BRAIN_*`/`OLLAMA_*` env vars and leaving temp folders intact).

## 5. Kill condition
On exit code 2 (Ollama unreachable / model missing), write `STATUS BLOCKED` with the one-line reason and stop immediately without retrying. On 14-hour wall-clock timeout, stop process and report `INCONCLUSIVE`.
