import contextlib, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, types, unittest
from pathlib import Path
from unittest import mock
try: import _winapi
except ImportError: _winapi = None
TABLE = Path(__file__).resolve().parents[1] / "buildlog" / "measurements" / "note-origin-family-table.py"
TABLE_SHA256 = "f587bff71791562da9ed254dd5ac0192af2c9b39e8ddb1862a8c9a498ecd6d16"
SELF_SHA256 = "33d3cb9e1437d0bb7ecb6cad4619c0a16a4ce8d57bc1023e0a14b070de193e80"; SRC = TABLE.read_text(encoding="utf-8")
N = {"cases": 0, "wrong": 0, "wrong_survived": 0, "guard": 0, "guard_survived": 0}
def sha(b): return hashlib.sha256(b).hexdigest()
def module(src):
    m = types.ModuleType("note_origin_family_table"); m.__file__ = str(TABLE)
    exec(compile(src, str(TABLE), "exec"), m.__dict__); return m
FT = module(SRC)
TOP, META = {"counts", "meta", "rows"}, {"counts_sha256", "edit_errors", "err_values", "label_mismatches", "mode", "mode_proof", "n", "python", "rows_sha256", "sympy_in_sys_modules", "sympy_version"}
LO, NW = "origin: owner_note, unverified", "origin: agent_capture, not owner-written, unverified"
ROW = {**{k: "user_local" for k in ("atom0", "atom1", "atom2")}, **{k: "owner_note" for k in ("rec0", "rec1", "rec2", "search0")}, **{k: LO for k in ("label0", "label1", "label2")},
       **{k: ["origin: owner_note"] for k in ("w0", "w1", "w2")}, "e1": True, "e2": True, "err1": None, "err2": None, "in": "0" * 64, "reader": "ABSENT"}
NAMES = [f"g{i % 82}_hid{i}" for i in range(1132)] + [f"outside_{c}" for c in "abcd"]
RJ, K, O = json.dumps({n: ROW for n in NAMES}), "g1_hid1", "outside_a"
B, C, A = (0, 1), (2, 3), (0, 1, 2, 3)
E = ["--expect", "changed=0,down=0,families=86"]
PRE = {"sympy": "import sympy\n", "off": "import sys\nclass B:\n    def find_spec(self, n, *a):\n        if n.split('.')[0] == 'sympy': raise ImportError(n)\nsys.meta_path.insert(0, B())\n"}
RUN = f"import sys\nP = sys.argv[0] = {str(TABLE)!r}\nexec(compile(sys.stdin.read(), P, 'exec'), {{'__name__': '__main__', '__file__': P}})\n"
def at(idx, n=K, **kv): return lambda D: [D[i]["rows"][n].update(kv) for i in idx]
def seq(*fs): return lambda D: [f(D) for f in fs]
def setd(i, k, v, sub="meta"): return lambda D: (D[i][sub] if sub else D[i]).__setitem__(k, v)
def X(s): return lambda p: [p + ["--expect", s]]
def P(*a): return lambda p: [p + E + list(a)]
def c(edit=None, after=None, argv=P(), rc=1, col=None): return dict(edit=edit, after=after, argv=argv, rc=rc, col=col)
def rev(D):
    for i in C: D[i]["rows"] = dict(reversed(D[i]["rows"].items()))
def make(edit=None, after=None, names=None):
    D = [{"counts": {"n": 1136}, "rows": json.loads(RJ) if names is None else {n: dict(ROW) for n in names}} for _ in A]
    if edit: edit(D)
    for i, d in enumerate(D):
        d["meta"] = dict(counts_sha256=FT.sha(FT.J(d["counts"])), edit_errors=0, err_values=0, label_mismatches=0, mode=("sympy", "off")[i % 2], mode_proof=True,
                         n=len(d["rows"]), python="3.12", rows_sha256=FT.sha(FT.J(d["rows"])), sympy_in_sys_modules=i % 2 == 0, sympy_version="1.14.0")
    if after: after(D)
    return D
CASES = {
    "F01": c(at(C, rec1="owner_import"), col="changed"), "F02": c(at(C, rec1="unknown"), col="down"), "F03": c(at(B, rec1="agent_capture"), col="raises"),
    "F04": c(at(B, atom1="mcp_local"), col="raises"), "F05": c(at(B, label1=NW), col="raises"), "F06": c(at(B, w1=["origin: agent_capture"]), col="raises"),
    "F07": c(seq(at(B, label1=NW), at(C, label1="origin: agent_capture, unverified")), col="losses"),
    "F08": c(seq(at(B, atom1="mcp_local"), at(C, atom1="imported_unknown")), col="losses"), "F09": c(seq(at(B, atom2="web_clipper"), at(C, atom2="imported_unknown")), col="losses"),
    "F10": c(seq(at(B, rec2="agent_capture"), at(C, rec2="unknown")), col="losses"), "F11": c(seq(at(B, search0="web_clipper"), at(C, search0="unknown")), col="losses"),
    "F12": c(at(C, w1=["origin: unknown"]), col="unknown_writes"), "F13": c(at(C, w2=["origin: Owner_Note"]), col="nonfour_writes"),
    "F14": c(at(A, atom0="ERR OSError"), col="load"), "F15": c(at(A, e2=False), col="load"), "F16": c(at(C, O, rec1="owner_import"), col="changed"),
    "F17": c(at((3,), rec1="owner_import"), col="load"), "F18": c(after=at((2,), rec1="unknown"), col="load"), "F19": c(at(B, rec1="unknown"), argv=P("--master-pins"), col="load"),
    "F20": c(lambda D: [D[i]["rows"].pop(K) for i in A], col="load"), "F21": c(lambda D: [D[i]["rows"].__setitem__("g1_hidx", dict(ROW)) for i in A], col="load"),
    "F22": c(after=lambda D: D[2].__setitem__("rows", list(D[2]["rows"].values())), col="load"), "F23": c(after=setd(2, "mode_proof", False), col="load"),
    "F24": c(argv=X("changed=1,down=0,families=86")), "F25": c(argv=lambda p: [p[:3] + E, p + ["x"] + E, p + ["-x"] + E, p + ["--bogus"] + E, p], col="load"),
    "F26": c(argv=lambda p: [p + ["--expect"]], col="load"),
    "C00": c(rc=0), "C01": c(after=at((0,), rec1="unknown"), col="load"), "C02": c(at(C, rec1="agent_capture"), col="down"), "C03": c(argv=P("--master-pins"), col="load"),
    "C04": c(after=at(C, search0="unknown"), col="load"), "C05": c(after=at((1,), rec2="unknown"), col="load"), "C06": c(lambda D: [D[i]["rows"].pop(K) for i in C], col="load"),
    "C07": c(lambda D: [D[i]["rows"].__setitem__("g1_hidx", dict(ROW)) for i in C], col="load"), "C08": c(after=lambda D: D[0].__setitem__("rows", list(D[0]["rows"].values())), col="load"),
    "C09": c(after=setd(2, "mode", "off"), col="load"), "C10": c(after=setd(1, "mode_proof", False), col="load"), "C11": c(at((2,), search0="unknown"), col="load"),
    "C12": c(at(A, w1=["ERR boom"]), col="load"), "C13": c(at(A, e1=False), col="load"), "C14": c(at(C, reader="unknown"), col="changed"),
    "C15": c(at(C, reader="unknown"), argv=P("--compare-outside-reader"), rc=0), "C16": c(at(C, **{"in": "1" * 64}), rc=0),
    "C17": c(argv=lambda p: [p[:3] + [p[3] + ".missing"] + E], col="load"), "C18": c(after=setd(2, "n", 5, "counts"), col="load"),
    "C19": c(after=setd(2, "rows_sha256", "0" * 64), col="load"),
    "N01": c(rc=0), "N02": c(at(C, **{"in": "2" * 64}), rc=0), "N04": c(at(C, O, reader="owner_note"), argv=P("--compare-outside-reader"), rc=0),
    "N05": c(lambda D: [D[i]["rows"].__setitem__(K, dict(reversed(D[i]["rows"][K].items()))) for i in C], rc=0), "N06": c(at(A, w1=["origin: owner_note\r"]), rc=0),
    "N07": c(at(A, rec1="agent_capture"), rc=0), "N08": c(at(C, label1="origin: unknown, unverified"), argv=X("changed=1,down=0,families=86"), rc=0),
    "N09": c(at(C, rec0="unknown"), argv=X("changed=1,down=1,families=86"), rc=0), "N11": c(rev, rc=0),
    "N12": c(at(C, rec1="owner_import"), argv=X("changed=1,down=0,families=86"), rc=0), "N13": c(after=seq(setd(2, "python", "3.13"), setd(3, "sympy_version", None)), rc=0),
    "V4-M04": c(at(C, search0="owner_import"), argv=X("changed=1,down=0,families=86"), rc=0),
    "V4-M05": c(at(C, w0=["origin: unknown"]), argv=X("changed=1,down=0,families=86"), rc=0),
    "V4-M16a": c(at(C, err1="boom"), col="load"), "V4-M16b": c(at(B, err2="x"), col="load"),
    "V4-M17a": c(after=setd(3, "err_values", 1), col="load"), "V4-M17b": c(after=setd(1, "edit_errors", 2), col="load"),
    "V4-M17c": c(after=setd(2, "err_values", "0"), col="load"),
    "V4-M19": c(argv=P("--expect-limit", "21=9,30=9,103=9")), "V4-M19n": c(argv=P("--expect-limit", "21=0,30=0,103=0"), rc=0),
    "V4-M20": c(argv=X("changed=0,down=0,families=86"), col="families81"),
    "V4-EXP": c(argv=lambda p: [p + ["--expect", "changed0,down=0,families=86"]], col="usage")}
FAM81 = [f"g{i % 77}_hid{i}" for i in range(1132)] + [f"outside_{x}" for x in "abcd"]
WRONG = {"T1": ('t["changed"] += 1', "pass", "F01"), "T2": ('if (rh, ch) != (meta.get("rows_sha256"), meta.get("counts_sha256")):', "if False:", "C19"),
         "T3": ('rh, ch = sha(J(rows)), sha(J(d.get("counts")))', 'rh, ch = meta.get("rows_sha256"), meta.get("counts_sha256")', "C19"),
         "T4": ("for n in sorted(bs):", 'for n in sorted(x for x in bs if not x.startswith("outside_")):', "F16"), "T5": ('LAB = ("label0", "label1", "label2")', "LAB = ()", "F05"),
         "T6": ("    if bad:", "    if False:", "F14"), "T7": ("if D[0] != D[1] or D[2] != D[3]:", "if False:", "F17"), "T8": ("bad_exp = [k for k in exp if exp[k] != t[k]]", "bad_exp = []", "F24")}
GUARD = {"G1": (" or v.startswith(t.rstrip(os.sep) + os.sep)", "", ("TMPDIR-ancestor",)), "G2": ("norm(os.path.realpath(p))", "norm(p)", ("K2",)),
         "G3": ('("TMPDIR", "TEMP", "TMP")', '("TMPDIR",)', ("K3a", "K3b")), "G4": ('env["BRAIN_VAULT_DIR"] = os.path.join(str(ROOT), ".note-origin-0b-novault-" + os.urandom(8).hex())', "pass", ("K4-clean",)),
         "G5": ("(both(bv) if bv.strip() else [])", "(both(bv) if bv.strip() and os.path.exists(bv) else [])", ("V4-BV0",)),
         "X1": ('raise Fail(f"refused: cannot resolve the active vault ({type(e).__name__})")', 'return str(ROOT / "brain")', ("V5-X1",)),
         "X2": (' + both(active_vault(env))', ' + [norm(active_vault(env))]', ("V5-X2",)), "X3": ('vaults = both(ROOT / "brain") + ', 'vaults = ', ("V5-X3",)),
         "X5": ('(both(bv) if bv.strip() else [])', '([norm(bv)] if bv.strip() else [])', ("V5-X5",)),
         "X6": ('norm = lambda p: os.path.normcase(os.path.abspath(p))', 'norm = lambda p: os.path.abspath(p)', ("V5-X6",)),
         "X7": ('os.path.join(str(ROOT), ".note-origin-0b-novault-"', 'os.path.join(tempfile.gettempdir(), ".note-origin-0b-novault-"', ("V5-X7",)),
         "G6": (" + both(active_vault(env))", "", ("V4-PTR", "V4-PTRLINK"))}
CLEARED_NEW = 'CLEARED = ("TMPDIR", "TEMP", "TMP", "BRAIN_VAULT_DIR", "XDG_STATE_HOME", "BRAIN_SECURITY_STATE_DIR", "LOCALAPPDATA", "HOME", "USERPROFILE")'
CLEARED_OLD = 'CLEARED = ("TMPDIR", "TEMP", "TMP", "BRAIN_VAULT_DIR", "XDG_STATE_HOME", "BRAIN_SECURITY_STATE_DIR")'
FAKE_NEW = 'fake = {k: os.path.join(TMP, "noprofile") for k in ("LOCALAPPDATA", "HOME", "USERPROFILE")}'
HSRC = Path(__file__).read_text(encoding="utf-8")
def hmodule(src):
    m = types.ModuleType("note_origin_0b_tests_mutant"); m.__file__ = __file__
    exec(compile(src, __file__, "exec"), m.__dict__); m.TMP = TMP; return m
CLEARED = ("TMPDIR", "TEMP", "TMP", "BRAIN_VAULT_DIR", "XDG_STATE_HOME", "BRAIN_SECURITY_STATE_DIR", "LOCALAPPDATA", "HOME", "USERPROFILE")
ALLOW = ("K4-clean", "V4-PTR-CLEAN", "V5-X6n", "V5-X7", "V5-PROFILE")
def link(target, name):
    try: os.symlink(target, name, target_is_directory=True)
    except OSError as e:
        if os.name != "nt" or getattr(e, "winerror", None) != 1314: raise
        _winapi.CreateJunction(target, name)
def setUpModule():
    global TMP
    FT.guard(); TMP = tempfile.mkdtemp(prefix="note-origin-0b-tests-")
def tearDownModule(): shutil.rmtree(TMP, ignore_errors=True); assert not any(FT.ROOT.glob(".note-origin-0b-novault-*")), "novault path created in <repo>"
def files(cid):
    s = CASES[cid]; D = make(s["edit"], s["after"], FAM81 if s["col"] == "families81" else None)
    p = [os.path.join(TMP, f"{cid}.{i}.json") for i in A]
    for d, f in zip(D, p): Path(f).write_text(json.dumps(d), encoding="utf-8")
    return s, s["argv"](p)
def run(argv):
    with contextlib.redirect_stdout(io.StringIO()) as o: rc = FT.main(argv)[0]
    return rc, o.getvalue()
def guard_env(mod, env):
    env = dict(env); outer = env.pop("_outer", None)
    ou = mock.patch.dict(os.environ, {"HOME": outer, "USERPROFILE": outer, "LOCALAPPDATA": os.path.join(outer, "state")}) if outer else contextlib.nullcontext()
    with ou:
        return guard_env2(mod, env)
def guard_env2(mod, env):
    keep = {k: v for k, v in os.environ.items() if k not in CLEARED}
    env = dict(env); flags = {k: env.pop(k) for k in list(env) if k.startswith("_")}
    fake = {k: os.path.join(TMP, "noprofile") for k in ("LOCALAPPDATA", "HOME", "USERPROFILE")}
    ci = mock.patch.object(os.path, "normcase", lambda p: os.path.abspath(p).lower()) if "_ci" in flags else contextlib.nullcontext()
    boom = mock.patch("scripts.config.resolve_active_brain_dir", side_effect=OSError("resolver down")) if "_raise" in flags else contextlib.nullcontext()
    with mock.patch.dict(os.environ, {**keep, **fake, **env}, clear=True), ci, boom:
        tempfile.tempdir = None
        try: mod.guard()
        except mod.Fail as e: return "REFUSED " + str(e)
        finally: tempfile.tempdir = None
        return subprocess.run([sys.executable, "-c", "import os; print(os.environ.get('BRAIN_VAULT_DIR'))"], capture_output=True, text=True).stdout.strip()
class Seen(Exception): pass
def seen_tmp(): raise Seen(tempfile.gettempdir())
def guard_cases():
    d = tempfile.mkdtemp(dir=TMP); V, S, L = (os.path.join(d, x) for x in ("vault", "safe", "link")); I = os.path.join(V, "in")
    for x in (I, S): os.makedirs(x)
    link(I, L); base = {"TMPDIR": S, "TEMP": S, "TMP": S, "BRAIN_VAULT_DIR": V}
    cs = {f"{k}-{r}": {**base, k: x} for k in ("TMPDIR", "TEMP", "TMP") for r, x in (("equal", V), ("inside", I), ("ancestor", d))}
    cs.update({"K2": {**base, "TMPDIR": L}, "K3a": {"TMPDIR": S, "TEMP": I, "BRAIN_VAULT_DIR": V}, "K3b": {"TMPDIR": S, "TMP": I, "BRAIN_VAULT_DIR": V}, "K4-clean": base})
    P_, PV = os.path.join(d, "ptr-vault"), os.path.join(d, "state", "SecondBrain", "security")
    os.makedirs(os.path.join(P_, "in")); os.makedirs(PV); Path(PV, "vault-path.txt").write_text(P_ + "\n", encoding="utf-8")
    PL = os.path.join(d, "ptr-link");     link(os.path.join(P_, "in"), PL)
    unset = {"TMPDIR": S, "TEMP": S, "TMP": S}
    ST = os.path.join(d, "safe-tmp"); os.makedirs(ST)
    GT = guard_env2(types.SimpleNamespace(Fail=Seen, guard=seen_tmp), {})[len("REFUSED "):]  # the temp dir the guard itself sees, profile vars faked (SYSTEMROOT Temp on Windows)
    RP = os.path.join(d, "rp"); os.makedirs(os.path.join(RP, "pv", "in")); RA, RB = os.path.join(d, "alias-a"), os.path.join(d, "alias-b"); link(RP, RA); link(V, RB)
    P2 = os.path.join(d, "state2", "SecondBrain", "security"); os.makedirs(P2); Path(P2, "vault-path.txt").write_text(os.path.join(RA, "pv") + "\n", encoding="utf-8")
    FH = os.path.join(d, "fh")
    for sub in (os.path.join("state", "SecondBrain", "security"), os.path.join(".local", "state", "SecondBrain", "security")):
        os.makedirs(os.path.join(FH, sub)); Path(FH, sub, "vault-path.txt").write_text(P_ + "\n", encoding="utf-8")
    SW = lambda p: p.swapcase()
    cs.update({"V5-X1": {**unset, "_raise": 1}, "V5-X2": {**unset, "TMPDIR": os.path.join(RP, "pv", "in"), "XDG_STATE_HOME": os.path.join(d, "state2"), "LOCALAPPDATA": os.path.join(d, "state2")},
               "V5-X3": {"TEMP": S, "TMP": S, "TMPDIR": str(FT.ROOT / "brain" / "x3-probe"), "XDG_STATE_HOME": os.path.join(d, "state"), "LOCALAPPDATA": os.path.join(d, "state")},
               "V5-X5": {**unset, "TMPDIR": I, "BRAIN_VAULT_DIR": RB},
               "V5-X6": {"TMPDIR": SW(V), "TEMP": S, "TMP": S, "BRAIN_VAULT_DIR": V, "_ci": 1}, "V5-X6n": {"TMPDIR": SW(S), "TEMP": S, "TMP": S, "BRAIN_VAULT_DIR": V, "_ci": 1},
               "V5-X7": base, "V5-PROFILE": {**unset, "TMPDIR": os.path.join(P_, "in"), "_outer": FH}})
    cs.update({"V4-PTR": {"TMPDIR": os.path.join(P_, "in"), "XDG_STATE_HOME": os.path.join(d, "state"), "LOCALAPPDATA": os.path.join(d, "state")},
               "V4-PTRLINK": {"TMPDIR": PL, "XDG_STATE_HOME": os.path.join(d, "state"), "LOCALAPPDATA": os.path.join(d, "state")},
               "V4-PTR-CLEAN": {**unset, "XDG_STATE_HOME": os.path.join(d, "state"), "LOCALAPPDATA": os.path.join(d, "state")},
               "V4-BV0": {"TMPDIR": ST, "TEMP": ST, "TMP": ST, "BRAIN_VAULT_DIR": os.path.join(ST, "absent-vault")},
               "V4-M08": {"BRAIN_VAULT_DIR": GT}})
    A = lambda p: os.path.normcase(os.path.abspath(p))  # the guard prints normcase paths (lower-cased on Windows)
    RR = os.path.realpath  # link cases match on the guard's realpath leg, which expands 8.3 names (RUNNER~1) and /var -> /private/var
    nm = lambda p, f=(lambda q: q): "REFUSED refused: temp dir " + f(A(p))
    ov = lambda t, v, f=(lambda q: q): nm(t, f) + " overlaps vault " + f(A(v))
    WHY = {**{f"{k}-{r}": ov(x, V) for k in ("TMPDIR", "TEMP", "TMP") for r, x in (("equal", V), ("inside", I), ("ancestor", d))},
           "K2": ov(RR(I), RR(V)), "K3a": ov(I, V), "K3b": ov(I, V), "V4-PTR": ov(os.path.join(P_, "in"), P_), "V4-PTRLINK": ov(RR(os.path.join(P_, "in")), RR(P_)),
           "V4-BV0": ov(ST, os.path.join(ST, "absent-vault")), "V4-M08": ov(GT, GT), "V5-X1": "REFUSED refused: cannot resolve the active vault (OSError)",
           "V5-X2": ov(RR(os.path.join(RP, "pv", "in")), RR(os.path.join(RP, "pv"))), "V5-X3": ov(FT.ROOT / "brain" / "x3-probe", FT.ROOT / "brain"),
           "V5-X5": ov(RR(I), RR(V)), "V5-X6": ov(V, V, lambda q: q.lower())}
    def right(name, r):
        if name == "V4-M08": return r in (ov(GT, GT), ov(GT, FT.ROOT / "brain"))
        if name not in ALLOW: return r == WHY[name]
        ok = r not in (None, "None", V, P_) and not r.startswith("REFUSED") and not os.path.exists(r)
        return ok and os.path.dirname(r) == str(FT.ROOT) if name == "V5-X7" else ok
    return cs, right
LINKNAMES = ("K2", "V4-PTRLINK", "V5-X2", "V5-X5")
def denied(*a, **k):
    e = OSError(None, "privilege", None, 1314); e.winerror = 1314; raise e
def junction_check(T):
    cs, right = T.guard_cases(); made = []
    real_symlink = os.symlink
    fake = types.SimpleNamespace(CreateJunction=lambda t, n: (made.append(n), real_symlink(t, n, target_is_directory=True)))
    nt = types.SimpleNamespace(name="nt", **{k: getattr(os, k) for k in dir(os) if k != "name"})
    with mock.patch.object(T, "_winapi", fake), mock.patch.object(T, "os", nt), mock.patch.object(nt, "symlink", denied):
        for k in LINKNAMES:
            if not right(k, T.guard_env(T.FT, cs[k])): return False
        j = os.path.join(T.TMP, "jcheck-" + os.urandom(4).hex()); T.link(T.TMP, j)
        if not (made and os.path.islink(j) and os.path.realpath(j) == os.path.realpath(T.TMP)): return False
        for err in (OSError(None, "other", None, 5), OSError(13, "denied")):
            n0 = len(made)
            try:
                with mock.patch.object(nt, "symlink", side_effect=err): T.link(T.TMP, os.path.join(T.TMP, "jother"))
                return False
            except OSError: pass
            if len(made) != n0: return False
    return True
class NoteOrigin0bTableTests(unittest.TestCase):
    def case(self, cid):
        N["cases"] += 1; s, argvs = files(cid)
        for argv in argvs:
            rc, out = run(argv)
            with self.subTest(cid, argv=argv[4:]):
                self.assertEqual(rc, s["rc"])
                if s["col"] == "load": self.assertNotIn("RESULT", out)
                elif s["col"] == "usage": self.assertTrue(out.startswith("FAIL ") and "RESULT" not in out)
                elif s["col"] == "families81": self.assertIn("families=81", out)
                elif s["col"]: self.assertRegex(out, rf"\b{s['col']}=[1-9]")
    def test_1_pins_self_pin_layout(self):
        self.assertEqual(FT.PINS, ("da0f550d43aca44f024b119037e213a8aaa2e74aeaacc99322cc09209eb85d84", "2d18d677cfb32c340e4ef31be6bb0a7ee02856b5d388c98601653e5e4eb5588c"))
        self.assertEqual(sha(TABLE.read_bytes().replace(b"\r\n", b"\n")), TABLE_SHA256)
        blanked = re.sub(rb'SELF_SHA256 = "[0-9a-f]{64}"', b'SELF_SHA256 = ""', Path(__file__).read_bytes(), count=1)
        self.assertEqual(sha(blanked.replace(b"\r\n", b"\n")), SELF_SHA256)
        D = make(); self.assertEqual(set(D[0]), TOP); self.assertEqual(set(D[0]["meta"]), META); self.assertEqual(len(ROW), 19)
    def test_2_families_F01_F26(self):
        for i in range(1, 27): self.case(f"F{i:02d}")
    def test_3_C19_wrong_meta_hash(self): self.case("C19")
    def test_4_C14_C15_reader_flag(self):
        for cid in ("C14", "C15"): self.case(cid)
    def test_5_must_not_fire(self):
        for cid in ("N01", "N02", "N04", "N05", "N06", "N07", "N08", "N09", "N11", "N12", "N13"): self.case(cid)
    def test_6_integrity_C00_C18(self):
        for i in range(19): self.case(f"C{i:02d}")
        for cid in [k for k in CASES if k.startswith("V4-") and k != "V4-M08"]: self.case(cid)
    def test_7_wrong_tables_both_modes(self):
        for tid, (a, b, cid) in WRONG.items():
            self.assertEqual(SRC.count(a), 1, tid); s, argvs = files(cid); self.assertEqual(run(argvs[0])[0], 1, cid)
            for mode in PRE:
                r = subprocess.run([sys.executable, "-c", PRE[mode] + RUN, *argvs[0]], input=SRC.replace(a, b), text=True, capture_output=True)
                N["wrong"] += 1; N["wrong_survived"] += r.returncode != 0
                self.assertEqual(r.returncode, 0, f"{tid} {mode} survived on {cid}: {r.stdout[-300:]} {r.stderr[-300:]}")
    def test_8_guard_cases(self):
        cs, right = guard_cases()
        for name, env in cs.items():
            N["cases"] += 1
            with self.subTest(name): self.assertTrue(right(name, guard_env(FT, env)), name)
    def test_9_guard_mutants_G1_G4(self):
        cs, right = guard_cases()
        self.assertTrue(junction_check(sys.modules[__name__]))
        rp, RT = os.path.realpath, os.path.realpath(TMP)  # as on Windows: case-folding normcase (upper so lowercase POSIX paths change), 8.3 long names, profile-dependent temp dir
        lng = lambda p, **k: (lambda q: q.replace(RT, RT + "-LONGNAME", 1) if q.startswith(RT) else q)(rp(p, **k))
        ptmp = lambda: os.path.join(TMP, "profile-temp-" + sha(os.environ.get("USERPROFILE", "").encode())[:8])
        with mock.patch.object(os.path, "normcase", lambda p: os.path.abspath(p).upper()), mock.patch.object(os.path, "realpath", lng), mock.patch.object(tempfile, "gettempdir", ptmp):
            cs2, right2 = guard_cases()
            for name, env in cs2.items():
                with self.subTest(win_case=name): self.assertTrue(right2(name, guard_env(FT, env)), name)
            self.assertTrue(junction_check(sys.modules[__name__]))
        for hid, kills in (("P1", ("V5-PROFILE",)),):
            L = HSRC.split("\n"); LS = [x.strip() for x in L]
            self.assertEqual(LS.count(CLEARED_NEW), 1, hid); self.assertEqual(LS.count(FAKE_NEW), 1, hid)
            L[LS.index(CLEARED_NEW)] = CLEARED_OLD; L[LS.index(FAKE_NEW)] = "    fake = {}"
            M = hmodule("\n".join(L)); cs2, right2 = M.guard_cases(); N["guard"] += 1
            survived = any(right2(k, M.guard_env(M.FT, cs2[k])) for k in kills); N["guard_survived"] += survived
            self.assertFalse(survived, hid)
        for gid, (a, b, kills) in GUARD.items():
            self.assertEqual(SRC.count(a), 1, gid); m = module(SRC.replace(a, b)); N["guard"] += 1
            survived = any(right(k, guard_env(m, cs[k])) for k in kills); N["guard_survived"] += survived
            self.assertFalse(survived, gid)
if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    print("GENERATED_CASES", N["cases"]); print("WRONG_TABLE_RUNS", N["wrong"], "SURVIVED", N["wrong_survived"]); print("GUARD_MUTANT_RUNS", N["guard"], "SURVIVED", N["guard_survived"])
    ok = result.wasSuccessful() and result.testsRun == 9 and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
    sys.exit(0 if ok and N == {"cases": 96, "wrong": 16, "wrong_survived": 0, "guard": 13, "guard_survived": 0} else 1)
