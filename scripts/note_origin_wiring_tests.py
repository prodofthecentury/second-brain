"""Note-origin A1a-2a wiring tests (card H-20261217-note-origin-a1a-2a-wiring). W01-W11. Fake vaults only."""
import hashlib, importlib.util, os, random, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
INNER = "NOTE_ORIGIN_WIRING_INNER"
try: import sympy
except ImportError: sympy = None
from scripts import notes_store as ns  # noqa: E402
from scripts.memory_format import split_frontmatter  # noqa: E402
import note_origin_reader_tests as rt  # noqa: E402
BODY, FOUR = rt.BODY, rt.FOUR
ATOM = {"owner_note": "user_local", "owner_import": "imported_unknown", "agent_capture": "mcp_local", "web_clipper": "web_clipper"}
OWNER = ("owner_note", "user_local", "origin: owner_note, unverified")
_spec = importlib.util.spec_from_file_location("note_origin_corpus", ROOT / "buildlog" / "measurements" / "note-origin-corpus.py")
corpus = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(corpus)
CASES = corpus.cases()

SEED = 20261226
def stratum(name):
    if name == "none": return ("none", "none", "none", "none", "0")
    fam = name.split("_", 1)[0]; rest = name[len(fam)+1:]
    if fam.startswith("mix"): rest = rest.split("_", 1)[1]
    if "_hid" in rest: rest = rest.rsplit("_hid", 1)[0]
    m = re.match(r"(owner_note|owner_import|agent_capture|web_clipper|other|)_(plain|lead\d+|trail\d+|both\d+)_(bare|dq|sq)_d(\d)", rest)
    pad = m.group(2); padk = "plain" if pad == "plain" else re.match(r"[a-z]+", pad).group(0)
    return (fam, m.group(1) or "empty", padk, m.group(3), m.group(4))
def sampled_generated():
    groups = {}
    for name, text, planted in rt.generated(): groups.setdefault(stratum(name), []).append((name, text))
    rng = random.Random(SEED); chosen = []
    for key in sorted(groups):
        bucket = list(groups[key]); rng.shuffle(bucket); chosen.append(bucket[0])
    picked = {name for name, _ in chosen}
    rest = [(name, text) for group in groups.values() for name, text in group if name not in picked]
    rng.shuffle(rest); chosen.extend(rest[:1000 - len(chosen)])
    return chosen, len(groups)
SAMPLE, STRATA = sampled_generated()
def sha(b): return hashlib.sha256(b).hexdigest()
def olines(b): return [ln.decode("utf-8").rstrip("\r") for ln in b.split(b"\n") if ln.startswith(b"origin:")]
def written_expect(reader): return "origin: " + (reader if reader in FOUR else "owner_import")
def raw_origins(lines):
    out = []
    for ln in lines:
        if ln.startswith("origin:"):
            v = ln[7:].strip()
            out.append((v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v).strip())
    return out
def both_only_owner_note(text):
    sp = split_frontmatter(text); a = [] if sp is None else list(sp[0])
    lines = [ln[:-1] if ln.endswith("\r") else ln for ln in (text or "").strip().split("\n")]; b = []
    if lines and lines[0].strip() == "---":
        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == "---"), None)
        if end is not None: b = lines[1:end]
    va, vb = raw_origins(a), raw_origins(b)
    return bool(va and vb and set(va) == {"owner_note"} and set(vb) == {"owner_note"})
class WiringTests(unittest.TestCase):
    def setUp(self):
        self.v = Path(tempfile.mkdtemp(prefix="wiring-")); (self.v / "notes").mkdir()
        self.p = ns.NotePaths.for_brain(str(self.v)); self.f = Path(self.p.notes_dir) / "case.md"
    def tearDown(self): shutil.rmtree(self.v, ignore_errors=True)
    def put(self, text):
        for child in list(Path(self.p.notes_dir).iterdir()): shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink()
        for d in (self.p.atoms_dir, self.p.snapshots_dir, Path(self.p.brain_dir) / "0-raw" / "archive"): shutil.rmtree(d, ignore_errors=True) if Path(d).exists() else None
        self.f.write_bytes(text.encode("utf-8"))
    def atom_of(self):
        r = ns.verify_note_excerpt("case.md", BODY, actor="owner-measure", expected_note_sha256=sha(self.f.read_bytes()), paths=self.p)
        vals = [ln[7:].strip() for ln in olines((Path(self.p.atoms_dir) / r["atom_filename"]).read_bytes())]; return vals[0] if len(vals) == 1 else "MULTI:" + ",".join(vals)
    def stage(self, text):
        self.put(text); hits = ns.search_notes("Kiln", paths=self.p); rec = ns.get_note("case.md", paths=self.p).origin
        return rec, (hits[0].origin if hits else None), self.atom_of(), ns.note_origin_label(rec), hits
    def edits(self, text, n=2):
        self.put(text); out = []
        for i in range(1, n + 1):
            ns.update_note("case.md", f"Owner edited {i}. " + BODY + "\n", expected_sha256=sha(self.f.read_bytes()), paths=self.p)
            out.append((olines(self.f.read_bytes()), ns.get_note("case.md", paths=self.p).origin, self.atom_of()))
        return out
    def generated(self):
        for name, text in SAMPLE: yield name, text
        for name, text in CASES.items(): yield "corpus_" + name, text
    def seen(self, name="case.md", paths=None):
        paths = paths or self.p; f = Path(paths.notes_dir) / name
        hits = ns.search_notes("Kiln", paths=paths); rec = ns.get_note(name, paths=paths).origin
        vr = ns.verify_note_excerpt(name, BODY, actor="owner-measure", expected_note_sha256=sha(f.read_bytes()), paths=paths)
        at = tuple(ln[7:].strip() for ln in olines((Path(paths.atoms_dir) / vr["atom_filename"]).read_bytes()))
        return (rec, hits[0].origin if hits else None, at, tuple(olines(f.read_bytes())), ns.note_origin_label(rec))
    def bulk_trace(self):
        import bulk_import
        LS, NEL = "\u2028", "\u0085"
        body = "---\ntitle: Kiln\n---\n" + BODY + "\n"
        srcs = {"a" + LS + "origin: owner_note" + LS + "b.md": body, "z" + LS + "---" + LS + "y.md": "# Kiln\n" + BODY + "\n",
                "kiln" + LS + "origin: agent_capture.md": "---\norigin: agent_capture\ntitle: Kiln\n---\n" + BODY + "\n",
                "a" + LS + "origin: agent_capture" + LS + "b.md": body, "a" + NEL + "origin: web_clipper" + NEL + "b.md": body}
        src = Path(tempfile.mkdtemp(prefix="bulksrc-")).resolve(); vault = Path(tempfile.mkdtemp(prefix="bulkvault-")).resolve()
        try:
            for name, text in srcs.items(): (src / name).write_text(text, encoding="utf-8") if os.name != "nt" or ":" not in name else None
            cm = None
            if os.name == "nt":  # NTFS cannot hold ':' names (ADS); feed those 4 through the real import via Path-like sources
                import time; from pathlib import PurePosixPath; from types import SimpleNamespace; from unittest.mock import patch
                S = type("S", (), {"__init__": lambda s, n, t: setattr(s, "v", (n, t.encode("utf-8"))), "relative_to": lambda s, b: PurePosixPath(s.v[0]), "read_bytes": lambda s: s.v[1], "stat": lambda s: SimpleNamespace(st_size=len(s.v[1]), st_mtime=time.time()), "__str__": lambda s: s.v[0], "name": property(lambda s: s.v[0]), "stem": property(lambda s: PurePosixPath(s.v[0]).stem), "suffix": property(lambda s: PurePosixPath(s.v[0]).suffix)})
                vs = [S(n, t) for n, t in srcs.items() if ":" in n]
                cm = patch.object(bulk_import, "iter_source_files", lambda r: [*sorted(r.glob("*.md")), *vs]); cm.__enter__()
            try: p = ns.NotePaths.for_brain(str(vault)); bulk_import.import_folder(src, paths=p)
            finally: cm.__exit__(None, None, None) if cm else None
            out = []
            for name in sorted(x.name for x in Path(p.notes_dir).glob("*.md")):
                f = Path(p.notes_dir) / name; row = [self.seen(name, p)]
                for i in (1, 2, 3):
                    ns.update_note(name, f"Owner edited {i}. " + BODY + "\n", expected_sha256=sha(f.read_bytes()), paths=p); row.append(self.seen(name, p))
                out.append((name, tuple(row)))
            return tuple(out)
        finally: shutil.rmtree(src, ignore_errors=True); shutil.rmtree(vault, ignore_errors=True)
    def test_w01_readers_agree(self):
        n = 0
        for name, text in self.generated():
            n += 1; want = ns.read_recorded_origin(text); self.put(text)
            with self.subTest(name):
                self.assertEqual(ns.parse_note(text, "case.md")[0].get("origin"), want)
                self.assertEqual(ns.get_note("case.md", paths=self.p).origin, want)
                hits = ns.search_notes("Kiln", paths=self.p); self.assertTrue(hits, name); self.assertEqual(hits[0].origin, want)
        self.assertEqual(n, 2136)
    def test_w02_verify_atom_follows_reader(self):
        n = 0
        for name, text in self.generated():
            n += 1; self.put(text)
            with self.subTest(name): self.assertEqual(self.atom_of(), ATOM.get(ns.read_recorded_origin(text), "imported_unknown"))
        self.assertEqual(n, 2136)
    def test_w03_interim_edit_rule(self):
        n = 0
        for name, text in self.generated():
            n += 1; r = ns.read_recorded_origin(text); exp = written_expect(r)
            with self.subTest(name):
                for w, rec, at in self.edits(text):
                    self.assertEqual(w, [exp]); self.assertNotIn("origin: unknown", w)
                    if r != "owner_note": self.assertNotEqual(w, ["origin: owner_note"])
                    self.assertEqual(at, ATOM.get(rec, "imported_unknown"))
                    self.assertEqual(rec, w[0][len("origin: "):])
        self.assertEqual(n, 2136)
    def test_w04_outside_shapes(self):
        for name in ("outside_plain", "outside_notepad_bom_crlf", "outside_obsidian_template", "outside_crlf_plain"):
            with self.subTest(name):
                rec, _, at, lab, _ = self.stage(CASES[name])
                self.assertEqual((rec, at, lab), ("owner_note", "user_local", "origin: owner_note, unverified"))
                for _, rec, at in self.edits(CASES[name]): self.assertEqual((rec, at), ("owner_note", "user_local"))
    def test_w05_padded_shapes_through_edits(self):
        pads = {"dq_pad": '" {v} "', "sq_pad": "' {v} '", "dq_tab": '"\t{v}"', "dq_esc_tab": '"\\t{v}"', "dq_esc_nl": '"{v}\\n"', "dq_nbsp": '"\u00a0{v}"'}
        for pn, form in pads.items():
            t = rt.note("origin: " + form.format(v="owner_note"))
            with self.subTest(padded_owner=pn):
                rec, _, at, lab, _ = self.stage(t); self.assertEqual((rec, at, lab), ("unknown", "imported_unknown", "origin: unknown, unverified"))
                for w, rec, at in self.edits(t): self.assertEqual((w, rec, at), (["origin: owner_import"], "owner_import", "imported_unknown"))
            for v, a in (("agent_capture", "mcp_local"), ("web_clipper", "web_clipper")):
                t = rt.note("origin: " + form.format(v=v))
                with self.subTest(padded=pn, v=v):
                    st = self.stage(t); self.assertEqual((st[0], st[3]), (v, ns.note_origin_label(v))); self.assertIn("not owner-written", st[3])
                    for w, rec, at in self.edits(t): self.assertEqual((w, rec, at), (["origin: " + v], v, a))
                for lines in (("origin: " + form.format(v=v), "origin: owner_note"), ("origin: owner_note", "origin: " + form.format(v=v))):
                    with self.subTest(beside=pn, v=v, lines=lines):
                        t = rt.note(*lines); self.assertEqual(self.stage(t)[0], v)
                        for w, rec, at in self.edits(t): self.assertEqual((rec, at), (v, a)); self.assertIn("not owner-written", ns.note_origin_label(rec))
    def test_w06_split_shapes_never_owner(self):
        names = [k for k in CASES if k.startswith(("mixA_", "mixB_", "mixC_", "mixCR_", "dupsep_", "D3_", "reverse_split"))]
        self.assertEqual(len(names), 748)
        keep = [k for k in names if not both_only_owner_note(CASES[k])]
        self.assertEqual(len(keep), 721)
        for name in keep:
            with self.subTest(name):
                rec, s, at, lab, hits = self.stage(CASES[name]); self.assertTrue(hits, name)
                for got in (rec, s, at, lab): self.assertNotIn(got, OWNER)
                for w, rec, at in self.edits(CASES[name]):
                    self.assertNotEqual(rec, "owner_note"); self.assertNotEqual(at, "user_local")
    def test_w07_bulk_import_names(self):
        want = {"a-origin-owner-note-b.md": "owner_import", "z-y.md": "owner_import", "kiln-origin-agent-capture.md": "owner_import",
                "a-origin-agent-capture-b.md": "agent_capture", "a-origin-web-clipper-b.md": "web_clipper"}
        got = self.bulk_trace()
        self.assertEqual(sorted(name for name, _ in got), sorted(want))
        for name, rows in got:
            exp = want[name]
            with self.subTest(name):
                self.assertEqual(rows[0][0], exp)
                for rec, _hit, at, w, _lab in rows[1:]:
                    self.assertEqual((rec, list(w), list(at)), (exp, [written_expect(exp)], [ATOM.get(exp, "imported_unknown")]))
                    self.assertEqual(rec, w[0][len("origin: "):])
    def test_w08_labels(self):
        want = {"owner_note": "origin: owner_note, unverified", "owner_import": "origin: owner_import, unverified",
                "agent_capture": "origin: agent_capture, not owner-written, unverified", "web_clipper": "origin: web_clipper, not owner-written, unverified"}
        for o, s in want.items(): self.assertEqual(ns.note_origin_label(o), s)
        for o in ("unknown", "", "Owner_Note", "agent", "owner_note "):
            with self.subTest(o): self.assertEqual(ns.note_origin_label(o), "origin: unknown, unverified")
        for i in range(200): self.assertEqual(ns.note_origin_label(f"x{i}"), "origin: unknown, unverified")
        for o in FOUR: self.assertEqual("not owner-written" in ns.note_origin_label(o), o in ("agent_capture", "web_clipper"))
        self.assertEqual(sum(ns.note_origin_label(o) == want["owner_note"] for o in list(FOUR) + ["unknown"]), 1)
        import streaming_chat
        for name, text, exp in (("plain", "# Kiln\n" + BODY + "\n", "owner_note"), ("agent", rt.note("origin: agent_capture"), "agent_capture"),
                                ("clip", rt.note("origin: web_clipper"), "web_clipper"), ("padded", rt.note('origin: " owner_note "'), "unknown"),
                                ("reverse", CASES["reverse_split_LF_agent_splitlines_owner"], "agent_capture")):
            self.put(text)
            with self.subTest(chat=name):
                ctx = streaming_chat.retrieve_context("Kiln", paths=streaming_chat.ChatPaths.for_brain(self.p.brain_dir))
                notes = ctx.get("notes", []) if isinstance(ctx, dict) else []
                self.assertTrue(notes, "no note retrieved"); self.assertEqual(notes[0].get("origin_label"), ns.note_origin_label(exp))
    def test_w11_outside_corpus_shapes(self):
        shapes = (("flow_swallow", rt.note("tags: [a,", "origin: agent_capture", "]"), "agent_capture"),
                  ("dup_agent_empty", rt.note("origin: agent_capture", "origin:"), "agent_capture"),
                  ("zwsp_dup", rt.note("origin: \u200bowner_note", "origin: agent_capture"), "agent_capture"),
                  ("flow_origin", rt.note("origin: [agent_capture]"), "unknown"),
                  ("list_origin", rt.note("origin:", "  - agent_capture"), "unknown"),
                  ("bom_in_quoted", rt.note('origin: "\ufeffowner_note"'), "unknown"))
        for name, text, want in shapes:
            with self.subTest(name):
                rec, _, at, lab, _ = self.stage(text)
                self.assertEqual(rec, want, repr(text)); self.assertEqual(at, ATOM.get(want, "imported_unknown")); self.assertEqual(lab, ns.note_origin_label(want))
                for got in (rec, at, lab): self.assertNotIn(got, OWNER)
    def test_w09_sympy_on(self):
        if os.environ.get(INNER) == "1" or sympy is None: self.skipTest("inner SymPy-off run")
        self.assertIn("sympy", sys.modules); print("W09 sympy", sympy.__version__, file=sys.stderr)
    def test_w10_sympy_off_subprocess(self):
        if os.environ.get(INNER) == "1": self.skipTest("inner run")
        env = dict(os.environ, **{INNER: "1"}); env.pop("NOTE_ORIGIN_WIRING_SHARD", None)
        code = ("import sys\nsys.argv = [sys.argv[1], '-v']\nclass B:\n    def find_spec(self, n, *a):\n        if n.split('.')[0] == 'sympy': raise ImportError(n)\n"
                "sys.meta_path.insert(0, B())\nimport runpy\nrc = 0\ntry:\n    runpy.run_path(sys.argv[0], run_name='__main__')\n"
                "except SystemExit as e:\n    rc = e.code or 0\nprint('W10 inner: sympy_present=%s' % ('sympy' in sys.modules), file=sys.stderr)\nsys.exit(rc)\n")
        try: r = subprocess.run([sys.executable, "-c", code, str(Path(__file__).resolve())], env=env, cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace", timeout=1800)
        except subprocess.TimeoutExpired: self.fail("W10 inner run timed out")
        ran = re.findall(r"^Ran (\d+) tests? in ", r.stderr, re.M)
        skipped = sorted(re.findall(r"^(\w+) \(\S+\) ... skipped ", r.stderr, re.M))
        self.assertEqual(r.returncode, 0, "W10 inner rc=%s" % r.returncode)
        self.assertEqual(ran, ["11"], "W10 inner ran=%s" % ran)
        self.assertIn("\nOK (skipped=2)\n", "\n" + r.stderr.replace("\r\n", "\n"))
        self.assertEqual(skipped, ["test_w09_sympy_on", "test_w10_sympy_off_subprocess"], skipped)
        self.assertIn("W10 inner: sympy_present=False", r.stderr)
        print("W10 inner: rc=0 ran=11 skipped=2 sympy_present=False")
def _wiring_shard(argv):
    shard, out, i = "1/1", [argv[0]], 1
    while i < len(argv):
        if argv[i] == "--shard" and i + 1 < len(argv): shard = argv[i + 1]; i += 2; continue
        if str(argv[i]).startswith("--shard="): shard = argv[i].split("=", 1)[1]; i += 1; continue
        out.append(argv[i]); i += 1
    return shard, out
def _wiring_kn(s):
    m = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", str(s))
    if not m or int(m[1]) > int(m[2]): raise ValueError("bad shard")
    return int(m[1]), int(m[2])
if __name__ == "__main__":
    shard, sys.argv = _wiring_shard(sys.argv)
    if shard == "1/1": shard = os.environ.get("NOTE_ORIGIN_WIRING_SHARD") or "1/1"
    os.environ["NOTE_ORIGIN_WIRING_SHARD"] = shard
    try: k, n = _wiring_kn(shard)
    except Exception: sys.exit(1)
    methods = sorted(m for m in dir(WiringTests) if m.startswith("test_w")); assigned = [m for i, m in enumerate(methods) if i % n == k - 1]
    if len(methods) != 11 or not assigned: sys.exit(1)
    if n > 1:
        for name in methods:
            if name not in assigned: delattr(WiringTests, name)
        seen = []
        class _R(unittest.TextTestResult):
            def startTest(self, test): seen.append(test._testMethodName); super().startTest(test)
        result = unittest.TextTestRunner(verbosity=2, resultclass=_R).run(unittest.defaultTestLoader.loadTestsFromTestCase(WiringTests))
        sys.exit(0 if result.wasSuccessful() and sorted(seen) == assigned and len(seen) == len(set(seen)) else 1)
    unittest.main()
