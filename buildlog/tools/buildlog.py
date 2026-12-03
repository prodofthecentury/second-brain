#!/usr/bin/env python3
"""Second Brain build log tool. Pure stdlib, works on Windows and Linux.

  python tools/buildlog.py check            # validate every entry + the hash chain
  python tools/buildlog.py add entry.json   # append one new entry (fills id, prev_hash, hash)
  python tools/buildlog.py add --from-draft buildlog/ledger-drafts/Q-1-slug.json
  python tools/buildlog.py render           # rebuild LEDGER.md from ledger/entries.jsonl
  python tools/buildlog.py search WORD...   # find prior attempts before you start

The ledger is append-only. Entries are never edited or deleted. To correct an
entry, append a new one with "supersedes": "L-00NN" and explain why.
Each entry carries the sha256 of the previous entry, so any edit or deletion
breaks `check`.
"""
import hashlib, json, os, re, sys, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger" / "entries.jsonl"
OUT = ROOT / "LEDGER.md"
DRAFT_DIR = ROOT / "ledger-drafts"
QUEUE = ROOT / "QUEUE.md"
DRAFT_KEYS = {"author", "date", "area", "hypothesis", "tried", "measured", "result",
              "verdict", "why", "do_not_retry_unless", "evidence", "claim_status", "supersedes"}
KEEPER = "Ledger Keeper"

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
    for msg in _draft_hits(entries):
        print(msg)
        bad += 1
    print(f"{len(entries)} entries, {bad} problems")
    return bad == 0


def _norm_qid(token):
    m = re.fullmatch(r"[Qq]-0*(\d+)", str(token).strip())
    return f"Q-{int(m.group(1))}" if m else None


def _qid(name):
    m = re.match(r"([Qq]-\d+)", name)
    return _norm_qid(m.group(1)) if m else None


def _has_qid(e, qid):
    if _norm_qid(e.get("queue_id", "")) == qid:
        return True
    blob = json.dumps(e, ensure_ascii=False)
    return any(_norm_qid(tok) == qid for tok in re.findall(r"[Qq]-\d+", blob))


def _text_break(s):
    return "\n" in s or "\r" in s or s.lstrip(" \t").startswith("#")


def _same_or_child(path_s, root_s):
    if os.name == "nt":
        path_s, root_s = path_s.casefold(), root_s.casefold()
    return path_s == root_s or path_s.startswith(root_s + os.sep)


def _under_drafts(path):
    p = os.path.normpath(str(pathlib.Path(path).resolve()))
    r = os.path.normpath(str(DRAFT_DIR.resolve()))
    return _same_or_child(p, r)


def _queue_state(qid):
    text = QUEUE.read_text(encoding="utf-8") if QUEUE.is_file() else ""
    state = None
    for m in re.finditer(r"(?m)^##\s+([Qq]-\d+)\s+(\S+)", text):
        if _norm_qid(m.group(1)) == qid:
            state = m.group(2).rstrip(":")
    return state


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def _draft_hits(entries):
    if not DRAFT_DIR.is_dir():
        return []
    hits = []
    for p in sorted(DRAFT_DIR.glob("*.json")):
        qid = _qid(p.name)
        if qid and any(_has_qid(e, qid) for e in entries):
            hits.append(f"{p.name}: {qid} already has a ledger entry")
    return hits


def _commit(e, entries):
    e["id"] = f"L-{len(entries) + 1:04d}"
    e["prev_hash"] = entries[-1]["hash"] if entries else "GENESIS"
    e["hash"] = ""
    e["hash"] = h(e)
    errs = validate(e, e["prev_hash"], e["id"])
    if errs:
        sys.exit("not added:\n  " + "\n  ".join(errs))
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    return e["id"]


def add_from_draft(path):
    p = pathlib.Path(path).resolve()
    qid = _qid(p.name)
    if DRAFT_DIR.resolve() not in p.parents or p.suffix.lower() != ".json" or not qid:
        sys.exit("not added: draft must be Q-<id>-*.json inside ledger-drafts")
    entries = load()
    if any(_has_qid(e, qid) for e in entries):
        sys.exit(f"not added: {qid} already has a ledger entry")
    if not check(entries):
        sys.exit("ledger is broken; fix the chain before adding")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        sys.exit(f"not added: {ex}")
    if not isinstance(raw, dict):
        sys.exit("not added: draft must be a JSON object")
    bad = sorted(set(raw) - DRAFT_KEYS)
    if bad:
        sys.exit("not added: unknown field " + ",".join(bad))
    e = {k: v for k, v in raw.items() if k not in ("author", "date")}
    claim, verdict = str(e.get("claim_status", "")), str(e.get("verdict", ""))
    if claim != "UNVERIFIED" or verdict not in ("FAILED", "INCONCLUSIVE"):
        sys.exit("not added: draft cannot claim WORKED, REPRODUCED or VERIFIED")
    if any(_text_break(s) for s in _strings(e)):
        sys.exit("not added: newline, CR, or a line starting with #")
    found = [n for n in (_norm_qid(t) for t in re.findall(r"[Qq]-\d+", json.dumps(raw))) if n]
    if not found or any(n != qid for n in found):
        sys.exit("not added: draft Q-id does not match the filename")
    state = _queue_state(qid)
    if state is None:
        sys.exit(f"not added: {qid} is not in QUEUE.md")
    if state == "BLOCKED":
        sys.exit(f"not added: {qid} is BLOCKED")
    e["author"] = KEEPER
    e["date"] = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    e["queue_id"] = qid
    added = _commit(e, entries)
    render()
    p.unlink()
    print(f"added {added} from draft")


def add(path):
    if _under_drafts(path):
        sys.exit("not added: plain add refuses ledger-drafts; use add --from-draft")
    entries = load()
    if not check(entries):
        sys.exit("ledger is broken; fix the chain before adding")
    e = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    e.setdefault("date", datetime.datetime.now().astimezone().isoformat(timespec="minutes"))
    print(f"added {_commit(e, entries)}")
    render()


def fmt(v):
    if isinstance(v, dict):
        return "; ".join(f"{k}: {fmt(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(fmt(x) for x in v)
    return str(v)


def render():
    entries = load()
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
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name} ({len(entries)} entries)")


def search(words):
    words = [w.lower() for w in words]
    for e in load():
        blob = json.dumps(e, ensure_ascii=False).lower()
        if all(w in blob for w in words):
            print(f"{e['id']} [{e['verdict']}] {e['area']}: {e['hypothesis']}")
            print(f"    do not retry unless: {e['do_not_retry_unless']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "check":
        sys.exit(0 if check() else 1)
    elif a[0] == "add" and len(a) == 3 and a[1] == "--from-draft":
        add_from_draft(a[2])
    elif a[0] == "add" and len(a) == 2:
        add(a[1])
    elif a[0] == "render":
        render()
    elif a[0] == "search" and len(a) > 1:
        search(a[1:])
    else:
        print(__doc__)
        sys.exit(2)
