#!/usr/bin/env python3
"""Generated family for H-20261216-surfacing-date-baseline. Seed 20261216.

Exits 0 only when the recorded counts hold. A miss fails the run.
The date scan is sympy-free; natural and SymPy-off stdout must match.
"""
from __future__ import annotations

import ast
import os
import random
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

SEED = 20261216
AS_OF = "2026-12-16"
REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "surface_dates.py"
WORDS = ("north", "south", "east", "west", "plain", "field")


def fail(label: str) -> None:
    print(f"FAMILY_FAIL {label}")
    raise SystemExit(1)


def child_env(home: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["LOCALAPPDATA"] = str(home)
    env["XDG_DATA_HOME"] = str(home)
    env.pop("BRAIN_VAULT_DIR", None)
    env.pop("BRAIN_DIR", None)
    return env


def platform_live(home: Path) -> Path:
    if os.name == "nt":
        return home / "SecondBrain" / "brain"
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "SecondBrain" / "brain"
    return home / "second-brain" / "brain"


def run(vault: Path, env: dict[str, str], *, block_sympy: bool) -> subprocess.CompletedProcess[str]:
    if not SCRIPT.is_file():
        fail("scanner missing")
    if block_sympy:
        code = (
            "import sys\n"
            "class _Block:\n"
            "    def find_spec(self, name, path, target=None):\n"
            "        if name == 'sympy' or name.startswith('sympy.'):\n"
            "            raise ModuleNotFoundError(name)\n"
            "        return None\n"
            "sys.meta_path.insert(0, _Block())\n"
            "import runpy\n"
            "sys.argv = sys.argv[1:]\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        cmd = [sys.executable, "-c", code, str(SCRIPT), "--vault-copy", str(vault), "--as-of", AS_OF]
    else:
        cmd = [sys.executable, str(SCRIPT), "--vault-copy", str(vault), "--as-of", AS_OF]
    return subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, check=False)


def snapshot(root: Path) -> list[tuple]:
    rows: list[tuple] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            rows.append(("link", rel))
        elif path.is_file():
            rows.append(("file", rel, path.read_bytes()))
        else:
            rows.append(("dir", rel))
    return rows


def plant(vault: Path) -> tuple[str, str, tuple[str, ...]]:
    rng = random.Random(SEED)
    vault.mkdir()
    (vault / ".sb-vault-copy").write_text("copy\n", encoding="utf-8")
    (vault / "notes").mkdir()
    as_of = date.fromisoformat(AS_OF)
    qualifying: list[tuple[str, str, int]] = []
    for i in range(6):
        day = (as_of + timedelta(days=i)).isoformat()
        rel = f"notes/n{rng.randrange(10**8):08d}.md"
        filler = " ".join(rng.choice(WORDS) for _ in range(4))
        body = f"{filler}\nstart {day}T09:00:00Z end\n" if i == 5 else f"{filler}\n{day}\n"
        raw = body.encode("utf-8")
        (vault / rel).write_bytes(raw)
        qualifying.append((day, rel, raw.find(day.encode("ascii"))))
    qualifying.sort()
    silent: list[str] = []

    def write(name: str, body: str) -> str:
        rel = f"notes/{name}.md"
        (vault / rel).write_text(body, encoding="utf-8")
        silent.append(rel)
        return rel

    before = (as_of - timedelta(days=2)).isoformat()
    write("before", f"earlier {before}\n")
    write("noiso", " ".join(rng.choice(WORDS) for _ in range(6)) + "\n")
    write("undated", "due 16 December 2026 or 16/12/2026 or 2026/12/20\n")
    write("invalid", "bad 2026-02-31 later\n")
    shown = "".join(f"{day}\t{rel}\t{offset}\n" for day, rel, offset in qualifying[:5])
    hidden = qualifying[5][0]
    banned = (hidden, before, "2026-02-31", *silent)
    return shown, hidden, banned


def refused(proc: subprocess.CompletedProcess[str]) -> bool:
    return proc.returncode != 0 and proc.stdout == ""


def sympy_names(source: str) -> list[str]:
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names if alias.name.split(".")[0] == "sympy"]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "sympy":
            found.append(node.module or "")
    return found


def main() -> None:
    if not SCRIPT.is_file():
        fail("scanner missing")
    with tempfile.TemporaryDirectory(prefix="sb-date-home-") as home_s, tempfile.TemporaryDirectory(prefix="sb-date-copy-") as work_s:
        _run_family(Path(home_s), Path(work_s))


def _run_family(home: Path, work: Path) -> None:
    env = child_env(home)
    vault = work / "copy"
    shown, hidden, banned = plant(vault)
    before = snapshot(vault)
    natural = run(vault, env, block_sympy=False)
    off = run(vault, env, block_sympy=True)
    after = snapshot(vault)
    if natural.returncode != 0 or natural.stdout != shown or natural.stderr != "":
        fail("shown")
    if off.returncode != 0 or off.stdout != natural.stdout:
        fail("sympy-off")
    for line in shown.splitlines():
        day, rel, offset_s = line.split("\t")
        raw = (vault / rel).read_bytes()
        offset = int(offset_s)
        if raw[offset:offset + len(day)] != day.encode("ascii"):
            fail("span")
    text = natural.stdout
    if hidden in text or any(item in text for item in banned):
        fail("must-not-fire")
    if before != after:
        fail("write")
    refusals = 0
    unmarked = work / "unmarked"
    unmarked.mkdir()
    (unmarked / "notes").mkdir()
    (unmarked / "notes" / "x.md").write_text(f"{AS_OF}\n", encoding="utf-8")
    if refused(run(unmarked, env, block_sympy=False)):
        refusals += 1
    else:
        fail("unmarked")
    live = platform_live(home)
    live.mkdir(parents=True)
    (live / ".sb-vault-copy").write_text("live\n", encoding="utf-8")
    if refused(run(live, env, block_sympy=False)):
        refusals += 1
    else:
        fail("equal-live")
    try:
        link = work / "link"
        link.symlink_to(live, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            fail("symlink")
        link = None
    if link is not None:
        if refused(run(link, env, block_sympy=False)):
            refusals += 1
        else:
            fail("symlink")
    if refused(run(REPO, env, block_sympy=False)):
        refusals += 1
    else:
        fail("in-repo")
    if sympy_names(SCRIPT.read_text(encoding="utf-8")):
        fail("sympy-import")
    if (live / "notes").exists():
        fail("live-read")
    print("OBSERVED shown 5")
    print("OBSERVED hidden_absent 1")
    print("OBSERVED must_not_fire 4")
    print(f"OBSERVED refusals {refusals}")
    print("OBSERVED byte_changes 0")
    print("OBSERVED modes identical")
    print("SEED 20261216")
    print("FAMILY_OK")


if __name__ == "__main__":
    main()
