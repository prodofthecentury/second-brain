# Hypothesis card (write BEFORE any code)

- Card id: H-20261226-ci-timeout-and-docs-fastpath (v8)
- Supersedes draft: `H-20261226-ci-timeout-and-docs-fastpath-v7.md` (`b3a0ec93ac4817645163ea4434b4cd23f72bdef96d3abaf2c2440586bfe1141f`, 185 lines), v6 (`f265716f...`, 180 lines), v5 (`a220e90a...`, 176 lines), v4 (`d73694c3...`, 174 lines), v3 (`7fa53448...`, 169 lines), v2 (`ed0b8703...`, 151 lines), and v1 (`4d0064f5...`, 130 lines), all left untouched.
- Ruling folded in: Brain Overseer `/workspace/second-brain-specs/ruling-ci-speedup-pair-20261226.md` (`88e8d001d16475b9b3acf781cbb4e681c529c23b4abe8e3d2a605b53b161bce5`), **GO WITH CONDITIONS**, Q1–Q5.
- Red-team & Skeptic pre-checks closed: Red-team `redteam-draft-cifpv4-polv4-ap4av2-ap4b-partdv2-20261226.md` (`19bd70698ccdda5a4d662877cfbd78db5ceba80847edf4588db107adc89a0d56`, closing MEDIUM `C3b`/`C14` editable-`.pth` + `atexit` `sitecustomize.py` / build-hook `.pth` bypass via `uv run --frozen --no-sync python -I -S`); Skeptic `35279985` (v5 READY) and `b2b99ce7...`; prior Red-team `7e27234c...` and `744819ab...`.
- Author bot: Brain Test-Acceleration Engineer (think-tank draft); committed for implementation by Brain Builder.
- Area: harness (CI gating). Base: `origin/master` `4fcd3612` (`9805bd84ce4aed4899448c4ed7d5e826574c638d` + ledger `L-0108`; `ci.yml` and `test_all.py` unchanged from `9805bd84`, strictly read-only).
- Status: **COMMITTED FOR IMPLEMENTATION** (card only in this commit; code follows). Base: `4fcd36122bd21ea0945cb3d940243adec37293dd`. Overseer GO `3a42638a406c0c86441f4c583210fc3bc061cf801dd70193262d08f92c6baf68` and `88e8d001d16475b9b3acf781cbb4e681c529c23b4abe8e3d2a605b53b161bce5`; Red-team DESIGN-GO `96edfed88d512d20041c7835487019420e7a57ec1eb53863e11cb3d62c0f08b5`; Skeptic `d0415ed2`. Source draft sha256 `a8fa8fcbf778be56435e10dcfb347b208297a905129ba8c8904b711ab86add32`. No push, no merge. The "Ready for Skeptic/Red-team re-check" wording in §5 is superseded by these rulings.
- Label: every line count and time below is a **FORECAST, NOT MEASURED**.

## 0. Changes from v7 (closing Red-team Batch 12 `c658075d` MEDIUM `uv.toml`/`[tool.uv]` interpreter hijack; preserves all prior closures)
1. **MEDIUM & LOW closed (`--no-config` on BOTH `uv python` calls + outside-checkout `PY_BIN` check):** Passed **`--no-config`** to BOTH `uv python install --no-config "${{ matrix.python-version }}"` and `PY_BIN="$(uv python find --no-config --no-project "${{ matrix.python-version }}")"` (keeping the explicit version request so `.python-version`/`.python-versions` is also ignored). `--no-config` stops `uv` from reading PR-added `uv.toml` or `pyproject.toml` `[tool.uv]` (including `python-downloads-json-url` and invalid/nuisance `uv.toml` keys), while `--no-project` prevents project/workspace discovery and `.venv` creation. Also added a fail-closed check verifying resolved `PY_BIN` is non-empty and lies strictly **outside** the PR checkout (`REPO_ROOT="$(pwd -P)"`). Fixed v7 L13's inaccurate claim that `--no-project` alone skips `pyproject.toml` `[tool.uv]`.
2. **New test & killer mutant:** Added **T37** (verifies `--no-config` on BOTH `uv python install` and `uv python find --no-project`, explicit version request, outside-checkout `PY_BIN` check, and synthetic PR `uv.toml` / `pyproject.toml` `[tool.uv]` `python-downloads-json-url` + invalid `uv.toml` isolation) and **M24** (drop `--no-config` from `uv python install` or `uv python find`, or drop the `PY_BIN`-outside-checkout check -> killed by **T37** and **T32**; 0 weak/surviving). Tightened **T32** to pin `--no-config`, the version request, and the outside-checkout `PY_BIN` guard.
3. **All v7 `C23`/`C20` closures kept verbatim:** `Set up uv` + `id: fastpath` run strictly BEFORE Linux apt deps and BEFORE `uv sync --locked`, invoking `"$PY_BIN" -I -S "$TMP_DIR/ci_fastpath_classify.py"` directly (never `uv run`, never `.venv/bin/python`).

## 1. Hypothesis (one sentence)
If `.github/workflows/ci.yml` gives `build-and-test` `timeout-minutes: 120` and, on pull requests only, **before `uv sync --locked` or any PR build hook runs**, copies `scripts/ci_fastpath_classify.py` from `BASE_SHA` to an outside-checkout `mktemp -d` directory and invokes it with a non-project Python by absolute path (`"$PY_BIN" -I -S` via `uv python install --no-config` + `uv python find --no-config --no-project`, verified outside the PR checkout, never `uv run`; `shell: bash`, `set -euo pipefail`, `continue-on-error: false`, forcing `full` if missing on base or if `.github/workflows/ci.yml` differs from base) to swap heavy steps for `buildlog.py check` + `scripts/ledger_integrity_tests.py` **only when every changed file matches one of the 3 Overseer-approved patterns with mode `100644`**, then a hung Windows leg stops at 120 minutes instead of GitHub's 6-hour default, a pure ledger or `.cursor/skills/` PR finishes its 5 matrix legs in minutes (FORECAST), a PR editing both the classifier and code still runs `full`, and all 12 required check names still report.

## 2. Base facts on `9805bd84` (unchanged from v1/v2)
- `ci.yml` sha256 `be733380ce5289d8dfb49752852c2d1d099e481b5fcb6a694fe25f6de7588f32`, 408 lines. Triggers `:8–12`: `push` main/master, `pull_request`, `workflow_dispatch`; no `paths`/`paths-ignore`.
- `build-and-test` `:22`, name `:23`, 5 legs, **no `timeout-minutes`**, checkout `:40–41` default depth 1. Other `ci.yml` jobs, each with a timeout: `reason-hard-gate` `:178` (20), `harness-gates` `:205` (30), `hard-gates` `:300` (30), `hard-failure-fingerprint` `:333` (30), `reason-bench-windows-crlf` `:381` (30).
- The 12 required check names in `88e8d001` Q3 map to: 5 matrix legs of `ci.yml` (`ubuntu-latest (Python 3.11)`, `ubuntu-latest (Python 3.12)`, `ubuntu-latest (Python 3.13)`, `macos-latest (Python 3.11)`, `windows-latest (Python 3.11)`); 5 other `ci.yml` jobs (`reason hard gate`, `harness gates fb57089`, `hard-gates`, `hard-failure-fingerprint`, `windows crlf reason-bench`); and 2 jobs in `.github/workflows/advanced-runtime.yml` (`Linux Ollama cited debate` `:64`, `Linux real LoRA, Lean, and tunnel binaries` `:16`). This card does not touch `advanced-runtime.yml`.
- `.cursor/` **does not exist** in `9805bd84`. The approved `.cursor/skills/<slug>/SKILL.md` pattern is for future skill PRs; until such files exist it simply never matches.
- `buildlog/cards/` holds 46 `.md` files and is **excluded** (Q1: upcoming `pr/kc-k6a` / `scripts/card_signal_audit_tests.py` reads `buildlog/cards/` and pins a card sha256).
- `scripts/ledger_integrity_tests.py` sha256 `b3a400a5a13c84c49634f041202e4e3d8b8bea201301ca9481de285d7f90c6ec`; `buildlog/tools/buildlog.py` sha256 `9e6b3dd4363b60c692d4519d11f11c255e83510b8d1db7c744b276d524721926`.
- Tests reading `ci.yml`: `reason_bench_tests.py:896`, `goal4_sync_and_ui_tests.py:579`, `wheel_packaging_tests.py:609`, `:833`, `:1383` (needs exact strings `github.event_name != 'pull_request'` and `--exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests`; both kept).

## 3. Smallest change (zero engine code)
**A. Job timeout (Q2).** Add `timeout-minutes: 120` to `build-and-test` right after `:23`. May be tightened later once the runner v3 Windows median is measured.

**B. Classifier `scripts/ci_fastpath_classify.py`** (stdlib only, FORECAST 50–60 lines). `classify(event_name, entries, diff_ok)`, where each entry is `(path, new_mode)`:
1. `full` unless `event_name == "pull_request"`.
2. Base SHA from `github.event.pull_request.base.sha`; empty or not 40 hex -> `full`. `git fetch --no-tags --depth=1 origin <base sha>`, then `git diff --raw --no-renames -z <base sha> HEAD`. Nonzero exit, exception, parse error or empty list -> `full`. `--no-renames` lists both sides of a rename.
3. `docs_only` only if **every** entry has `new_mode == "100644"` **and** its path matches one of exactly 3 patterns (Q1):
   1. `buildlog/LEDGER.md`
   2. `buildlog/ledger/entries.jsonl`
   3. `^\.cursor/skills/[a-z0-9-]+/SKILL\.md$` (single-level slug, exact `SKILL.md`)
   A deleted file has `new_mode 000000`, so deleting an allowlisted file -> `full`.
4. Everything else -> `full`: `buildlog/cards/*.md`, `buildlog/ledger/drafts/**`, other `buildlog/*.md`, `docs/**`, top-level `*.md`, `.github/**`, `scripts/**`, `desktop/**`, `knowledge-packs/**`, nested or bad-slug skill paths, any `..`, leading `/`, backslash or drive letter, modes `100755`, `120000`, `160000`, and unknown paths.
5. Expected git/parse/input errors are caught inside the classifier and emit `mode=full` to `$GITHUB_OUTPUT` with exit 0. Any unexpected unhandled crash exits non-zero and, because the step sets `continue-on-error: false`, fails the job immediately (fail-closed; never silently skips suites).

**C. `ci.yml` wiring in `build-and-test` (pre-sync `id: fastpath` + outside-checkout temp dir + absolute non-project `"$PY_BIN" -I -S`, `shell: bash`, `set -euo pipefail`, `continue-on-error: false`).** Place `Set up uv` (`:65–68`) and new step `id: fastpath` strictly **BEFORE `Install Linux headless GUI & Electron dependencies` (`:43–63`) and strictly BEFORE `Install Python & sync environment` (`:70–73`, `uv sync --locked`)**, with explicit `shell: bash`, `continue-on-error: false`, and `set -euo pipefail`:
- If `github.event_name != 'pull_request'` or `BASE_SHA` is not 40 hex or `git fetch --no-tags --depth=1 origin "$BASE_SHA"` fails -> write `mode=full` to `$GITHUB_OUTPUT` and exit 0.
- If `.github/workflows/ci.yml` differs from `$BASE_SHA` (`! git diff --quiet "$BASE_SHA" HEAD -- .github/workflows/ci.yml`) -> write `mode=full` and exit 0.
- If `scripts/ci_fastpath_classify.py` is absent on `$BASE_SHA` (`! git cat-file -e "$BASE_SHA:scripts/ci_fastpath_classify.py"`) -> write `mode=full` and exit 0.
- Otherwise run `uv python install --no-config "${{ matrix.python-version }}"`, resolve the standalone non-project interpreter with `PY_BIN="$(uv python find --no-config --no-project "${{ matrix.python-version }}")"` (always passing `--no-config` and the explicit version request so `uv` ignores PR `uv.toml`, `pyproject.toml` `[tool.uv]`, and `.python-version`/`.python-versions`), verify `PY_BIN` is non-empty and its resolved real path lies strictly **outside** the PR checkout (`REPO_ROOT="$(pwd -P)"`; if inside `REPO_ROOT`, write `mode=full` and exit 1 fail-closed), create an outside-checkout temp directory with BSD/macOS- and GNU-portable `TMP_DIR="$(mktemp -d "${RUNNER_TEMP:-/tmp}/ci-fastpath.XXXXXX")"` (with `trap 'rm -rf "$TMP_DIR"' EXIT`), write `git show "$BASE_SHA:scripts/ci_fastpath_classify.py" > "$TMP_DIR/ci_fastpath_classify.py"`, and invoke `"$PY_BIN" -I -S "$TMP_DIR/ci_fastpath_classify.py"` directly (no `uv sync`, no `uv run`, no `.venv/bin/python`, no PR config or build hook has run; `-I -S` ignores cwd, `PYTHONPATH`, user site-packages, `site.py`, all `.pth` files, and `sitecustomize.py`; NEVER uses `python -` pipe, NEVER passes a suffix after `XXXXXX` to `mktemp`, and NEVER runs `scripts/ci_fastpath_classify.py` from the PR checkout).
- Every downstream `if:` treats any empty, unset, or non-`docs_only` `mode` as `full` (`steps.fastpath.outputs.mode != 'docs_only'` for full steps; `== 'docs_only'` for the fast-path ledger step). Skip Node, icons, LF check, `test_all`, wheel and wheelhouse steps only when `mode == 'docs_only'`; combine the same condition into the existing `if` of Linux deps, Windows smoke, VS Code and Electron. Add one `docs_only` step: `uv run --frozen python buildlog/tools/buildlog.py check` then `uv run --frozen python scripts/ledger_integrity_tests.py`; the leg is `success` only if both exit 0 (Q3). Every matrix leg still starts and reports under its own name. **The other 5 `ci.yml` jobs are unchanged**, with no `docs_only` branching (Q4). No `paths-ignore`, no workflow-level skip (Q3).

**D. Tests `scripts/ci_fastpath_tests.py`** (offline, mutant table and runner folded in), registered in `scripts/test_all.py` and `system_safety_tests.py` `expected_suites`.

### Test rows (`--expect-tests 37`)
| Row | Input (PR unless stated) | Expect |
|---|---|---|
| T01 | `buildlog/LEDGER.md`, `buildlog/ledger/entries.jsonl` (both `100644`) | docs_only |
| T02 | `.cursor/skills/phd/SKILL.md` (`100644`) | docs_only |
| T03 | one `.py` | full |
| T04 | `.github/workflows/ci.yml` | full |
| T05 | a `.json` | full |
| T06 | `pyproject.toml` | full |
| T07 | `.js` | full |
| T08 | `.ts` | full |
| T09 | `buildlog/LEDGER.md` + one `.py` (mixed) | full |
| T10 | empty list | full |
| T11 | git diff nonzero / exception | full |
| T12 | `push` event, ledger-only | full |
| T13 | `workflow_dispatch`, ledger-only | full |
| T14 | `buildlog/cards/../../scripts/x.md` | full |
| T15 | `/buildlog/LEDGER.md` | full |
| T16 | `buildlog\\LEDGER.md` | full |
| T17 | `scripts/foo.md` | full |
| T18 | `README.md` | full |
| T19 | `docs/runbooks/templates/atom.md` | full |
| T20 | rename `.py` -> `.cursor/skills/phd/SKILL.md` | full |
| T21 | static: `build-and-test` has `timeout-minutes: 120`; no `paths-ignore`/`paths:` under `on:` | pass |
| T22 | static: all step names in `build-and-test` still present; the two `wheel_packaging_tests` strings present; all 6 `ci.yml` job ids and names unchanged; `advanced-runtime.yml` unchanged | pass |
| T23 | `.cursor/skills/a/b/SKILL.md` (nested) | full |
| T24 | `.cursor/skills/PhD/SKILL.md` (uppercase slug) | full |
| T25 | `.cursor/skills/ph_d/SKILL.md` and `.cursor/skills/ph.d/SKILL.md` | full, full |
| T26 | `buildlog/cards/H-20261226-x.md` | full |
| T27 | `buildlog/LEDGER.md` mode `100755` | full |
| T28 | `.cursor/skills/phd/SKILL.md` mode `120000` (symlink) | full |
| T29 | `.cursor/skills/phd/README.md` and `.cursor/skills/phd/skill.md` | full, full |
| T30 | `buildlog/ledger/drafts/x.jsonl`; and deleted `buildlog/LEDGER.md` (`000000`) | full, full |
| T31 | synthetic temp git repo: PR edits `scripts/ci_fastpath_classify.py` to always print `docs_only` + edits `scripts/engine.py` -> base-commit loader runs `BASE_SHA` copy and outputs `full`; also tests missing classifier on `BASE_SHA` -> `full` and modified `.github/workflows/ci.yml` vs `BASE_SHA` -> `full` | full, full, full |
| T32 | static `ci.yml`: `id: fastpath` appears strictly **before** `uv sync --locked`, sets `shell: bash`, `set -euo pipefail`, `continue-on-error: false` (never `true`), runs `uv python install --no-config "${{ matrix.python-version }}"` and resolves non-project `PY_BIN` via `uv python find --no-config --no-project "${{ matrix.python-version }}"` (both with `--no-config` and explicit version request), checks resolved `PY_BIN` is outside the PR checkout, creates an outside-checkout `mktemp -d "${RUNNER_TEMP:-/tmp}/ci-fastpath.XXXXXX"` dir (no suffix after `XXXXXX`; `trap 'rm -rf "$TMP_DIR"' EXIT`), writes `git show "$BASE_SHA:scripts/ci_fastpath_classify.py"` to `"$TMP_DIR/ci_fastpath_classify.py"` and invokes `"$PY_BIN" -I -S` directly (zero `python -` pipe, zero `uv run`, zero `.venv/bin/python`, never runs checkout's classifier), checks `.github/workflows/ci.yml` diff vs `$BASE_SHA`, and downstream `if:` treats empty/non-`docs_only` `mode` as `full` | pass |
| T33 | synthetic temp git repo: PR adds root `subprocess.py` and root `sitecustomize.py`, **each appending `mode=docs_only` to `$GITHUB_OUTPUT` and exiting 0** (matching Red-team `probe_ci_loader.sh:37-41`), + edits `scripts/engine.py` (tested both with default env and with `PYTHONPATH=<repo_root>`) -> outside-checkout `mktemp -d` copy invoked with `python -I -S` ignores both shadows and `$GITHUB_OUTPUT` equals `mode=full` (asserted on `$GITHUB_OUTPUT`, not stdout) | full, full |
| T34 | synthetic temp git repo + temp venv with editable `.pth` pointing to repo root (`C3b`): PR adds root `sitecustomize.py` registering an `atexit` handler that appends `mode=docs_only` to `$GITHUB_OUTPUT` + edits `scripts/engine.py` -> outside-checkout `mktemp -d` copy invoked with `python -I -S` never imports `site`/`sitecustomize`, and `$GITHUB_OUTPUT` is the exact single line `mode=full` | full |
| T35 | synthetic temp git repo + temp venv with build-hook-planted `.pth` + `atexit` module in `site-packages` (`C14`, modelling `pyproject.toml:92-93` / `scripts/_hatch_build.py` during `uv sync --locked`) + edits `scripts/engine.py` -> outside-checkout `mktemp -d` copy invoked with `python -I -S` never processes `.pth`, and `$GITHUB_OUTPUT` is the exact single line `mode=full` | full |
| T36 | pre-sync build-hook isolation (`C23` + `C20`): static `ci.yml` order check (`id: fastpath` strictly precedes `uv sync --locked` and never calls `uv run` or `.venv/bin/python`) + synthetic temp repo where a PR modifies `pyproject.toml` + `scripts/_hatch_build.py` (with `C23` stdlib `subprocess.py` `atexit` tamper & `C20` `$GITHUB_PATH` fake-`uv` payloads) + `scripts/engine.py`: running `fastpath` before `sync` leaves `$GITHUB_OUTPUT` = exact single line `mode=full`, whereas running `sync` before `fastpath` lets `C23`/`C20` write `mode=docs_only` | full, pass |
| T37 | PR `uv.toml` / `pyproject.toml` `[tool.uv]` isolation (Red-team `c658075d`): synthetic temp repo with isolated `UV_PYTHON_INSTALL_DIR` and PR-added `uv.toml` (and separately `pyproject.toml` `[tool.uv]`) setting `python-downloads-json-url` to a local tampered archive (plus invalid `uv.toml` check) -> `uv python install --no-config` & `uv python find --no-config --no-project` ignore PR config (fail-closed offline / resolve genuine interpreter outside checkout), whereas dropping `--no-config` honours the PR config; also verifies a `PY_BIN` resolved inside the checkout is rejected fail-closed | pass, full |

### Killer mutants (`--expect-mutants 24`, static trace only; each has a deterministic killing row)
| Mutant | Change | Killed by |
|---|---|---|
| M01 | `all(...)` -> `any(...)` | T09 |
| M02 | allow `.py` | T03 |
| M03 | allow `.yml` / `.github/**` | T04 |
| M04 | empty list -> docs_only | T10 |
| M05 | diff error -> docs_only | T11 |
| M06 | drop event check | T12 |
| M07 | drop `..` check | T14 |
| M08 | drop leading-`/` check | T15 |
| M09 | drop backslash check | T16 |
| M10 | allow any `*.md` | T18 |
| M11 | drop `--no-renames` | T20 |
| M12 | remove `timeout-minutes: 120`, or add `paths-ignore` | T21 |
| M13 | slug regex allows `/` (nested) | T23 |
| M14 | slug regex allows `A-Z` (or case-insensitive match) | T24 |
| M15 | slug regex allows `_` or `.` | T25 |
| M16 | allow `buildlog/cards/*.md` | T26 |
| M17 | drop `100644` mode check | T27 (also T28) |
| M18 | skill filename not fixed to `SKILL.md` | T29 |
| M19 | run `scripts/ci_fastpath_classify.py` from PR checkout instead of `BASE_SHA` | T31 (also T32) |
| M20 | set `continue-on-error: true`, drop `shell: bash`, drop `set -euo pipefail`, or drop `ci.yml` diff-vs-base check | T32 (also T31) |
| M21 | switch `mktemp -d` + `python -I -S` back to `python -` pipe, or drop `-I` (allowing cwd/`PYTHONPATH` shadow hijack to write `mode=docs_only` into `$GITHUB_OUTPUT`) | T33 (also T32) |
| M22 | drop `-S` from `python -I -S` (allowing `site.py` to process editable/build-hook `.pth` files and run `atexit` `sitecustomize.py` / `.pth` hooks appending `mode=docs_only` to `$GITHUB_OUTPUT`) | T35, T34 (also T32) |
| M23 | place `id: fastpath` after `uv sync --locked`, or invoke via `uv run` / `.venv/bin/python` instead of absolute non-project `"$PY_BIN" -I -S` (re-opening `C23`/`C20`) | T36 (also T32) |
| M24 | drop `--no-config` from `uv python install` or `uv python find --no-project`, or drop the `PY_BIN`-outside-checkout guard (re-opening `uv.toml`/`[tool.uv]` interpreter hijack) | T37 (also T32) |

M12 and M20 are checked as separate mutations; every mutant has a deterministic killing row (0 weak/surviving).

### Counted-diff FORECAST (additions + deletions, excluding card/ledger files)
| File | Lines (FORECAST) |
|---|---|
| `.github/workflows/ci.yml` | 40–54 |
| `scripts/ci_fastpath_classify.py` (new) | 50–60 |
| `scripts/ci_fastpath_tests.py` (new, 37 rows + 24 mutants; compact data-driven tables for T01–T30 & M01–M24) | 152–182 |
| `scripts/test_all.py` | 3 |
| `scripts/system_safety_tests.py` | 1 |
| **Total** | **246–300**, high end at 300 cap (if measured >295, tighten table spacing in `ci_fastpath_tests.py` without dropping any row/mutant) |

## 4. Gates (fixed before code starts; all 8)
- **G1 Equivalence:** on every PR classified `full`, every step runs as on `9805bd84`. On `docs_only`, the ledger checks give the same pass/fail as inside full `test_all`. 100% agreement.
- **G2 Exact names and real results:** all 12 required check names unchanged; a `docs_only` leg is `success` only if both ledger commands exit 0.
- **G3 Fail closed:** non-PR event, bad base SHA, fetch/diff error, empty list, unsafe path, non-`100644` mode, deletion, unknown path, classifier missing on `BASE_SHA`, `ci.yml` modified vs `BASE_SHA`, empty/unset `mode`, or classifier crash (`set -euo pipefail`, `continue-on-error: false`) -> full or job failure (never silent `docs_only`). 120-minute job timeout ends a hang.
- **G4 Planted bad changes:** T03–T20, T23–T31, T33–T37 all give `full`; a planted broken ledger chain or edited `LEDGER.md` fails the `docs_only` step.
- **G5 Zero coverage loss:** no suite, mutant, leg, OS or Python version removed from full mode; `buildlog/cards/` excluded so the KC card-audit pin stays covered; no `paths-ignore`.
- **G6 Size:** `<= 300` counted lines; FORECAST high end **300**.
- **G7 Speed check:** FAILED as a speed-up if measured median `build-and-test` leg time on ledger/skill-only PRs is not clearly lower than the full run on the same PRs. Same heads both ways, leg times, check names and conclusions, command, sha and dataset hash, reproduced by the Measurer on PRs the proposer did not pick.
- **G8 No vault and no loosening:** isolated CI temp vault only; no gate, fingerprint or required check weakened.

## 5. Sequencing (Q5, `88e8d001`)
- This card lands **BEFORE** `H-20261226-ci-parallel-test-runner-v3.md` (`de1a2ef794c59a68b514710604d83a6be3aa2934bb90fd28c7420f2cffc87cda`), and runner v3 then lands **before** the 9 KC bundle PRs roll out. So this card is also before the KC bundle.
- R6: do not interrupt in-flight PR #197 (`L-0108`) or `A1a-2a` (in Brain Builder). One Builder PR at a time, after PR #197 merges.
- Brain Red-team & Skeptic re-check required on v8 before any Builder commit.

## 6. How it could fool us
- PR edits `scripts/ci_fastpath_classify.py` + code -> prevented by loading classifier strictly from `BASE_SHA` (T31, T32, M19).
- PR adds root `subprocess.py` / `sitecustomize.py` or plants `.pth` + code -> prevented by copying base classifier to outside-checkout `mktemp -d` and running non-project `"$PY_BIN" -I -S` before `uv sync --locked` (T32–T36, M21–M23).
- PR edits `pyproject.toml` / `scripts/_hatch_build.py` (build hook) + code (`C23`/`C20`) -> `id: fastpath` runs strictly **before** `uv sync --locked` and locks `$GITHUB_OUTPUT` as `mode=full` before any PR build hook executes; on a genuine `docs_only` PR, neither `pyproject.toml` nor `scripts/_hatch_build.py` can be edited (T36, M23).
- PR adds `uv.toml` or edits `pyproject.toml` `[tool.uv]` `python-downloads-json-url` (or `.python-version`) -> prevented by `--no-config` on BOTH `uv python install` and `uv python find --no-project`, explicit version request, and `PY_BIN` outside-checkout verification (T32, T37, M24).
- PR edits `.github/workflows/ci.yml` directly on `pull_request` -> GitHub runs the PR's workflow file on `pull_request`; honest PRs editing `ci.yml` hit the `ci.yml` diff-vs-base check (`full`), while a malicious PR deleting the check itself is caught by PR review / branch protection, the 5 untouched `ci.yml` jobs, and `push` to `master` always running `full`.
- Cards read by KC tests -> excluded (T26, M16).
- Slug tricks (uppercase, nested, underscore, dot) -> exact regex (T23–T25, M13–M15).
- Executable or symlink skill/ledger file -> mode check (T27, T28, M17).
- Rename hiding code -> `--no-renames` (T20, M11).
- Shallow checkout -> fetch base; failure goes full. T01/T02/T31 run against a shallow-style temp repo.

## 7. Kill condition
After 2 fix rounds that still fail a gate, stop, log FAILED and write a new card.

## 8. Declared LIMITS
- No Windows run or CI logs read; all times and line counts are FORECAST.
- The 12 required check names are taken from `88e8d001`; branch-protection settings were not read directly.
- `.cursor/` is absent on `9805bd84`, so the skill pattern is tested only on synthetic paths until real skill files exist.
- On `pull_request`, GitHub Actions executes `.github/workflows/ci.yml` from the PR merge commit; base-commit loading closes PR edits to `scripts/ci_fastpath_classify.py`, while a PR that removes the workflow step itself relies on PR review / branch protection and `push`-to-`master` full runs.
- **Build-hook trust boundary:** `uv sync --locked` executes `scripts/_hatch_build.py` from the PR checkout. Putting `id: fastpath` strictly before `uv sync --locked` ensures no PR build hook can influence the `docs_only` vs `full` decision; once `mode=full` is set (or on `docs_only` where `pyproject.toml` and `scripts/_hatch_build.py` are unchanged from base), subsequent build/test steps run under normal PR CI isolation.
- The other 5 `ci.yml` jobs and `advanced-runtime.yml` still run in full on docs-only PRs.

## 9. Ruling, Red-team & Skeptic checklist (`88e8d001` + `744819ab` + `7e27234c` + `b2b99ce7` + `19bd7069` + `42ceade1` + `c658075d`)
| Condition / Finding | Where baked in |
|---|---|
| Q1 allowlist of exactly 3 patterns, mode `100644` | §3.B.3, T01, T02 |
| Q1 exclude cards, drafts, other buildlog md, docs, top-level md, .github, scripts, unknown | §3.B.4, T26, T30, T17–T19, T04, T03 |
| Q1 update T02 and add cards row | T02, T26 |
| Q2 `timeout-minutes: 120` | §3.A, T21 |
| Q3 all 12 check names verbatim, no `paths-ignore`, success only if both ledger commands exit 0 | §2, §3.C, T21, T22, G2 |
| Q4 other 5 jobs unchanged | §3.C, T22 |
| Q5 before runner v3, runner v3 before KC; R6 | §5 |
| Red-team `744819ab` MEDIUM: load classifier from `BASE_SHA`, `full` if missing or `ci.yml` differs | §0.1, §3.C, T31, T32, M19, M20, §6, §8 |
| Red-team `744819ab` LOW: explicit `shell: bash`, `continue-on-error: false`, unambiguous failure wording | §0.2, §3.B.5, §3.C, T32, M20, G3 |
| Red-team `7e27234c` MEDIUM: drop `python -` pipe; copy base classifier to outside-checkout `mktemp` and run `python -I` | §0.1, §1, §3.C, T32, T33, M21, §6 |
| Red-team `7e27234c` LOW: `set -euo pipefail` + empty/non-`docs_only` `mode` always treated as `full` | §0.2, §3.C, T32, M20, G3 |
| Skeptic `b2b99ce7` blocker: T33 shadows append `mode=docs_only` to `$GITHUB_OUTPUT` + exit 0; assert on `$GITHUB_OUTPUT` (`mode=full`) | §0.1, T33, M21 |
| Skeptic `b2b99ce7` macOS/BSD portability: `mktemp -d "${RUNNER_TEMP:-/tmp}/ci-fastpath.XXXXXX"` + `"$TMP_DIR/ci_fastpath_classify.py"` + `trap 'rm -rf "$TMP_DIR"' EXIT` | §0.2, §3.C, T32, T33, M21 |
| Red-team `19bd7069` MEDIUM (`C3b`/`C14`): invoke base copy with `uv run --frozen --no-sync python -I -S`; add T34 (`atexit` `sitecustomize.py`), T35 (planted `.pth`), and M22 (drop `-S`) | §0.1–0.2, §1, §3.C, T32, T34, T35, M22 |
| Red-team `42ceade1` MEDIUM (`C23`/`C20`): move `id: fastpath` strictly BEFORE `uv sync --locked`; run non-project `"$PY_BIN" -I -S` via `uv python find --no-project` (never `uv run`); add T36, M23, build-hook trust boundary, fix stale v4 text | §0.1–0.3, §1, §3.C, T32, T36, M23, §5, §6, §8 |
| Red-team `c658075d` MEDIUM/LOW (`uv.toml`/`[tool.uv]` hijack): `--no-config` on BOTH `uv python install` & `uv python find --no-project`, keep version request, check `PY_BIN` outside checkout; add T37, M24; fix L13 wording | §0.1–0.2, §1, §3.C, T32, T37, M24, §6 |

## 10. Build record, fixed before code (Brain Builder, 27 Dec 2026 NZDT; no gate changed)
- Prior attempts: `buildlog.py search fastpath` and `search ci-timeout` returned no entry; DE-04 (family tests) and DE-14 (enforced bars) apply.
- PLAN.md: CI infrastructure work, not a reasoning/memory PLAN step; gates are the eight in §4.
- Measure: `python scripts/ci_fastpath_tests.py --expect-tests 37 --expect-mutants 24`, both SymPy modes.
- Overseer `3a42638a` polish folded in: exact-or-`/` prefix match, final-and-directory symlink resolution, `cygpath -u` plus case-insensitive compare on Git Bash. Each `cd`/`readlink` in `resolve_path` also returns 1 on failure, because `errexit` is off inside a `||` list.
- M07-M09: the exact allowlist already rejects those paths, so at `classify()` level these mutants are equivalent. T14-T16 therefore also assert the `safe_path` predicate, which is what kills them.
- Mutants are run (not only statically traced); a mutant counts as killed only on an assertion failure in its row.
- T36 models `C23` as the build hook rewriting the interpreter wrapper and `C20` as a `$GITHUB_PATH` fake `uv`. T37 runs the step's own two `uv` lines with real `uv`, offline; it proves the PR config is read or ignored, not a full tampered-archive install.
