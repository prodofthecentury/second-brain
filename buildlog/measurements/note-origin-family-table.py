"""Note-origin family table (card H-20261217-note-origin-a1-0b-table-mutants-v3, sections 3-4).
Compares four 0a runner files (base sympy, base off, candidate sympy, candidate off) per shape and per family.
Exit 0 only if every input check passes, raises, losses, unknown writes, non-four writes and errors are 0, and every
--expect count matches. Output is deterministic. LIMIT counts follow ruling 49bc0545 (not gated on master-against-master).
Vault guard: refuses when TMPDIR, TEMP, TMP or tempfile.gettempdir() (or a realpath) is equal to, inside or an ancestor of
BRAIN_VAULT_DIR or <repo>/brain, then points BRAIN_VAULT_DIR at a fresh nonexistent path. A BRAIN_VAULT_DIR that does not
exist holds no vault and is treated as unset. Windows backslash and letter-case handling: NOT MEASURED."""
import atexit, hashlib, json, os, re, shutil, sys, tempfile
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PINS = ("da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84", "2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c")
USAGE = ("usage: note-origin-family-table.py <base sympy.json> <base off.json> <cand sympy.json> <cand off.json> "
         "--expect changed=N,down=N,families=N [--expect-limit 21=N,30=N,103=N] [--compare-outside-reader] [--master-pins]")
OWN, NOTOWN, AOWN, ANOT = {"owner_note", "owner_import"}, {"agent_capture", "web_clipper"}, {"user_local", "imported_unknown"}, {"mcp_local", "web_clipper"}
LOWN = {"origin: owner_note, unverified", "origin: owner_import, unverified"}
REC = ("rec0", "rec1", "rec2", "search0")
ATOM = ("atom0", "atom1", "atom2")
LAB = ("label0", "label1", "label2")
class Fail(Exception): pass
def J(o): return json.dumps(o, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def fam(n):
    k = re.sub(r"_(owner_note|owner_import|agent_capture|web_clipper|Owner_Note|unknown|\"\"|hid\w+)", "", n)
    return re.sub(r"_(CR|VT|FF|FS|GS|RS|NEL|LS|PS)(_|$)", r"_SEP\2", k)
def ov(line):
    v = (line[7:] if line.startswith("origin:") else line).strip()
    return v[:-1] if v.endswith("\r") else v
def guard(env=os.environ):
    norm = lambda p: os.path.normcase(os.path.abspath(p))
    both = lambda p: [norm(p), norm(os.path.realpath(p))]
    bv = env.get("BRAIN_VAULT_DIR", "")
    vaults = both(ROOT / "brain") + (both(bv) if bv.strip() and os.path.exists(bv) else [])
    temps = [env[k] for k in ("TMPDIR", "TEMP", "TMP") if env.get(k, "").strip()] + [tempfile.gettempdir()]
    for t in (x for p in temps for x in both(p)):
        for v in vaults:
            if t == v or t.startswith(v.rstrip(os.sep) + os.sep) or v.startswith(t.rstrip(os.sep) + os.sep):
                raise Fail(f"refused: temp dir {t} overlaps vault {v}")
    fake = tempfile.mkdtemp(prefix="note-origin-0b-")
    atexit.register(shutil.rmtree, fake, True)
    env["BRAIN_VAULT_DIR"] = os.path.join(fake, "no-vault")
def kv(s, keys):
    d = dict(p.split("=", 1) for p in s.split(","))
    if sorted(d) != sorted(keys) or not all(v.isascii() and v.isdigit() for v in d.values()):
        raise Fail(USAGE)
    return {k: int(v) for k, v in d.items()}
def parse(argv):
    a, pos, opt = list(argv), [], {}
    while a:
        x = a.pop(0)
        if x in ("--expect", "--expect-limit") and x not in opt and a and not a[0].startswith("-"):
            opt[x] = a.pop(0)
        elif x in ("--compare-outside-reader", "--master-pins") and x not in opt:
            opt[x] = True
        elif x.startswith("-") or len(pos) == 4:
            raise Fail(USAGE)
        else:
            pos.append(x)
    if len(pos) != 4 or "--expect" not in opt: raise Fail(USAGE)
    lim = kv(opt["--expect-limit"], ("21", "30", "103")) if "--expect-limit" in opt else None
    return pos, opt, kv(opt["--expect"], ("changed", "down", "families")), lim
def load(path, i, pins):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        rows, meta = d["rows"], d["meta"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Fail(f"{path}: unreadable ({type(e).__name__})")
    if not isinstance(rows, dict) or len(rows) != 1136: raise Fail(f"{path}: rows must be a dict of 1136 shapes")
    rh, ch = sha(J(rows)), sha(J(d.get("counts")))
    if (rh, ch) != (meta.get("rows_sha256"), meta.get("counts_sha256")):
        raise Fail(f"{path}: recomputed hashes differ from meta")
    if pins and i < 2 and (rh, ch) != PINS: raise Fail(f"{path}: base hashes differ from the master pins")
    if meta.get("mode_proof") is not True or meta.get("mode") != ("sympy", "off")[i % 2]:
        raise Fail(f"{path}: mode_proof or mode wrong for position {i + 1}")
    vals = [v for r in rows.values() for x in r.values() for v in (x if isinstance(x, list) else [x])]
    bad = (meta.get("err_values") or meta.get("edit_errors") or any(isinstance(v, str) and v.startswith("ERR ") for v in vals)
           or any(r.get(k) is not None for r in rows.values() for k in ("err1", "err2"))
           or any(r.get(k) is not True for r in rows.values() for k in ("e1", "e2")))
    if bad:
        raise Fail(f"{path}: ERR value, err1/err2 set, e1/e2 not true or meta error counts")
    return rows
def compare(bs, cs, outside_reader):
    cols = ("w0", "w1", "w2") + REC + ATOM + LAB + ("err1", "err2", "e1", "e2") + (() if outside_reader else ("reader",))
    t = dict.fromkeys(("changed", "down", "raises", "losses", "unknown_writes", "nonfour_writes", "errors"), 0)
    shapes = []
    for n in sorted(bs):
        b, c = bs[n], cs[n]
        if any(b.get(k) != c.get(k) for k in cols):
            t["changed"] += 1
            shapes.append(n)
        t["down"] += any(b.get(k) in OWN and c.get(k) not in OWN for k in REC)
        for k in REC:
            t["raises"] += b.get(k) not in OWN and c.get(k) in OWN
            t["losses"] += b.get(k) in NOTOWN and c.get(k) not in NOTOWN
        for k in ATOM:
            t["raises"] += b.get(k) not in AOWN and c.get(k) in AOWN
            t["losses"] += b.get(k) in ANOT and c.get(k) not in ANOT
        for k in LAB:
            t["raises"] += b.get(k) not in LOWN and c.get(k) in LOWN
            t["losses"] += "not owner-written" in str(b.get(k)) and "not owner-written" not in str(c.get(k))
        for k in ("w1", "w2"):
            bv, cv = {ov(x) for x in b.get(k) or []}, {ov(x) for x in c.get(k) or []}
            t["raises"] += bool(cv & OWN) and not bv & OWN
            t["unknown_writes"] += "unknown" in cv
            t["nonfour_writes"] += bool(cv - OWN - NOTOWN - {"unknown"})
    return t, shapes
def limits(rows):
    nl = lambda w: [x.rstrip("\r") for x in w or []]
    l30 = [n for n, r in rows.items() if nl(r.get("w0")) == [] and "origin: owner_note" in nl(r.get("w1"))]
    l21 = [n for n in l30 if not n.startswith("key_lead_") and n != "cr_only_owner_note"]  # 49bc0545: 30 = 21 + 8 key_lead + cr_only_owner_note
    l103 = [n for n, r in rows.items() if r.get("rec0") == "unknown" and nl(r.get("w1")) == ["origin: owner_import"]]
    return {"21": len(l21), "30": len(l30), "103": len(l103)}
def main(argv):
    try:
        guard()
        paths, opt, exp, lim = parse(argv)
        D = [load(p, i, "--master-pins" in opt) for i, p in enumerate(paths)]
        if not set(D[0]) == set(D[1]) == set(D[2]) == set(D[3]):
            raise Fail("shape names differ between files")
        if D[0] != D[1] or D[2] != D[3]:
            raise Fail("sympy and off rows differ within a tree")
        t, shapes = compare(D[0], D[2], "--compare-outside-reader" in opt)
    except (Fail, AttributeError, TypeError) as e:
        print(f"FAIL {e}")
        return 1, None
    t["families"] = len({fam(n) for n in D[0]})
    for f, c in sorted(Counter(fam(n) for n in shapes).items()): print(f"family {f} changed={c}")
    print(" ".join(f"{k}={t[k]}" for k in sorted(t)))
    L = {m: limits(D[i]) for m, i in (("sympy", 2), ("off", 3))}
    for m in L: print(f"limit {m} " + " ".join(f"{k}={v}" for k, v in L[m].items()))
    bad_exp = [k for k in exp if exp[k] != t[k]]
    bad_lim = [m for m in L if lim is not None and L[m] != lim]
    nonzero = [k for k in ("raises", "losses", "unknown_writes", "nonfour_writes", "errors") if t[k]]
    rc = 1 if bad_exp or bad_lim or nonzero else 0
    print("RESULT " + ("PASS" if rc == 0 else f"FAIL expect={bad_exp} limit={bad_lim} nonzero={nonzero}"))
    return rc, t
if __name__ == "__main__": sys.exit(main(sys.argv[1:])[0])
