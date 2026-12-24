#!/usr/bin/env python3
"""Second Brain build log tool. Pure stdlib, works on Windows and Linux.

  python tools/buildlog.py check            # validate every entry + the hash chain
  python tools/buildlog.py add entry.json   # append one new entry (fills id, prev_hash, hash)
  python tools/buildlog.py render           # rebuild LEDGER.md from ledger/entries.jsonl
  python tools/buildlog.py search WORD...   # find prior attempts before you start

The ledger is append-only. Entries are never edited or deleted. To correct an
entry, append a new one with "supersedes": "L-00NN" and explain why.
Each entry carries the sha256 of the previous entry, so any edit or deletion
breaks `check`.
"""
import hashlib, json, sys, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger" / "entries.jsonl"
OUT = ROOT / "LEDGER.md"
PACKS = ROOT.parent / "knowledge-packs"
PACK_SUFFIXES = (".md", ".json")
PACK_LABEL = "[PACK REFERENCE \u2014 NOT A LEDGER VERDICT]"

VERDICTS = {"WORKED", "FAILED", "INCONCLUSIVE"}
CLAIM = {"REPRODUCED", "UNVERIFIED"}
AREAS = {"reasoning", "memory", "distiller", "harness", "sandbox", "packs",
         "process", "laptop", "security", "other"}
REQUIRED = ["id", "date", "author", "area", "hypothesis", "tried", "measured",
            "result", "verdict", "why", "do_not_retry_unless", "evidence",
            "claim_status", "prev_hash", "hash"]
STR_FIELDS = ["date", "author", "area", "hypothesis", "why", "do_not_retry_unless"]


def canon(e):
    body = {k: v for k, v in e.items() if k != "hash"}
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(e):
    return hashlib.sha256(canon(e).encode("utf-8")).hexdigest()


def load():
    if not LEDGER.exists():
        return []
    out = []
    with open(LEDGER, encoding="utf-8", newline="") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as ex:
                    sys.exit(f"line {n}: bad JSON: {ex}")
    return out


def validate(e, prev_hash, expect_id):
    errs = []
    for k in REQUIRED:
        if k not in e or e[k] in ("", None, [], {}):
            errs.append(f"missing {k}")
    if errs:
        return errs
    if e["id"] != expect_id:
        errs.append(f"id {e['id']} should be {expect_id}")
    if e["verdict"] not in VERDICTS:
        errs.append(f"verdict must be one of {sorted(VERDICTS)}")
    if e["claim_status"] not in CLAIM:
        errs.append(f"claim_status must be one of {sorted(CLAIM)}")
    if e["area"] not in AREAS:
        errs.append(f"area must be one of {sorted(AREAS)}")
    for k in STR_FIELDS:
        if not isinstance(e[k], str):
            errs.append(f"{k} must be a string")
    m = e["measured"]
    if not isinstance(m, dict) or not m.get("command"):
        errs.append("measured.command is required (exact command, or 'NONE: <reason>')")
    elif e["verdict"] == "WORKED" and str(m.get("command", "")).startswith("NONE"):
        errs.append("a WORKED verdict needs a real reproducible command")
    if e["verdict"] == "WORKED" and e["claim_status"] != "REPRODUCED":
        errs.append("WORKED requires claim_status REPRODUCED (someone other than the author re-ran it)")
    if e["prev_hash"] != prev_hash:
        errs.append("prev_hash does not match the previous entry (ledger was edited?)")
    if e["hash"] != h(e):
        errs.append("hash mismatch (entry was edited after it was written)")
    return errs


def check(entries=None):
    entries = load() if entries is None else entries
    prev, bad = "GENESIS", 0
    for i, e in enumerate(entries, 1):
        for err in validate(e, prev, f"L-{i:04d}"):
            print(f"{e.get('id', '?')}: {err}")
            bad += 1
        prev = e.get("hash", "")
    try:
        same = OUT.read_bytes() == render_bytes(entries)
    except OSError:
        same = False
    if not same:
        print("LEDGER.md: missing or differs from the render of ledger/entries.jsonl")
        bad += 1
    print(f"{len(entries)} entries, {bad} problems")
    return bad == 0


def add(path):
    entries = load()
    if not check(entries):
        sys.exit("ledger is broken; fix the chain before adding")
    e = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    e["id"] = f"L-{len(entries) + 1:04d}"
    e.setdefault("date", datetime.datetime.now().astimezone().isoformat(timespec="minutes"))
    e["prev_hash"] = entries[-1]["hash"] if entries else "GENESIS"
    e["hash"] = ""
    e["hash"] = h(e)
    errs = validate(e, e["prev_hash"], e["id"])
    if errs:
        sys.exit("not added:\n  " + "\n  ".join(errs))
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"added {e['id']}")
    render()


def fmt(v):
    if isinstance(v, dict):
        return "; ".join(f"{k}: {fmt(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(fmt(x) for x in v)
    return str(v)


def render_bytes(entries):
    lines = ["# Ledger (generated from ledger/entries.jsonl; do not edit by hand)", "",
             "| id | date | area | verdict | hypothesis |", "|---|---|---|---|---|"]
    for e in entries:
        lines.append(f"| {e['id']} | {e['date'][:10]} | {e['area']} | {e['verdict']} | "
                     f"{e['hypothesis'].replace('|', '/')} |")
    for e in entries:
        lines += ["", f"## {e['id']} [{e['verdict']}] {e['area']}: {e['hypothesis']}", "",
                  f"- Date: {e['date']}. Author: {e['author']}. Claim status: {e['claim_status']}.",
                  f"- Tried: {fmt(e['tried'])}",
                  f"- Measured: {fmt(e['measured'])}",
                  f"- Result: {fmt(e['result'])}",
                  f"- Why: {e['why']}",
                  f"- Do not retry unless: {e['do_not_retry_unless']}",
                  f"- Evidence: {fmt(e['evidence'])}"]
        if e.get("supersedes"):
            lines.append(f"- Supersedes: {e['supersedes']}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def render():
    entries = load()
    OUT.write_bytes(render_bytes(entries))
    print(f"wrote {OUT.name} ({len(entries)} entries)")


def search(words):
    words = [w.lower() for w in words]
    for e in load():
        blob = json.dumps(e, ensure_ascii=False).lower()
        if all(w in blob for w in words):
            print(f"{e['id']} [{e['verdict']}] {e['area']}: {e['hypothesis']}")
            print(f"    do not retry unless: {e['do_not_retry_unless']}")


def _pack_claim_status(text):
    """Return the YAML-frontmatter claim_status value, or '' when absent. No deps."""
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    if end < 0:
        return ""
    for line in text[3:end].splitlines():
        s = line.strip()
        if s.lower().startswith("claim_status:"):
            return s.split(":", 1)[1].strip().strip('"').strip("'")
    return ""


def search_packs(words):
    """Opt-in: scan committed knowledge-packs chunks. Hits are reference material,
    never ledger verdicts: every printed line carries PACK_LABEL and the raw
    claim_status (when the chunk declares one) so nothing can be mistaken for
    a WORKED/FAILED/INCONCLUSIVE verdict."""
    words_l = [w.lower() for w in words]
    if not PACKS.is_dir():
        return
    for path in sorted(PACKS.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in PACK_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if all(w in text.lower() for w in words_l):
            rel = path.relative_to(ROOT.parent).as_posix()
            status = _pack_claim_status(text)
            tag = PACK_LABEL + (f" claim_status={status}" if status else "")
            print(f"{rel}  {tag}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "check":
        sys.exit(0 if check() else 1)
    elif a[0] == "add" and len(a) == 2:
        add(a[1])
    elif a[0] == "render":
        render()
    elif a[0] == "search" and len(a) > 1:
        packs = "--packs" in a[1:]
        words = [w for w in a[1:] if w != "--packs"]
        if not words:
            print(__doc__)
            sys.exit(2)
        search(words)
        if packs:
            search_packs(words)
    else:
        print(__doc__)
        sys.exit(2)
