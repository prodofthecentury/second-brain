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
import hashlib, json, os, sys, pathlib, datetime, stat

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger" / "entries.jsonl"
OUT = ROOT / "LEDGER.md"
PACKS = ROOT.parent / "knowledge-packs"
PACK_SUFFIXES = {".md", ".json"}
PACK_LABEL = "[PACK REFERENCE]"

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


class PacksError(Exception):
    pass


def _linkish(path):
    p = pathlib.Path(path)
    try:
        if p.is_symlink():
            return True
        if os.name == "nt":
            return bool(os.lstat(p).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return True
    return False


def _inside(path, root):
    try:
        path.resolve().relative_to(root)
        return True
    except (ValueError, OSError):
        return False


def _pack_files(root):
    if _linkish(root) or not root.is_dir():
        raise PacksError("packs root missing or is a link")
    root_res = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        here = pathlib.Path(dirpath)
        if _linkish(here) or not _inside(here, root_res):
            raise PacksError("packs path escaped the packs root")
        kept = []
        for name in dirnames:
            child = here / name
            if _linkish(child) or not _inside(child, root_res):
                raise PacksError("symlink or junction in knowledge-packs")
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = here / name
            if _linkish(path) or not _inside(path, root_res):
                raise PacksError("symlink or escaped file in knowledge-packs")
            if path.suffix.lower() in PACK_SUFFIXES and path.is_file():
                yield path


def search_packs(words):
    words_l = [w.lower() for w in words]
    hits = []
    for path in _pack_files(PACKS):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as ex:
            raise PacksError(f"unreadable pack file: {ex}") from ex
        low = text.lower()
        if all(w in low for w in words_l):
            score = sum(low.count(w) for w in words_l)
            rel = path.relative_to(PACKS.parent).as_posix()
            hits.append((-score, rel))
    hits.sort()
    for neg, rel in hits:
        print(f"{rel}  score={-neg}  {PACK_LABEL}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "check":
        sys.exit(0 if check() else 1)
    elif a[0] == "add" and len(a) == 2:
        add(a[1])
    elif a[0] == "render":
        render()
    elif a[0] == "search" and len(a) > 1:
        if "--packs" not in a[1:]:
            search(a[1:])
        else:
            words = [w for w in a[1:] if w != "--packs"]
            if not words:
                print(__doc__)
                sys.exit(2)
            search(words)
            try:
                search_packs(words)
            except PacksError as ex:
                print(str(ex), file=sys.stderr)
                sys.exit(1)
    else:
        print(__doc__)
        sys.exit(2)
