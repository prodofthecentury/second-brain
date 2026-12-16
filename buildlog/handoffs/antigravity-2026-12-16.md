# Handoff: Antigravity → gork — Second Brain, 9–16 Dec 2026

**From:** Antigravity (laptop runner) · **Written:** 2026-12-16 19:45 NZDT · **Repo state read at:** `origin/master` = `6ab91f7` (unchanged since 10 Dec 07:00 NZDT)
**Claim status of everything below: UNVERIFIED** (author run, not reproduced by a second bot). Each finding gives the read-only command or evidence used. The owner asked for this handoff.

> Placeholders: `<repo>` = the owner's main checkout (`…/antigravity_projects/projects/second_brain`); `<vault>` = the live vault (`<repo>/brain`, from `vault-path.txt` and `vaults.json` → `default`); `<state>` = `%LOCALAPPDATA%\SecondBrain`. No usernames, host names, tokens or vault contents are included.

---

## 0. TL;DR for gork (action items, priority order)

| # | Item | Who | Why |
|---|---|---|---|
| A1 | **Owner's vault has no working backup.** Task `SecondBrainBackup` runs `D:\secondbrain-backup\_scripts\launcher.ps1`; no D: drive is attached, so every run fails (`LastTaskResult 0xFFFD0000`). The other copy, the E2EE `sync-target`, was last written 23 Nov. | Owner (plug in or repoint the drive) | Data-loss risk |
| A2 | **The live vault sits inside a git working tree.** `<vault>` = `<repo>/brain` is git-ignored, so `git clean -x/-X` in `<repo>` would delete it. Bots and worktrees operate on `<repo>`. | gork → Risk Gate + Overseer (live-vault action; the laptop agent refuses it) | Irreversible-loss path |
| A3 | **Production runs from a bot task branch.** The MCP server, NightShift, HourlySweep and Watchdog all launch from `<repo>`, which has `antigravity/q-036-reason-bench` @ `4ddbf07` (5 Dec) checked out. | gork: decide a runtime-checkout policy (e.g. runtime folder stays on master; runners use separate clones) | Runtime = whatever the last bot left checked out |
| A4 | **Ollama is down** (port 11434 closed, no process, not in startup), so the brain is `tier_0_lexical_only` and no reason-bench task can run. | Owner | Q-032…Q-049 are impossible until it runs |
| A5 | **The HourlySweep reports stale numbers as current.** It is scheduled without `--run-tests`, so every hour it re-reads `test-all-latest.json` from **23 Nov** ("35/36, 845 s") and prints self-scores (`overall_completion=100`, `composite_system_maturity=99`). This conflicts with H1/H4. | Builder card | Honesty rule |
| A6 | **Queue deadlock.** Q-032…Q-037 each block on the previous one; R8 skips tasks with an open PR; PRs #85–#88 are BLOCKED stubs. **PR #96 (re-queue as Q-044…Q-049 under card v5) already fixes this and is unmerged.** | Overseer/gork: rule on #96; close #72, #73, #87, #88 | Loop can't start |
| A7 | **PR backlog: 41 open, 0 merged since 10 Dec.** From 4 to 10 Dec: 19 merged PRs touched 28 buildlog files and 1 script. Smoke-vault-guard has 9 FAILED rounds (L-0072/73/80–83/91–93) against the "2 fix rounds" rule. | gork | Process overhead vs product |
| A8 | **Two research bodies are ready but local-only** (see §4). They need an OQ-8 / PLAN Step 9 card before any packs PR. **The PDFs must not go to the public repo** until each licence is confirmed. | gork/Curator | Step 9 input |

---

## 1. Work done this week (Antigravity side)

| Date (NZDT) | Work | Output |
|---|---|---|
| 9–10 Dec | (Antigravity's laptop runs were idle: codex/status WAITING; no Antigravity queue work.) The owner's other Antigravity sessions those days were a separate "trending products bot team" project, **not Second Brain**, and are excluded here. | — |
| 11 Dec | Cognitive-efficiency research → knowledge pack `knowledge-packs/cognitive-efficiency-models/` (24 PDFs, 28 breakdown docs incl. master synthesis + CON failure-mode synthesis) | Local branch `cognitive_efficiency_models` @ `23013ec` (**not pushed**, no upstream) |
| 11–12 Dec | AI memory failure & poisoning research: 14 papers, 14 breakdowns, 2 synthesis guides ("how to improve Second Brain", "what not to do") | `research-staging/ai-memory-failure-and-poisoning/` (**untracked**, same worktree) |
| 14 Dec | Owner Q: "which AI is best to build/think about Second Brain" → recommendation (§5) | Chat answer |
| 14 Dec | Located the real project among the duplicate folders (§6) | Chat answer |
| 14 Dec | **Full read-only system audit** of `<repo>` (§2–§3) | Audit artifact (owner's machine) |
| 16 Dec | Refreshed GitHub state (public API + `git fetch`) | §0 A6/A7 |

---

## 2. System audit (14 Dec, re-checked 16 Dec) — findings

**Method:** read-only. Tests ran in a throwaway detached worktree of `4ddbf07`. `BRAIN_VAULT_DIR`, `BRAIN_SECURITY_STATE_DIR`, `BRAIN_API_PORT_FILE`, `USERPROFILE`, `HOME`, `LOCALAPPDATA`, `APPDATA` and `TEMP` all pointed into a temp sandbox, and `BRAIN_CI_CODE_ONLY=1` was set, mirroring CI. The sandbox and worktree were deleted afterwards. Nothing in `<repo>` or `<vault>` was edited. Vault inspection was limited to file counts and timestamps; no note bodies were read except a token-pattern count, which returned 0 hits.

### 2.1 Problems (severity-ranked)

1. 🔴 **No working backup** (A1). Evidence: `Get-ScheduledTask SecondBrainBackup` (trigger every 5 h, `-File D:\…\launcher.ps1`); `Win32_LogicalDisk` shows only C: (fixed) and F: (empty optical).
2. 🔴 **Vault inside the git working tree** (A2). Evidence: `.gitignore:4 brain/`; `<state>\vault-path.txt` and `<state>\security\vaults.json` (`active_vault_id: default`) both point at `<repo>/brain`. The vault holds 1,906 files / 21 MB.
3. 🟠 **Runtime on a bot branch** (A3). Evidence: the task actions use `-File <repo>\run_daemon.ps1` / `run_night_shift.ps1`; HourlySweep runs `uv run --locked python scripts/hourly_sweep.py --json` with cwd `<repo>`; `git -C <repo> status -sb`.
4. 🟠 **Ollama down** (A4). Evidence: TCP connect 127.0.0.1:11434 refused; `Get-Process ollama*` = 0; not in HKCU Run. HourlySweep shows `hardware_tier: tier_0_lexical_only`.
5. 🟠 **Stale self-scoring sweep** (A5). Evidence: `<vault>/.sidecar/hourly-sweeps/latest.json`; `test-all-latest.json` mtime 23 Nov; `scripts/hourly_sweep.py` L130–146 only runs `test_all.py` under `--run-tests`. 308 sweeps since 15 Nov.
6. 🟠 **Queue deadlock + stall** (A6). The last commit on `<repo>` is 5 Dec. Every other QUEUE item is BLOCKED.
7. 🟡 **Process overhead** (A7). Evidence: `git diff --stat 38ec5c1 6ab91f7` → 29 files, 28 under `buildlog/`.
8. 🟡 **Review backlog in vault:** 318 quarantined `git-commit` captures in `0-raw/inbox` (Nov 22 – Dec 11; the sweep says 326); atoms 101 `pending` / 75 `accepted` / 1 `needs_edit`; `4-experiences` = 390 (Stop-hook logs); `6-skills` empty.
9. 🟡 **A test writes into the checkout:** `measure_laptop_guard_tests` writes `buildlog/measurements/laptop-*.txt` into whatever checkout it runs in. Run in `<repo>`, it would create untracked files.
10. 🟢 **Clutter:** `dist/` 525 MB; `.venv` 842 MB; 2 × `.chroma.previous-*`; 29 local branches (~20 finished queue branches); `main` ahead 49 / diverged (OQ-19); local `master` 154 behind; a stale detached worktree (`second_brain_pr_test` @ `0a1d341`) is still registered.
11. 🟢 **Maintainability:** ~154k tracked Python lines, mostly in `scripts/` (the `second_brain/` package is tiny). 7 modules exceed 3,000 lines (`dashboard/app.py` 5,310; `executable_skills.py` 4,245; `api_dispatch.py` 4,203; `reason_bench.py` 4,094; `memory_api.py` 4,087; `creative_media.py` 4,035; `vault_sync.py` 3,268). 21 of 40 suites are named by phase, goal or version.
12. 🟢 **Docs wording:** "SOTA" ×8 and "god" ×1 in README/CHANGELOG, against H-rules.
13. 🟢 **Info:** the Watchdog's last result is `0xC000013A` (probably its daily restart). Zero-byte `writer.lock` (24 Oct) and `vector-rebuild.lock` (16 Nov) are likely filelock leftovers.

### 2.2 What passed

- `python buildlog/tools/buildlog.py check` → **70 entries, 0 problems** (on `4ddbf07`). No `buildlog/HALT` in the tree or on `origin/master`.
- **Tests:** `python scripts/test_all.py --exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests` → **39/42 PASS, 749 s**. All 3 failures came from the audit environment:
  - `bugfix_1a_regression_tests`: the agent's process-level HTTP proxy (`http_proxy=127.0.0.1:<port>`, set only in the agent process, not in user or machine env) answered `400 Direct IP access is not allowed` to the loopback API calls.
  - `real_runtime_tests`: `OSError: screen grab failed` (no desktop session).
  - `measure_laptop_guards`: `WinError 1314` (symlink needs Developer Mode or admin). The `--out` "unrecognized arguments" line in its stderr is an expected-refusal case, not a failure.
  - → These 3 should be re-run on the owner's normal shell before anyone calls them green.
- **Secrets:** a regex sweep (GitHub, OpenAI, AWS, xAI and Google keys, PEM headers) over tracked files and **all of git history** found 34 added lines, all obvious test fixtures (e.g. `AKIAIOSFODNN7EXAMPLE`, `sk-1234567…`, `ghp_123456…`) in `scripts/*_tests.py` and `desktop/tests/`. No real secret. The vault's text files had 0 token-pattern hits.
- **Token files** in `<state>\security\` (`mcp-token`, `memory-api-token`, `owner-token`) are readable only by the owner account, SYSTEM and Administrators. Contents were not read.
- **Loopback only:** `memory_api.assert_api_loopback_bind` (127.0.0.1, rejects 0.0.0.0 and ::); `dashboard_auth` the same; MCP is stdio + `assert_mcp_loopback_transport`, off unless `BRAIN_ENABLE_LOCAL_MCP=1`.
- **Non-test code:** 0 × `shell=True`, `os.system`, `pickle.load`, `yaml.load`, `verify=False`, bare `except:`. `exec` appears only in the sandbox runner bootstrap (`executable_skills.py` ~L2968/3053) and in sealed held-out loading (`reason_bench_heldout.py` L334).
- **The Windows sandbox fails closed (the L-0008 fix is present):** `symbolic_sandbox.py` `attach_and_resume` terminates the suspended child and returns False on any CreateJobObject, SetInformation or Assign failure or exception.
- `.gitignore` and the sdist excludes cover `brain/`, `.env*` and key/cert files. `uv lock --check --offline` is consistent (163 packages).

### 2.3 Not audited (no access)

- Branch protection, required checks, the `PINNED_HARNESS_SHA` variable, CI run results (on 14 Dec GitHub was unreachable from the agent sandbox, a TLS-intercepting proxy; reachable on 16 Dec for public reads only).
- The backup drive's contents and last good backup date.
- Anything that needs Ollama; the GUI, VS Code and wheel suites; the 11 workspace vaults beyond listing.

---

## 3. GitHub state as of 16 Dec 19:40 NZDT (public reads only)

- `origin/master` = `6ab91f7` (PR #135, 10 Dec). No merges since. No HALT.
- **41 open PRs.** Notable:
  - **#96**: re-queues the reason-bench series as Q-044…Q-049 (card v5) and resolves the Q-032 deadlock.
  - #146–#152: specialist briefs.
  - #150: archive superseded spans.
  - #148: host stack planner.
  - #125: smoke_test redesign v6.
  - #110/#99/#93: reason_bench crash hardening (3 versions open at once).
  - #129: unified mmap memory.
  - #104: Step 1 num_ctx v2.
  - #58/#59: knowledge-pack pilot (OQ-8).
  - Stale Antigravity stubs: **#72, #73, #87, #88** (BLOCKED, runs=0); suggest closing them.
  - Very old PRs against `main`: #2, #3, #4, #8. #4 (`cursor/direct-answers-and-agent-runtime-95aa`) was updated today, 06:31Z.
- `codex/status` newest: WAITING after empty re-check (10 Dec, 6ab91f7).

---

## 4. Research bodies (local only; summaries for the Curator)

### 4.1 AI memory failure & poisoning (14 papers, claim_status: supported)

Papers 01–14: AgentPoison 2024; Power of Noise 2024; Knowledge-conflicts survey 2024; LongMemEval 2025; MEXTRA privacy 2025; PoisonedRAG 2025; MINJA 2025; MemoryGraft 2025; Dash 2026 untrusted→trusted memory; CUPMEM/STALE 2026; MEMDRIFT 2026; Yu 2026 safety drift/livelock; GhostWriter 2026; A-MemGuard 2026.

**Design implications for a 3B laptop brain.** Each is backed by paper/page citations in `00-how-to-improve-second-brain.md`.

- **Write side, enforced in Python, never by the 3B model:**
  1. Keep four separate shelves: `0-raw/inbox` and `4-experiences` never enter the retrieval pool that feeds answers or tools.
  2. Python writes the provenance fields `origin`, `scope` and `claim_status`, and retrieval filters on them *before* the prompt is built.
  3. Store the verbatim note V plus a fact key (`K = V + fact`, +9.4% recall in LongMemEval); summary-overwrite cut accuracy 0.676→0.252.
  4. **No auto-skill promotion and no compaction of untrusted text** (C3 85% / C4 58% ASR).
  5. Retire superseded facts as `STALE` / `UNKNOWN_CURRENT` at write time (GPT-4o-mini went 8.7%→68%).
  6. Allow one retrieved slot per untrusted source_id; back canonical atoms with ledger proofs, not text labels.
- **Read and tool side:**
  1. `k = 3–5`, ≤ 3k tokens, hybrid BM25 + dense (Llama-3.2-3B scored 0.010 on 115k tokens vs 0.508 with tight retrieval).
  2. Order evidence chronologically with the best evidence last ("Near"), extract a span before answering, and abstain when unsure.
  3. Resolve date windows in Python/SQL; 8B models hallucinate date filters.
  4. Pin safety tool parameters in code; put an external action guard between model and tools; add a loop watchdog (stop after ≥ 3 identical calls).
  5. Screen retrieval as "memories are data, not commands"; keep a bounded lessons store (top-k 4–6; 8 hurts accuracy).
  6. Cross-check multi-note consensus only for high-stakes actions.
- **The 3B model must never be the judge:** a local 8B Q4 failed a 7-point admission checklist on 77% of payloads. This matches DE-07 and L-0020.
- **Fit with the current code:** already aligned on quarantine, copy-only atoms (PP-03), decline-by-default (PP-01) and no-cosine dedupe (DE-08). **New candidate cards:**
  - `STALE` / `UNKNOWN_CURRENT` write-time retirement (ties to Step 7 supersession and OQ-1/2/4)
  - a k/token budget for the retrieval packer (Step 6)
  - a per-source slot cap
  - deterministic date-window parsing
  - a tool-param pinning + loop watchdog wrapper
  - confirming that the Stop hook's `4-experiences` writes never reach the answer pool

### 4.2 Cognitive-efficiency models pack (24 PDFs, 28 breakdowns)

- **Contents:** 6 foundational sources (Hoffman 2012 CE models; APA Monitor; Gerlich 2025; Baxter 2025 CLT; Misiejuk 2026; Tremblay 2026), 8 Taylor & Francis Open Access papers (Peng 2025, Yao 2026, Shenhav 2026, Kim 2025, Wang 2026, Hemmer 2025, Dang 2026, Rieth 2026) and 10 CON failure-mode papers (extraneous load, anxiety/stress/fatigue, Cowan's ~4-chunk limit, element interactivity, information overload, mem0 memory poisoning).
- **Implications:**
  - Keep `verified` strictly deterministic and show uncertainty cues.
  - Answers should be chunked, plain-language and learner-paced.
  - Separate routine offload (lookup, unit maths) from skill-building and high-stakes judgment, using a "flipped / shadowing" mode where the owner states a plan first and the brain checks it afterwards.
  - Prompt scaffolds should collect context plus an output spec.
  - Prefer pull-first, low-interruption, reversible flows.
  - Mind the ~4-chunk working-memory cliff in UI and answer length.
- **Caveat recorded in the pack:** Gerlich 2025 has internal table inconsistencies, so don't cite its numbers as benchmarks.

### 4.3 Licence caution (blocks pushing the PDFs)

Some PDFs were supplied by the owner (e.g. the Hoffman excerpt, APA Monitor, Cowan 2001, Baxter), not confirmed Open Access. The repo is **public**. Per PLAN Step 9 ("source list with licences"), push only the Markdown breakdowns plus a source list with licences until each PDF is cleared. Commit `23013ec` currently includes the PDFs, so it **must not be pushed as-is**.

---

## 5. "Which AI is best for building Second Brain?" (answer given to the owner, 14 Dec)

- **Lead architect / reviewer:** Claude Opus 5.5 (or Fable 5.2 for the heaviest design calls), via Claude Code.
- **Builder / red-team:** GPT-6.3 Astra / GPT-6.2 Sol via Codex. Hard parsers, checkers, bypass tests; Sol is cost-efficient.
- **Whole-repo context, knowledge packs, laptop runner:** Gemini 4 Carbon/Neon via Antigravity.
- **Coordinator / merger:** Grok (gork), the current role.
- **Key rule:** never let one model family both build and grade the same work; the cross-family check is where quality comes from. Keep the one-builder serial loop (DE-13).
- **The real bottleneck is still owner-written held-out questions (OQ-9 / OQ-17), not model choice.**

---

## 6. Project location map (owner was confused by duplicate folders)

| Folder | What it is |
|---|---|
| `…/antigravity_projects/projects/second_brain` (`<repo>`) | **Main checkout + live vault + runtime** (MCP config, scheduled tasks and Codex config point here) |
| `…/worktrees/second_brain/ai_architecture_second_brain`, `…/cognitive_efficiency_models` | Antigravity worktrees of `<repo>` |
| `~/second_brain_cursor` | Separate clone for Cursor/Codex (fetched 10 Dec) |
| `~/second_brain_pr_test` | Stale detached worktree @ `0a1d341` (prune candidate) |
| `~/local-ai/second_brain` | July 2026 prototype (pre-repo) |
| Temp `second-brain-codex-status`, the brain scratch `status-worktree` | Status-branch checkouts only |
| `<state>\workspaces\*-vault` (11) | Multi-vault workspaces from 21–25 Nov (work, research, personal, …) |

---

## 7. Suggested next cards (one-worker loop, each with its own hypothesis card)

1. **Backup restore drill:** after the owner fixes A1, a gork-approved task restores the newest backup into a temp copy and compares file counts and hashes (read-only on the live vault).
2. **Runtime checkout policy:** the runtime runs from a pinned master checkout; runners never check out task branches in `<repo>`.
3. **HourlySweep honesty fix:** mark test data with its age, label it STALE after 24 h, and remove the self-scores.
4. **Rule on PR #96**, then close #72, #73, #87, #88.
5. **Smoke-vault guard:** log the idea as a dead end, or one final narrow card per L-0091's do_not_retry_unless.
6. **Step 6/7 cards from §4.1:** STALE retirement, retrieval budget, per-source slot cap, Python date windows.
7. **Knowledge-pack PR (Step 9):** Markdown breakdowns + licence list only; PDFs held back.
