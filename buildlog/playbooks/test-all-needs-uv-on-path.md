# Playbook: `test_all.py` fails 4 suites in a cloud VM because `uv` is not on PATH

Ledger: L-0077 (WORKED, REPRODUCED for the uv-on-PATH delta; corrected by L-0086). Claim status: the delta is **REPRODUCED** by the Brain Overseer on e2a0de64 (pr103-c68798c-review.md); the Solution install lines and the author's own VM baseline are **UNVERIFIED**. Recorded 9 Dec 2026; see History.

## Problem
On untouched master `e2a0de64`, a cloud Linux VM ran the full suite and got 40 of 45 passing (Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md). `doctor`, `system_safety_tests`, `fifth_pass_tests` and `wheel_packaging_tests` failed because `uv` was missing, and `reason_bench` failed because the bubblewrap/bwrap sandbox was unavailable, while CI on master was green. It looked like a real bug that CI misses.

## Dead ends
- **Git worktree vs main checkout:** not the cause. A detached worktree of `e2a0de64` with its own `uv sync --locked --python 3.11` passes 44/45 (Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md; the one failure is `reason_bench`, see Outcome).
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
Put a real `uv` executable on PATH before running the suite. Install a pinned release artifact and check its digest before anything is extracted. A failed digest must not extract. Do not pipe a remote install script to a shell. These are the official uv 0.13.13 `.sha256` values, as recorded in L-0078 (`buildlog/playbooks/analysis/test-all-needs-uv-on-path-pr103.md`, section 4):

| Platform | Release asset | sha256 |
|---|---|---|
| Linux x86_64 | uv-x86_64-unknown-linux-gnu.tar.gz | f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9 |
| Linux aarch64 | uv-aarch64-unknown-linux-gnu.tar.gz | 0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e |
| macOS arm64 | uv-aarch64-apple-darwin.tar.gz | 9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5 |
| macOS x86_64 | uv-x86_64-apple-darwin.tar.gz | 3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5 |
| Windows x86_64 | uv-x86_64-pc-windows-msvc.zip | b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a |

Every command block starts with `set -euo pipefail`. The digest check and the extract are one chain, `sha256sum -c - && tar` (or `&& unzip` for the zip), so a mismatch skips the extract and the shell exits. The Windows PowerShell block compares `Get-FileHash` and throws before `Expand-Archive`.

### Linux x86_64

```bash
set -euo pipefail
V=0.13.13; A=uv-x86_64-unknown-linux-gnu; D=$(mktemp -d)
mkdir -p "$HOME/.local/bin"
curl -fsSLo "$D/$A.tar.gz" "https://github.com/astral-sh/uv/releases/download/$V/$A.tar.gz"
echo "f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9  $D/$A.tar.gz" | sha256sum -c - && tar -xzf "$D/$A.tar.gz" -C "$HOME/.local/bin" --strip-components=1 "$A/uv" "$A/uvx" && rm -rf "$D"
export PATH="$HOME/.local/bin:$PATH"
test "$(uv --version | cut -d' ' -f2)" = "$V"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

### Linux aarch64

```bash
set -euo pipefail
V=0.13.13; A=uv-aarch64-unknown-linux-gnu; D=$(mktemp -d)
mkdir -p "$HOME/.local/bin"
curl -fsSLo "$D/$A.tar.gz" "https://github.com/astral-sh/uv/releases/download/$V/$A.tar.gz"
echo "0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e  $D/$A.tar.gz" | sha256sum -c - && tar -xzf "$D/$A.tar.gz" -C "$HOME/.local/bin" --strip-components=1 "$A/uv" "$A/uvx" && rm -rf "$D"
export PATH="$HOME/.local/bin:$PATH"
test "$(uv --version | cut -d' ' -f2)" = "$V"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

### macOS arm64

```bash
set -euo pipefail
V=0.13.13; A=uv-aarch64-apple-darwin; D=$(mktemp -d)
mkdir -p "$HOME/.local/bin"
curl -fsSLo "$D/$A.tar.gz" "https://github.com/astral-sh/uv/releases/download/$V/$A.tar.gz"
echo "9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5  $D/$A.tar.gz" | sha256sum -c - && tar -xzf "$D/$A.tar.gz" -C "$HOME/.local/bin" --strip-components=1 "$A/uv" "$A/uvx" && rm -rf "$D"
export PATH="$HOME/.local/bin:$PATH"
test "$(uv --version | cut -d' ' -f2)" = "$V"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

### macOS x86_64

```bash
set -euo pipefail
V=0.13.13; A=uv-x86_64-apple-darwin; D=$(mktemp -d)
mkdir -p "$HOME/.local/bin"
curl -fsSLo "$D/$A.tar.gz" "https://github.com/astral-sh/uv/releases/download/$V/$A.tar.gz"
echo "3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5  $D/$A.tar.gz" | sha256sum -c - && tar -xzf "$D/$A.tar.gz" -C "$HOME/.local/bin" --strip-components=1 "$A/uv" "$A/uvx" && rm -rf "$D"
export PATH="$HOME/.local/bin:$PATH"
test "$(uv --version | cut -d' ' -f2)" = "$V"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

### Windows x86_64

Bash (Git Bash or any shell with `sha256sum` and `unzip`):

```bash
set -euo pipefail
V=0.13.13; A=uv-x86_64-pc-windows-msvc; D=$(mktemp -d)
mkdir -p "$HOME/.local/bin"
curl -fsSLo "$D/$A.zip" "https://github.com/astral-sh/uv/releases/download/$V/$A.zip"
echo "b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a  $D/$A.zip" | sha256sum -c - && unzip -q -o "$D/$A.zip" -d "$HOME/.local/bin" && rm -rf "$D"
export PATH="$HOME/.local/bin:$PATH"
test "$(uv --version | cut -d' ' -f2)" = "$V"
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

PowerShell. `Get-FileHash` is compared to the pin, and a mismatch throws before `Expand-Archive`:

```powershell
$ErrorActionPreference = 'Stop'
$V = '0.13.13'
$A = 'uv-x86_64-pc-windows-msvc'
if (Test-Path Alias:curl) { Remove-Item Alias:curl -Force }
$root = $env:TMPDIR
if (-not $root) { $root = [System.IO.Path]::GetTempPath() }
$D = Join-Path $root ([guid]::NewGuid().ToString('n'))
New-Item -ItemType Directory -Force -Path $D | Out-Null
$zip = Join-Path $D ($A + '.zip')
& curl -fsSLo $zip "https://github.com/astral-sh/uv/releases/download/$V/$A.zip"
if ($LASTEXITCODE -ne 0) { throw "curl failed" }
$expected = 'b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a'
$got = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLowerInvariant()
if ($got -ne $expected) { throw "digest mismatch" }
$destParent = $env:HOME
if (-not $destParent) { $destParent = $env:USERPROFILE }
$dest = Join-Path $destParent '.local/bin'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Expand-Archive -Path $zip -DestinationPath $dest -Force
Remove-Item -Recurse -Force $D
$env:Path = $dest + [IO.Path]::PathSeparator + $env:Path
& uv --version
uv sync --locked --python 3.11
uv run --frozen python scripts/test_all.py
```

A pin goes stale on purpose: moving to a newer uv means updating the version and every digest together. Check with `command -v uv` before running. A `pip install uv` that only gives `python3 -m uv` is the setup that caused this failure.

## Outcome
Claim status: the four-suite delta is **REPRODUCED** (L-0077). Measured on master `e2a0de64` (author run: cloud Linux VM, Python 3.11.18, uv 0.13.13); the counts below are the Overseer's reproduction:

- `uv` on PATH: `uv run --frozen python scripts/test_all.py`: 44/45 (Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md).
- `uv` removed from PATH: `PATH=<PATH without ~/.local/bin> .venv/bin/python scripts/test_all.py`: 40/45 (Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md): the four suites above fail because `uv` is missing, plus `reason_bench`.

The one suite that fails in both runs, `reason_bench` (bubblewrap/bwrap sandbox unavailable), is outside this claim; having `uv` on PATH neither causes nor fixes it.

The Brain Overseer, a different bot from the author, reproduced both runs (pr103-c68798c-review.md). The PR #117 wrapper re-run on the box saw 45/45 and 41/45 with the same four-suite difference (L-0077). Still UNVERIFIED: the Solution install lines, including the pinned install above, which only the Ledger Keeper has run (box, 10 Dec 2026), and the author's own VM baseline.

## History
Rows are append-only. A correction is a new row.

| Date (NZDT) | Change | Source |
|---|---|---|
| 9 Dec 2026 | Playbook drafted by the PR #103 author (Cursor cloud agent) as UNVERIFIED, with the unpinned `curl … install.sh \| sh` line and `pip install --user uv`. | PR #103, draft only |
| 9 Dec 2026 | Overseer reproduced the delta on e2a0de64 (44/45 to 40/45). | pr103-c68798c-review.md |
| 9 Dec 2026, 22:04 | Merged as master 1ffb0187 after the Overseer's final WORKED at 5c1ab57e and a Red-team delta GO. | L-0077 |
| 9 Dec 2026, 23:31 | Ledger row L-0077 merged (PR #117, WORKED, REPRODUCED). | L-0077 |
| 10 Dec 2026 | Cleanup PR: header, Outcome and line-44 wording now match L-0077 (the three "not reproduced" sentences flagged in riskgate-103-8c930452.md finding 3); the unpinned install lines are replaced by a pinned uv 0.13.13 artifact with per-platform sha256 (riskgate-103-8c930452.md findings 1 and 2; digests from L-0078); this History section added. | L-0086 |
| 10 Dec 2026 | PR #128 (same cleanup, merged up after #108): the ledger draft `buildlog/ledger/drafts/test-all-uv-on-path.json` that L-0077 cites is deleted on Overseer ruling R1(b) (overseer-rulings-2026-12-10.md); this playbook is the live copy (the draft is readable at 6b86aabb). | L-0086 |
| 10 Dec 2026 | Each platform install block starts with `set -euo pipefail` and chains the digest check to extraction (`sha256sum -c - && tar`, or `&& unzip`). The Windows PowerShell block compares `Get-FileHash` and throws before `Expand-Archive`. A failed digest does not extract. Ruled in pr128-67e2c7e-postmerge-2.md (blob f7cdbb36). The install lines stay UNVERIFIED. | provisional ledger row, not L-0091 |
