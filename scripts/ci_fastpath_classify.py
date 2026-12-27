"""Fail-closed CI classifier: record mode=docs_only or mode=full for a pull request (card H-20261226, v8).
ci.yml runs the BASE commit's copy with `python -I -S` (standard library only), before any pull request code."""
import os, re, subprocess
ALLOW = (r"buildlog/LEDGER\.md", r"buildlog/ledger/entries\.jsonl", r"\.cursor/skills/[a-z0-9-]+/SKILL\.md")
DIFF = ("git", "diff", "--raw", "--no-renames", "--ignore-submodules=none", "-z")
def safe_path(path: str) -> bool:
    return not (".." in path or path.startswith("/") or "\\" in path or re.match(r"[A-Za-z]:", path))
def allowed(path: str, mode: str) -> bool:
    return mode == "100644" and safe_path(path) and any(re.fullmatch(p, path) for p in ALLOW)
def classify(event_name: str, entries: list, diff_ok: bool = True) -> str:
    if event_name != "pull_request" or not diff_ok or not entries: return "full"
    return "docs_only" if all(allowed(path, mode) for path, mode in entries) else "full"
def parse(raw: bytes) -> list:
    """(path, new_mode) pairs from `git diff --raw --no-renames -z`; anything unexpected raises."""
    if not raw: return []
    fields = raw[:-1].split(b"\0")
    if not raw.endswith(b"\0") or len(fields) % 2: raise ValueError("truncated diff output")
    entries = []
    for meta, path in zip(fields[::2], fields[1::2]):
        match = re.fullmatch(rb":[0-7]{6} ([0-7]{6}) [0-9a-f]+ [0-9a-f]+ [ADMT]", meta)
        if not match or not path: raise ValueError("unexpected diff record")
        entries.append((path.decode("utf-8"), match[1].decode("ascii")))
    return entries
def diff_entries(base: str, cwd: str | None = None) -> tuple:
    if not re.fullmatch(r"[0-9a-f]{40}", base): return [], False
    try:
        done = subprocess.run([*DIFF, base, "HEAD"], cwd=cwd, capture_output=True, check=True, timeout=120)
        return parse(done.stdout), True
    except (OSError, subprocess.SubprocessError, ValueError): return [], False
def main() -> None:
    entries, diff_ok = diff_entries(os.environ.get("BASE_SHA", ""))
    mode = classify(os.environ.get("EVENT_NAME", ""), entries, diff_ok)
    print(f"ci fastpath: {len(entries)} changed paths, diff_ok={diff_ok}, mode={mode}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8", newline="\n") as out: out.write(f"mode={mode}\n")
if __name__ == "__main__": main()
