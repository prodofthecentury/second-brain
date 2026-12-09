# Playbook: Q-044..Q-049 series readiness checklist (laptop runners)

**Outcome: PENDING, UNVERIFIED.** Docs-only helper. Not a claim, not a measurement, not a QUEUE edit. Binding rules stay in the sources named below; this file is a scan sheet.

- Card: `buildlog/cards/H-20261209-q032-series-readiness.md`
- Audience: Antigravity and Codex only
- Series card (gates): `buildlog/cards/H-20261209-reason-bench-repeat-series-v5.md` (re-queues the retired Q-032..Q-037 as Q-044..Q-049; v4 unchanged)
- Two-runner extension: `buildlog/cards/H-20261204-codex-second-runner-v2.md` (and v3 QUEUE/allowlist wording on master)
- Claim-read allowlist: `buildlog/cards/H-20261203-allowlist-claim-guard-reads.md`; allowlist lines 74–96
- Loop rules: AGENTS.md §6 R1–R9; `buildlog/SHARED-RUNNER-GOAL.md`

Do **not** invent thresholds here. Do **not** claim Q-044..Q-049 from this playbook. Q-032..Q-037 are BLOCKED (superseded); never claim them. Enforcement of R2–R9 remains UNVERIFIED (AGENTS.md §6).

---

## 0. Fail closed (first)

| Stop if | STATUS reason |
|---|---|
| `buildlog/HALT` exists in tree or `git show origin/master:buildlog/HALT` | HALTED |
| Task command / pin / series-claim-reads missing on origin/master allowlist, or either series-claim-reads scope does not name the task id | BLOCKED `not on allowlist` |
| Q-044 only, before the claim: MAIN checkout `.venv/pyvenv.cfg` does not open, or its `version_info =` / `version =` value is not 3.11 (v5 card) | no claim; `QUEUE \| WAITING` line, `venv_present`/`venv_py311` pass/fail only |
| Any series-claim-reads command rc ≠ 0, refused, or no STATUS.md | BLOCKED `precondition: claim state unreadable` |
| Id already present as task-id field on either STATUS, or matching `antigravity/q-?0*NN` / `codex/q-?0*NN` head | BLOCKED `precondition: Q-0xx already claimed` |
| Q-045..Q-049: prior series task not COMPLETE under v5 complete-run rule | BLOCKED `precondition: Q-0xx incomplete` |
| Cannot attest `timeout_mechanism=runner_cancel` on the claim line | BLOCKED not-run |
| PATH-pin preflight fails (lines 72–73) | BLOCKED not-run, `runs=0` |
| Another measurement is CLAIMED/WORKING/TESTING with no later end state (R9) | BACKED-OFF (do not start) |

---

## 1. R1–R9 (before every series task)

Copy of AGENTS.md §6 REQUIRED steps; re-read origin/master before each task.

1. **R1** — `master` branch-protected. Never push/merge/force-push to master; never change protection, required checks, or pins.
2. **R2** — HALT check (working tree and `origin/master`).
3. **R3** — Tasks only via `git fetch origin master` then `git show origin/master:buildlog/QUEUE.md` (and AGENTS.md). No bare `git pull` for tasks.
4. **R4** — Exact command on `git show origin/master:buildlog/loop-allowlist.txt`. Series runs from a clean detached `origin/master` worktree only.
5. **R5** — Refuse Risk-Gate items and `gork-only` tasks.
6. **R6** — No secrets, tokens, vault paths, usernames, or held-out material; `git diff --cached --stat` before every commit.
7. **R7** — Claim only on **your** status branch (`antigravity/status` or `codex/status`). Work on `<runner>/<task-id>-<short-name>`. Never push to master or the other runner's refs.
8. **R8** — Two-runner claim rule (see §6). AGENTS.md R8 **overrides** SHARED-RUNNER-GOAL where they differ.
9. **R9** — One measurement at a time: read the **whole** of both STATUS files before any reason-bench-local (or other measurement) start.

---

## 2. Series-claim-reads (exact; fail closed)

Allowlist `series-claim-reads` + `series-claim-reads for Codex`. Run **before** claim and before PATH preflight. No other args, no `gh`, no PR-list, no write.

**Antigravity side (every series task):**
```text
git fetch origin antigravity/status "refs/heads/antigravity/*:refs/remotes/origin/antigravity/*"
git show origin/antigravity/status:STATUS.md
git ls-remote --heads origin "refs/heads/antigravity/*"
```

**Codex side (every series task; either runner):**
```text
git fetch origin codex/status "refs/heads/codex/*:refs/remotes/origin/codex/*"
git show origin/codex/status:STATUS.md
git ls-remote --heads origin "refs/heads/codex/*"
```

Empty `ls-remote` = no claims for that runner **only when rc == 0**. Then skip fetch/show for that side. Any rc ≠ 0 → BLOCKED `precondition: claim state unreadable`.

Also (R9 / claim guard): search the **whole** of both STATUS files for the task-id field (second `|` field), not free text elsewhere; check heads matching `antigravity/q-?0*NN` and `codex/q-?0*NN` (case-insensitive, zero-pad-tolerant). Open PR from either runner for that id → skip.

---

## 3. PATH pin preflight (reason-bench-local)

Allowlist lines 70–73. Main checkout = the tree from which `git worktree add` runs (not `<tmp>`).

**Command form (only allowed env change):**
```text
$env:PATH = "<main checkout>\.venv\Scripts;" + $env:PATH; python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434
```

**Preflight (file-read / file-list tools only; no `python -c`, `where`, Activate):**
1. File-read `.venv/pyvenv.cfg` — a `home =` line with non-empty value (do **not** record the value).
2. File-read `.venv/Scripts/python.exe` — must open / be present.
3. Apply exactly the PATH prepend above (combined one-line form).
4. File-list `.venv/Lib/site-packages` — expected `.pth` set is only `_editable_impl_second_brain.pth` (may be present or absent). Any other `.pth` → do not run.

On failure: STATUS BLOCKED not-run, `runs=0`. Provenance tokens when pin applied: `preflight=venv_interpreter_readable`, `path_prefix=repo_.venv_Scripts` (no absolute path).

---

## 4. Three-hour `runner_cancel` (Q-044..Q-049 only)

- Supersedes allowlist 14 h stop (stricter). Separate from ~2 h fix-round timebox. 75–80 min is an **estimate**, not a gate.
- Claim/STATUS line **must** include `timeout_mechanism=runner_cancel`.
- Enforcer: the runner cancels the one process tree it launched (self-attested; no wrapper).
- No final `run_dir=` + `hard_failure_count=` inside 3 h → incomplete, whatever the attestation says.
- On timeout: stop process tree → record `timeout_3h` → extract TSV if present → `git worktree remove <tmp>` (no `--force`) → leave both `sb-reason-bench-*` folders. Timed-out run is never COMPLETE.

---

## 5. Output redaction (commit only these)

Before any commit / PR:

| Keep | Never commit |
|---|---|
| `run_dir=<RUN_DIR>` (or last path component only) | Absolute paths, drive letters, usernames, host names |
| `hard_failure_count`, exit code, ISO start/end | Question text, answers, `items.jsonl`, `run.json` |
| HARD as `gate item_id` pairs; infra + 12-group tallies | Anything under `bench/reasoning/results/` or either `sb-reason-bench-*` folder |
| `timeout_mechanism`, proxy/`BRAIN_OLLAMA_TIMEOUT` **NAMES** only | Proxy/timeout **values**, vault paths |
| `records.tsv` (336 rows) + `...-q04N-series.txt` extracted **before** `git worktree remove` | Unredacted stdout dumps |

---

## 6. Claim and claim-release (R8 override)

**Claim counts only** when a CLAIMED line is **committed and pushed** to **your** status branch.

**Releases that runner's claim** (same id, same runner, later line only): BACKED-OFF, DONE, FAILED, or BLOCKED.

| State | Releases claim? | Ends measurement (R9)? |
|---|---|---|
| BACKED-OFF | Yes (author's own claim; winner keeps task) | Yes |
| DONE / FAILED / BLOCKED | Yes | Yes |
| PR-OPEN | **No** (R8) | Yes (run finished; still skip task while PR open) |
| WAITING / HALTED / RESUMED | No release by themselves | — |

Other rules: ties → antigravity; `runner:` line restricts; BLOCKED by one runner skips the other unless QUEUE text changed on master; never edit/push/rebase the other runner's branches. After claim race: wait 60 s, re-fetch other STATUS; earlier timestamp wins.

---

## 7. Series sequence (pointer only)

- Q-044 first (no prior precondition). Q-045..Q-049 each require the previous id COMPLETE (v5 complete-run rule; infra HARD > 0 still counts as complete for precondition).
- One run per id. Any STATUS state / matching branch for that id → already claimed (no resume-as-rerun).
- Card for metrics/completeness/infra HARD: v5 only. Do not write another series card from a runner.

---

## History

| When | What |
|---|---|
| 2026-12-09 | Draft UNVERIFIED/PENDING checklist for parallel helpers; consolidates existing master rules for Q-032..Q-037. No laptop use. No claim. |
| 2026-12-09 | Pointed at the v5 card and the new ids Q-044..Q-049 (Q-032..Q-037 BLOCKED, superseded); added the id-scope and Q-044 venv 3.11 rows. |
