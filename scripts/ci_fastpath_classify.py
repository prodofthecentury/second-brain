"""Classify a pull request as docs_only or full. Stdlib only; fail closed."""
import json, os, re, subprocess, sys
ALLOW = {"buildlog/LEDGER.md", "buildlog/ledger/entries.jsonl"}
SKILL, HEX40 = re.compile(r"^\.cursor/skills/[a-z0-9-]+/SKILL\.md$"), re.compile(r"^[0-9a-f]{40}$")

def _unsafe(path):
    return (not path) or path[0] == "/" or ".." in path.split("/") or "\\" in path or (len(path) > 1 and path[1] == ":")

def classify(event_name, entries, diff_ok):
    if event_name != "pull_request" or not diff_ok or not entries: return "full"
    ok = all(m == "100644" and not _unsafe(p) and (p in ALLOW or SKILL.match(p)) for p, m in entries)
    return "docs_only" if ok else "full"

def parse_raw(data):
    parts, out, i = data.split(b"\0"), [], 0
    while i < len(parts) and parts[i]:
        rec = parts[i]
        if rec[:1] != b":": raise ValueError("raw")
        bits = rec[1:].decode("ascii").split(); i += 1
        path = parts[i].decode("utf-8", "surrogateescape"); i += 1
        if bits[4][:1] in "RC":
            path = parts[i].decode("utf-8", "surrogateescape"); i += 1
        out.append((path, bits[1]))
    return out

def load_entries(base):
    if subprocess.run(["git", "fetch", "--no-tags", "--depth=1", "origin", base], capture_output=True).returncode: return None
    diffed = subprocess.run(["git", "diff", "--raw", "--no-renames", "-z", base, "HEAD"], capture_output=True)
    return None if diffed.returncode else parse_raw(diffed.stdout)

def emit(mode):
    dest, line = os.environ.get("GITHUB_OUTPUT"), "mode=%s\n" % mode
    open(dest, "a", encoding="utf-8").write(line) if dest else sys.stdout.write(line)

def _base_sha():
    if os.environ.get("BASE_SHA"): return os.environ["BASE_SHA"]
    try: return json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))["pull_request"]["base"]["sha"]
    except (KeyError, OSError, TypeError, ValueError): return ""

def main():
    event, base = os.environ.get("GITHUB_EVENT_NAME") or "", _base_sha()
    try:
        if event != "pull_request" or not HEX40.match(base): emit("full"); return 0
        entries = load_entries(base)
        emit("full" if entries is None else classify(event, entries, True)); return 0
    except (OSError, ValueError, subprocess.SubprocessError, UnicodeError):
        emit("full"); return 0

if __name__ == "__main__": raise SystemExit(main())
