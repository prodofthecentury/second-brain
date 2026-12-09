# Playbook: `test_all.py` fails 4 suites in a cloud VM because `uv` is not on PATH

Ledger: none yet (draft at `buildlog/ledger/drafts/test-all-uv-on-path.json`). Claim status: **UNVERIFIED** (not yet reviewed or reproduced). Recorded 9 Dec 2026.

## Problem
On untouched master `e2a0de64`, a cloud Linux VM ran the full suite and got 41 of 45 passing. `doctor`, `system_safety_tests`, `fifth_pass_tests` and `wheel_packaging_tests` failed, while CI on master was green. It looked like a real bug that CI misses.

## Dead ends
- **Git worktree vs main checkout:** not the cause. A detached worktree of `e2a0de64` with its own `uv sync --locked --python 3.11` passes 45/45.
- **Missing vault / home layout:** not the cause. `test_all.py` builds a throwaway vault for `doctor` itself.

## Cause
That VM installed uv with `pip install uv` and ran it as `python3 -m uv ...`, then ran `.venv/bin/python scripts/test_all.py`. So there was no `uv` executable on PATH. Every one of the four failures comes from that:

| Suite | What fails |
|---|---|
| `doctor` | `[FAIL] uv  uv is not available on PATH` (`scripts/doctor.py`, the `shutil.which("uv")` check) |
| `system_safety_tests` | `test_doctor_and_test_all_orchestrator_contracts`: `[('FAIL', 'uv', 'uv is not available on PATH')] != []` |
| `fifth_pass_tests` | `DoctorVaultTests` (2 tests): doctor exits `1 != 0` because of the same uv check |
| `wheel_packaging_tests` | `setUpClass`: `FileNotFoundError: [Errno 2] No such file or directory: 'uv'` (it runs `uv build` / `uv venv`) |

CI passes because `astral-sh/setup-uv` puts the `uv` binary on PATH, and the suite runs under `uv run`.

## Solution
Put a real `uv` executable on PATH before running the suite, for example:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # installs to ~/.local/bin
export PATH="$HOME/.local/bin:$PATH"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

`pip install --user uv` also works if its scripts directory (usually `~/.local/bin`) is on PATH. Check with `command -v uv` before running.

## Outcome
Claim status: **UNVERIFIED**. Author-only measurement on master `e2a0de64`, cloud Linux VM, Python 3.11.18, uv 0.13.13:

- `uv` on PATH: `uv run --frozen python scripts/test_all.py`: 45/45 (main checkout and detached worktree).
- `uv` removed from PATH: `PATH=<PATH without ~/.local/bin> .venv/bin/python scripts/test_all.py`: 41/45, with exactly the four suites above failing.

A different bot must reproduce both runs before this counts as reproduced.
