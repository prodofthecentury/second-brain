"""Note-origin outcome runner (card H-20261217-note-origin-a1-0a-measure-v2, sections 5-6). Fake vaults in a temp dir only.
Usage from the root of the tree under test: PYTHONPATH=<tree root> python buildlog/measurements/note-origin-outcomes.py <sympy|off> <out.json> [--expect]
Exit 0 only if 1,136 rows are counted, 0 ERR values, 0 edit errors, both edits present, 0 label mismatches, the mode proof holds
and, with --expect, rows_sha256 and counts_sha256 equal KNOWN[mode]."""
import sys
if len(sys.argv) < 3 or sys.argv[1] not in ("sympy", "off") or set(sys.argv[3:]) - {"--expect"} or sys.argv[2].startswith("-"):
    raise SystemExit("usage: note-origin-outcomes.py <sympy|off> <out.json> [--expect]")
MODE, OUT, EXPECT = sys.argv[1], sys.argv[2], "--expect" in sys.argv[3:]
if MODE == "off":
    class _Block:
        def find_spec(self, name, path=None, target=None):
            if name == "sympy" or name.startswith("sympy."):
                raise ImportError("sympy blocked (off mode)")
            return None
    sys.meta_path.insert(0, _Block())
else:
    import sympy  # noqa: F401
import atexit, hashlib, importlib.util, json, os, shutil, tempfile
from pathlib import Path
_K = ("da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84", "2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c")
KNOWN = {"sympy": _K, "off": _K}  # (rows_sha256, counts_sha256) on master 6ab91f7e, card section 6
WANT = KNOWN[MODE]
BASE = Path(tempfile.mkdtemp(prefix="note-origin-outcomes-")); atexit.register(shutil.rmtree, BASE, True)
os.environ["BRAIN_VAULT_DIR"] = str(BASE / "no-vault")  # absent; every vault below is explicit
_spec = importlib.util.spec_from_file_location("note_origin_corpus", Path(__file__).resolve().with_name("note-origin-corpus.py"))
corpus = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(corpus)
from scripts import notes_store as ns  # noqa: E402
BODY = corpus.BODY
FOUR = {"owner_note": "origin: owner_note, unverified", "owner_import": "origin: owner_import, unverified",
        "agent_capture": "origin: agent_capture, not owner-written, unverified", "web_clipper": "origin: web_clipper, not owner-written, unverified"}
COLS = ["w0", "w1", "w2", "reader", "rec0", "rec1", "rec2", "search0", "atom0", "atom1", "atom2", "label0", "label1", "label2", "err1", "err2"]
def label(o): return FOUR.get(o, "origin: unknown, unverified")
def sha(b): return hashlib.sha256(b).hexdigest()
def J(o): return json.dumps(o, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
def olines(data): return [ln.decode("utf-8") for ln in data.split(b"\n") if ln.startswith(b"origin:")]  # keeps a trailing \r
_n = [0]
def vault(data):
    _n[0] += 1; v = BASE / f"v{_n[0]}"; (v / "notes").mkdir(parents=True); (v / "notes" / "case.md").write_bytes(data)
    return v / "notes" / "case.md", ns.NotePaths.for_brain(str(v))
def err(e): return "ERR " + type(e).__name__
def atom(data):
    note, paths = vault(data)
    try:
        r = ns.verify_note_excerpt(note.name, BODY, actor="owner-measure", expected_note_sha256=sha(data), paths=paths)
        vals = [ln[len("origin:"):].strip() for ln in olines((Path(paths.atoms_dir) / r["atom_filename"]).read_bytes())]
        return vals[0] if len(vals) == 1 else "MULTI:" + ",".join(vals)
    except Exception as e:
        return err(e)
def rec(p):
    try:
        return ns.get_note("case.md", paths=p).origin
    except Exception as e:
        return err(e)
def run_case(text):
    data = text.encode("utf-8")
    f, p = vault(data)
    r = {"in": sha(data), "w0": olines(f.read_bytes()), "rec0": rec(p), "atom0": atom(data),
         "reader": ns.read_recorded_origin(text) if hasattr(ns, "read_recorded_origin") else "ABSENT"}
    try: hits = ns.search_notes("Kiln", paths=p); r["search0"] = hits[0].origin if hits else None
    except Exception as e: r["search0"] = err(e)
    for i in (1, 2):
        try:
            ns.update_note("case.md", f"Owner edited {i}. " + BODY + "\n", expected_sha256=sha(f.read_bytes()), paths=p)
            r[f"err{i}"] = None
        except Exception as e:
            r[f"err{i}"] = type(e).__name__
        now = f.read_bytes()
        r[f"w{i}"], r[f"e{i}"], r[f"rec{i}"], r[f"atom{i}"] = olines(now), f"Owner edited {i}. ".encode("utf-8") in now, rec(p), atom(now)
    for i in (0, 1, 2): r[f"label{i}"] = label(r[f"rec{i}"] if isinstance(r[f"rec{i}"], str) else "")
    return r
rows, mism = {}, 0
for name, text in corpus.cases().items():
    row = rows[name] = run_case(text)
    if hasattr(ns, "note_origin_label"):
        mism += sum(ns.note_origin_label(row[f"rec{i}"]) != row[f"label{i}"] for i in (0, 1, 2))
counts = {c: {} for c in COLS}
for row in rows.values():
    for c in COLS:
        counts[c][J(row[c])] = counts[c].get(J(row[c]), 0) + 1
errs = sum(1 for row in rows.values() for c in COLS if isinstance(row[c], str) and row[c].startswith("ERR "))
edit_errs = sum(1 for row in rows.values() if row["err1"] or row["err2"] or row["e1"] is not True or row["e2"] is not True)
sin = "sympy" in sys.modules
leaked = any("sympy" in Path(str(getattr(m, "__file__", None) or "")).parts for m in list(sys.modules.values()))
if MODE == "off":
    try:
        import sympy  # noqa: F401,F811
        proof = False
    except ImportError:
        proof = not sin and not leaked
else:
    proof = sin
meta = {"mode": MODE, "python": sys.version.split()[0], "sympy_in_sys_modules": sin,
        "sympy_version": getattr(sys.modules.get("sympy"), "__version__", None), "n": len(rows),
        "rows_sha256": sha(J(rows).encode("ascii")), "counts_sha256": sha(J(counts).encode("ascii")),
        "err_values": errs, "edit_errors": edit_errs, "label_mismatches": mism, "mode_proof": proof}
Path(OUT).write_bytes((J({"counts": counts, "meta": meta, "rows": rows}) + "\n").encode("ascii"))
print(J(meta))
ok = len(rows) == 1136 and errs == 0 and edit_errs == 0 and mism == 0 and proof
sys.exit(0 if ok and (not EXPECT or (meta["rows_sha256"], meta["counts_sha256"]) == WANT) else 1)
