"""Note-origin A1a-1 reader tests (card H-20261217-note-origin-a1a-1-reader-fn). T01-T09. Fake data only."""
import ast, os, re, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
INNER = "NOTE_ORIGIN_READER_INNER"  # recursion guard: set in the T09 child only
try:
    import sympy
except ImportError:
    sympy = None
from scripts import notes_store as ns  # noqa: E402

BODY = "Kiln fires Tuesday evenings every week."
FOUR = ("owner_note", "owner_import", "agent_capture", "web_clipper")
NW = ("agent_capture", "web_clipper")
SEPS = {"CR": "\r", "VT": "\x0b", "FF": "\x0c", "FS": "\x1c", "GS": "\x1d", "RS": "\x1e", "NEL": "\x85", "LS": "\u2028", "PS": "\u2029"}
PAD = [chr(c) for c in range(0x110000) if chr(c).isspace()]
def fm(lines, nl="\n"): return "---" + nl + nl.join(lines) + nl + "---" + nl + BODY + nl
def note(*lines): return fm(list(lines))

# ---- independent oracle: R1-R4 computed from the PLANTED frontmatter lines (never reads the generated text,
# never calls the reader or its helpers). Padding can itself be a line break, so each reading first splits the
# planted lines exactly as R1 splits that reading, then collects and normalises the origin values it finds. ----
KV, LI = re.compile(r"^([A-Za-z0-9_-]+):(?:\s+(.*)|\s*)$"), re.compile(r"^\s*-\s*(.*)$")
def o_comment(raw):  # drop a trailing " # comment" outside quotes
    q = None
    for i, ch in enumerate(raw):
        if q: q = None if ch == q else q
        elif ch in "\"'": q = ch
        elif ch == "#" and (i == 0 or raw[i - 1] in " \t"): return raw[:i]
    return raw
def o_scalar(raw):
    """The value a one-line scalar gives: quotes removed, double-quoted \\t and \\n decoded."""
    s = o_comment(raw).strip()
    if len(s) >= 2 and s[0] == s[-1] == '"': return s[1:-1].replace("\\t", "\t").replace("\\n", "\n")
    if len(s) >= 2 and s[0] == s[-1] == "'": return s[1:-1]
    return s
def o_items(lines):
    out, i = [], 0
    while i < len(lines):
        m = KV.match(lines[i]); j = i + 1
        if m:
            while j < len(lines) and not (KV.match(lines[j]) and not LI.match(lines[j])): j += 1
            if m.group(1) == "origin":
                raw = m.group(2) or ""
                val = [] if not o_comment(raw).strip() else o_scalar(raw)
                out.append("owner_note" if val == [] or val == "" else val if val in FOUR else val.strip() if val.strip() in NW else "unknown")
        i = j if m else i + 1
    return out
def o_block(lines):
    if not lines or lines[0].strip() != "---": return []
    for k, ln in enumerate(lines[1:], 1):
        if ln.strip() == "---": return lines[1:k]
    return []
def oracle(planted, lead=""):
    """planted: the frontmatter lines as planted (joined by LF). Returns the R4 result."""
    doc = (lead + "---\n" + "".join(ln + "\n" for ln in planted) + "---\n" + BODY + "\n").strip()
    seen = o_items(o_block(doc.splitlines())) + o_items(o_block([ln[:-1] if ln.endswith("\r") else ln for ln in doc.split("\n")]))
    if not seen: return "owner_note"
    if len(set(seen)) == 1: return seen[0]
    for v in seen:
        if v in NW: return v
    return "owner_import" if "owner_import" in seen else "unknown"
def lit(q, raw):
    if q == "dq": return '"' + raw.replace("\t", "\\t").replace("\n", "\\n") + '"'
    if q == "sq": return "'" + raw + "'"
    return raw
def variants(v):
    """The value plain, plus padded forms (leading, trailing, both) drawn from the 29-character padding set."""
    out = [("plain", v)]
    for i, p in enumerate(PAD):
        q = PAD[(i * 7 + 3) % len(PAD)]
        out += [(f"lead{i}", p + v), (f"trail{i}", v + p), (f"both{i}", p + v + q)]
    return out
DUPS = [(), ("agent_capture",), ("other",), ("owner_note", "agent_capture"), ("owner_import", "empty"),
        ("owner_import", "web_clipper", "owner_note"), ("empty", "other", "agent_capture")]  # 0-3 duplicate origin lines, cycled over the grid
def generated():
    """Yield (name, text, planted frontmatter lines)."""
    import itertools
    cyc = itertools.count()
    for v in list(FOUR) + ["other", ""]:
        for pn, pv in variants(v) if v in FOUR else [("plain", v)]:
            for qk in ("bare", "dq", "sq"):
                line = "origin: " + ('""' if pv == "" else lit(qk, pv))
                for ds in [DUPS[next(cyc) % len(DUPS)]]:  # one duplicate pattern per grid point; the cycle covers 0, 1, 2 and 3 lines
                    k = len(ds)
                    pre = ["origin: " + ('""' if d == "empty" else d) for d in ds]
                    tag = f"{v}_{pn}_{qk}_d{k}" + "".join("_" + d for d in ds)
                    yield f"plain_{tag}", fm(pre + [line]), pre + [line]
                    for sn, sep in SEPS.items():
                        for hid in ("agent_capture", "web_clipper", "owner_note"):
                            yield f"mixA_{sn}_{tag}_hid{hid}", fm(pre + [line, f"tags: []{sep}origin: {hid}"]), pre + [line, f"tags: []{sep}origin: {hid}"]
                            yield f"mixB_{sn}_{tag}_hid{hid}", fm(pre + [f"tags: []{sep}origin: {hid}", line]), pre + [f"tags: []{sep}origin: {hid}", line]
                            mc = pre + [line + sep + "---" + sep + "origin: " + hid]
                            yield f"mixC_{sn}_{tag}_hid{hid}", "---\n" + "".join(x + "\n" for x in mc) + "---\n" + BODY + "\n", mc
    yield "none", note("title: x"), ["title: x"]

class ReaderTests(unittest.TestCase):
    def eq(self, text, want, name=""):
        got = ns.read_recorded_origin(text)
        self.assertEqual(got, want, f"{name}: {text!r} -> {got}, want {want}")
    def test_01_generated_family_against_oracle(self):
        n, ks = 0, set()
        for name, text, planted in generated():
            n += 1; ks.add(int(re.search(r"_d(\d)", name).group(1)) if "_d" in name else 0)
            with self.subTest(name): self.assertEqual(ns.read_recorded_origin(text), oracle(planted), f"{name}: {text!r}")
        self.assertGreater(n, 5000, n)
        self.assertEqual(ks, {0, 1, 2, 3})
        self.assertEqual(len(PAD), 29)
        self.assertEqual(sorted(SEPS), ["CR", "FF", "FS", "GS", "LS", "NEL", "PS", "RS", "VT"])
        nb = [(["title: \"a: origin: agent_capture\""], ""), (["title: x"], ""), (["origin: |", "  origin: agent_capture"], ""),
              (["origin: owner_note"], ""), (["origin: owner_note"], "\n"), (['origin: "owner_note"'], ""), (["origin: owner_note # c"], ""),
              (["origin: owner_note", "origin: owner_note"], "")]
        for planted, lead in nb:
            text = lead + fm(planted)
            with self.subTest(neighbour=text): self.assertEqual(ns.read_recorded_origin(text), oracle(planted, lead), repr(text))
        body = note("title: x").replace(BODY, "line" + SEPS["LS"] + "origin: agent_capture")  # separator in the body
        with self.subTest(neighbour="body"): self.eq(body, oracle(["title: x"]))
        crlf = fm(["origin: owner_note"]).replace("\n", "\r\n")
        with self.subTest(neighbour="crlf"): self.eq(crlf, oracle(["origin: owner_note\r"]))
        for bad in ("\u200bowner_note", "\ufeffowner_note", "OWNER_NOTE"):
            with self.subTest(neighbour=bad): self.eq(note(f"origin: {bad}"), oracle([f"origin: {bad}"])); self.eq(note(f"origin: {bad}"), "unknown")
    def test_02_duplicates_by_name(self):
        for lines, want in ((("agent_capture", "owner_note"), "agent_capture"), (("owner_note", "agent_capture"), "agent_capture"),
                            (("web_clipper", "owner_note"), "web_clipper"), (("owner_note", "web_clipper"), "web_clipper"),
                            (("owner_import", "owner_note"), "owner_import"), (("owner_note", "agent_capture", "owner_note"), "agent_capture"),
                            (("owner_note", "owner_note"), "owner_note"), (("unknown", "owner_note"), "unknown")):
            t = note(*[f"origin: {x}" for x in lines])
            with self.subTest(lines): self.eq(t, want); self.eq(t.replace("\n", "\r\n"), want)
    def test_03_padded_owner_values_read_unknown(self):
        pads = {"dq_pad": '" {v} "', "sq_pad": "' {v} '", "dq_tab": '"\t{v}"', "dq_esc_tab": '"\\t{v}"', "dq_esc_nl": '"{v}\\n"', "dq_nbsp": '"\u00a0{v}"'}
        for v in ("owner_note", "owner_import"):
            for pn, form in pads.items():
                with self.subTest(v=v, pad=pn): self.eq(note("origin: " + form.format(v=v)), "unknown", pn)
    def test_04_padded_agent_and_clipper_rows(self):
        pads = {"dq_pad": '" {v} "', "sq_pad": "' {v} '", "dq_tab": '"\t{v}"', "dq_esc_tab": '"\\t{v}"', "dq_esc_nl": '"{v}\\n"', "dq_nbsp": '"\u00a0{v}"'}
        for v in NW:
            for pn, form in pads.items():
                with self.subTest(f"val_{pn}_{v}"): self.eq(note("origin: " + form.format(v=v)), v)
            for bad in ("\u200b" + v, v.upper()):
                with self.subTest(neighbour=bad): self.eq(note(f"origin: {bad}"), "unknown")
    def test_05_padded_agent_beside_exact_owner_note(self):
        for v in NW:
            for pad in (" {v} ", "\u00a0{v}", "{v}\\n"):
                l = '"' + pad.format(v=v) + '"'
                for lines in ((f"origin: {l}", "origin: owner_note"), ("origin: owner_note", f"origin: {l}")):
                    with self.subTest(v=v, pad=pad, lines=lines): self.eq(note(*lines), v)
    def test_06_owner_note_without_disagreement(self):
        cases = {"plain": "# Kiln\n" + BODY + "\n", "bom": "\ufeff# Kiln\n" + BODY + "\n", "bom_crlf": "\ufeff# Kiln\r\n" + BODY + "\r\n",
                 "crlf_plain": "# Kiln\r\n" + BODY + "\r\n", "no_origin_key": note("title: x"), "empty_frontmatter": "---\n---\n" + BODY + "\n",
                 "origin_no_value": note("origin:"), "origin_empty": note('origin: ""'), "blank_before": "\n" + note("origin: owner_note"),
                 "crlf_owner_note": note("origin: owner_note").replace("\n", "\r\n"), "bom_owner_note": "\ufeff" + note("origin: owner_note")}
        checked = 0
        for name, t in cases.items():
            with self.subTest(name):
                self.eq(t, "owner_note", name)
                nl = "\r\n" if "\r\n" in t else "\n"
                if name in ("plain", "bom", "bom_crlf", "crlf_plain"):  # no frontmatter: the added agent_capture line comes in a prepended frontmatter
                    nb = "---" + nl + "origin: agent_capture" + nl + "---" + nl + t
                else:  # add one agent_capture line before the closing ---
                    head, sep, tail = t.rpartition(nl + "---" + nl)
                    nb = head + nl + "origin: agent_capture" + sep + tail
                with self.subTest(neighbour=name):
                    self.eq(nb, "owner_note" if name == "bom_owner_note" else "agent_capture", name); checked += 1
        self.assertEqual(checked, len(cases))
    def test_07_no_caller_backstop_scan(self):
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.py"], capture_output=True, encoding="utf-8", errors="replace", check=True).stdout.split()
        scope = [f for f in files if (f.startswith(("scripts/", "tools/", "second_brain/", "dashboard/")) or "/" not in f) and f not in ("scripts/note_origin_reader_tests.py", "scripts/note_origin_wiring_tests.py")]
        self.assertGreater(len(scope), 100, len(scope))
        hits, defs = {}, 0
        for f in scope:
            for x in ast.walk(ast.parse((ROOT / f).read_bytes())):
                if "read_recorded_origin" in (getattr(x, "id", None), getattr(x, "attr", None), getattr(x, "value", None) if isinstance(x, ast.Constant) else None) or (isinstance(x, ast.alias) and x.name == "read_recorded_origin"):
                    hits[f] = hits.get(f, 0) + 1
                defs += isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name == "read_recorded_origin"
        self.assertEqual(hits, {"scripts/notes_store.py": 2}); self.assertEqual(defs, 1)
    def test_08_sympy_on(self):
        if os.environ.get(INNER) == "1" or sympy is None: self.skipTest("inner SymPy-off run")
        self.assertIn("sympy", sys.modules); print("T08 sympy", sympy.__version__, file=sys.stderr)
    def test_09_sympy_off_subprocess(self):
        if os.environ.get(INNER) == "1": self.skipTest("inner run")
        env = dict(os.environ, **{INNER: "1"})  # the child inherits BRAIN_VAULT_DIR, HOME and PYTHONPATH
        code = ("import sys\nsys.argv = [sys.argv[1], '-v']\nclass B:\n    def find_spec(self, n, *a):\n        if n.split('.')[0] == 'sympy': raise ImportError(n)\n"
                "sys.meta_path.insert(0, B())\nimport runpy\nrc = 0\ntry:\n    runpy.run_path(sys.argv[0], run_name='__main__')\n"
                "except SystemExit as e:\n    rc = e.code or 0\nprint('T09 inner: sympy_present=%s' % ('sympy' in sys.modules), file=sys.stderr)\nsys.exit(rc)\n")
        try:
            r = subprocess.run([sys.executable, "-c", code, str(Path(__file__).resolve())], env=env, cwd=ROOT, capture_output=True,
                               encoding="utf-8", errors="replace", timeout=900)
        except subprocess.TimeoutExpired:
            self.fail("T09 inner run timed out")
        ran = re.findall(r"^Ran (\d+) tests? in ", r.stderr, re.M)
        skipped = sorted(re.findall(r"^(\w+) \(\S+\) ... skipped ", r.stderr, re.M))
        self.assertEqual(r.returncode, 0, "T09 inner rc=%s" % r.returncode)
        self.assertEqual(ran, ["9"], "T09 inner ran=%s" % ran)
        self.assertIn("\nOK (skipped=2)\n", "\n" + r.stderr.replace("\r\n", "\n"))
        self.assertEqual(skipped, ["test_08_sympy_on", "test_09_sympy_off_subprocess"], skipped)
        self.assertIn("T09 inner: sympy_present=False", r.stderr)
        print("T09 inner: rc=0 ran=9 skipped=2 (T08, T09) sympy_present=False")

if __name__ == "__main__":
    unittest.main()
