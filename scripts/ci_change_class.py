"""Fail-closed docs/ledger CI path classifier. Stdlib only."""
from __future__ import annotations
import argparse, os, subprocess, sys
from pathlib import Path

FAST_PREFIXES = ("docs/", "buildlog/")
FAST_SUFFIXES = (".md", ".txt", ".jsonl")
FULL_EXACT = frozenset({"buildlog/loop-allowlist.txt"})

def normalize_git_path(raw: str) -> str | None:
    if not isinstance(raw, str) or not raw or raw.strip() != raw:
        return None
    if any(ch in raw for ch in ("\\", ":", "\0", "\n", "\r")) or raw.startswith(("/", "./")) or raw.endswith("/"):
        return None
    if any(p in ("", ".", "..") for p in raw.split("/")):
        return None
    return raw

def is_fast_path(path: str) -> bool:
    norm = normalize_git_path(path)
    return bool(norm and norm not in FULL_EXACT and norm.startswith(FAST_PREFIXES) and norm.endswith(FAST_SUFFIXES))

def classify_paths(paths) -> str:
    if not paths:
        return "full"
    for path in paths:
        if not is_fast_path(path):
            return "full"
    return "fast"

def parse_name_status_z(data: bytes) -> list[str] | None:
    if not data:
        return []
    parts = data.split(b"\0")
    if parts[-1] == b"":
        parts = parts[:-1]
    paths, i = [], 0
    try:
        while i < len(parts):
            status = parts[i].decode("utf-8"); i += 1
            if not status:
                return None
            need = 2 if status[0] in ("R", "C") else 1
            if i + need > len(parts):
                return None
            for _ in range(need):
                paths.append(parts[i].decode("utf-8")); i += 1
    except UnicodeDecodeError:
        return None
    return paths

def git_changed_paths(repo: Path, base: str, head: str) -> list[str] | None:
    if not base or not head or ".." in base or ".." in head or base.startswith("-") or head.startswith("-"):
        return None
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-C", str(Path(repo).resolve()), "diff", "--name-status", "-z", "-M", f"{base}...{head}"], capture_output=True, env=env)
    return None if proc.returncode != 0 else parse_name_status_z(proc.stdout)

def classify_git(repo: Path, base: str, head: str) -> str:
    paths = git_changed_paths(repo, base, head)
    return "full" if paths is None else classify_paths(paths)

def emit(full_matrix: bool) -> None:
    line = f"full_matrix={'true' if full_matrix else 'false'}"
    print(line)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default="."); p.add_argument("--base", default=""); p.add_argument("--head", default="HEAD")
    p.add_argument("--force-full", action="store_true"); p.add_argument("--paths", nargs="*", default=None)
    args = p.parse_args(argv)
    try:
        if args.force_full:
            emit(True); return 0
        verdict = classify_paths(args.paths) if args.paths is not None else classify_git(Path(args.repo), args.base, args.head)
        emit(verdict != "fast")
        return 0
    except Exception as exc:
        print(f"classify error: {exc}", file=sys.stderr)
        emit(True)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
