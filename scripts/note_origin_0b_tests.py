import contextlib, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, types, unittest
from collections import Counter
from pathlib import Path
from unittest import mock
try: import _winapi
except ImportError: _winapi = None
TABLE = Path(__file__).resolve().parents[1] / "buildlog" / "measurements" / "note-origin-family-table.py"
TABLE_SHA256 = "f587bff71791562da9ed254dd5ac0192af2c9b39e8ddb1862a8c9a498ecd6d16"
SELF_SHA256 = "a438cb6a9f9cd49bb066582337e35e48e1ddbd31d7cd8c62a0b904f06ee2ed75"; SRC = TABLE.read_text(encoding="utf-8")
N = {"cases": 0, "wrong": 0, "wrong_survived": 0, "guard": 0, "guard_survived": 0, "hmutants": 0, "hguard": 0, "hguard_survived": 0, "hcheck": 0, "hcheck_survived": 0, "hfix": 0, "hfix_survived": 0}
HARNESS = TABLE.with_name("note-origin-mutants.py"); HZ = HARNESS.read_text(encoding="utf-8")
HARNESS_SHA256 = "8d41e7e969ff4ab5d9eba72c515053007868b5570fe92897378504ce216d70d0"
CLEAN = {}  # one clean-tree outcome run per tree for the whole suite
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
def harness(src=HZ, path=HARNESS):
    m = types.ModuleType("note_origin_mutants"); m.__file__ = str(path)
    exec(compile(src, str(path), "exec"), m.__dict__); m.CLEAN = CLEAN; return m
def hmain(H, argv):
    with mock.patch.dict(os.environ), contextlib.redirect_stdout(io.StringIO()) as o: rc = H.main(argv)
    return rc, o.getvalue()
def via(H, argv):  # stands in for a table module in guard_env, so the guard that runs is the harness's own call
    def guard():
        with contextlib.redirect_stdout(io.StringIO()) as o: rc = H.main(argv)
        if rc: raise Seen(o.getvalue().strip().removeprefix("FAIL "))
    return types.SimpleNamespace(Fail=Seen, guard=guard)
def guarded(H, argv):
    cs, right = guard_cases()
    return right("TMPDIR-equal", guard_env(via(H, argv), cs["TMPDIR-equal"]))
NOTES = "scripts/notes_store.py"
DEF = 'str(meta.get("origin") or "owner_note")'  # occurs twice in notes_store
ONCE, BODIES = "origin=" + DEF, {"fail": "False", "pass": "True"}
UNK = lambda s: 'origin="unknown"'  # positive control: forces the recorded origin, reached before and after wiring
FIX = {  # fixture run: old, new, declared N, test body, rc is 0, required output
    "F-KILL": (ONCE, UNK(ONCE), 1, "fail", True, "MUTANTS_RUN 1 SURVIVED 0"), "F-SURVIVE": (ONCE, UNK(ONCE), 1, "pass", False, "MUTANTS_RUN 1 SURVIVED 1"),
    "F-WRONGRUN": (ONCE, UNK(ONCE), 2, "fail", False, "MUTANTS_RUN 1 SURVIVED 1"), "F-NOOP": (ONCE, ONCE, 1, "fail", False, "REFUSED\nMUTANTS_RUN 0"),
    "F-ZERO": ("#absent " + ONCE, "", 1, "fail", False, "matched 0 times"), "F-TWO": (DEF, UNK(DEF), 1, "fail", False, "matched 2 times"),
    "F-RAISE": ("#absent " + ONCE, "", 1, "fail", False, "matched 0 times")}
def entry(name, module=None):
    old, new, n, body = FIX[name][:4]
    return (name, NOTES, old, new, n, module or os.path.join(TMP, f"fixture_{body}.py"))
def leftovers(d): return list(Path(d).rglob("note-origin-mutants-*"))
@contextlib.contextmanager
def scratch():  # the harness's temp dir for one run: a fresh dir under TMP, removed afterwards
    d = tempfile.mkdtemp(dir=TMP); t = os.path.join(d, "t"); os.mkdir(t)
    with mock.patch.dict(os.environ, {"TMPDIR": t, "TEMP": t, "TMP": t, "BRAIN_VAULT_DIR": os.path.join(d, "v")}), mock.patch.object(tempfile, "tempdir", None):
        yield d
    shutil.rmtree(d)
def probe(H, name):
    H.PARTS["probe"] = [entry(name)]
    with scratch() as d:
        rc, out = hmain(H, ["probe"]); ok = (rc == 0) == FIX[name][4] and FIX[name][5] in out and not leftovers(d)
    return ok
def fguard(H):
    H.PARTS["probe"] = [entry("F-KILL")]
    return guarded(H, ["probe"])
def self_ok(H):
    rc, out = hmain(H, ["--self-check"])
    return rc == 0 and "noop=refused default=accepted PASS" in out
HMUT = {"H1": ("accepted = changed > 0 or caller", "accepted = True", (self_ok, lambda H: probe(H, "F-NOOP"))),
        "H2": (" and survived == 0", "", (lambda H: probe(H, "F-SURVIVE"),)), "H3": (" and ran == [str(declared)]", "", (lambda H: probe(H, "F-WRONGRUN"),)),
        "H4": ("if s.count(old) != 1:", "if False:", (lambda H: probe(H, "F-ZERO"), lambda H: probe(H, "F-TWO"))),
        "H5": ("    try: t.guard()\n", "    try: pass\n", (lambda H: guarded(H, ["0b-2"]), fguard)),
        "H6": ("    finally:\n        remove(w)", "    except ZeroDivisionError:\n        raise\n    else:\n        remove(w)", (lambda H: probe(H, "F-RAISE"),))}
CALL = "read_recorded_origin(text)"
FAKES = {"S-DIRECT": "    " + CALL + "\n", "S-COMPUTED": '    getattr(sys.modules[__name__], "read_recorded_" + "origin")(text)\n'}
def fixture_precheck(name):
    """Pre-check one fixture tree pair with the harness copy inside the clean fixture tree (its ROOT is that tree)."""
    clean, mutant = os.path.join(TMP, "s-clean"), os.path.join(TMP, name)
    define = lambda tree: Path(tree, NOTES).write_text(Path(tree, NOTES).read_text(encoding="utf-8") + '\ndef read_recorded_origin(text):\n    return "unknown"\n', encoding="utf-8")
    if not os.path.isdir(clean): harness().copy(clean); define(clean)
    shutil.copytree(clean, mutant, symlinks=True); F = harness(path=Path(clean, "buildlog", "measurements", HARNESS.name))
    f = Path(mutant, NOTES); src = f.read_text(encoding="utf-8")
    if name in FAKES: F.apply(mutant, NOTES, "    return NoteRecord(\n        filename=filename,", FAKES[name] + "    return NoteRecord(\n        filename=filename,")
    else: f.write_text(src + ("_UNUSED_READER = read_recorded_origin\n" if name == "S-UNUSED" else "\n"), encoding="utf-8")
    w = tempfile.mkdtemp(dir=TMP)
    with mock.patch.dict(os.environ), contextlib.redirect_stdout(io.StringIO()) as o: F.precheck(name, F.ROOT, mutant, w)
    print(o.getvalue().strip())
    m = re.search(r"changed=(\d+) spy_clean=(\S+) spy_mutant=(\S+) backstop_clean=(\d+) backstop_mutant=(\d+) (\w+)", o.getvalue())
    shutil.rmtree(mutant); shutil.rmtree(w)
    return int(m[1]), m[2], m[3], int(m[5]) - int(m[4]), m[6]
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
    for body, ok in BODIES.items():
        Path(TMP, f"fixture_{body}.py").write_text(f"import unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertTrue({ok})\nunittest.main()\n", encoding="utf-8")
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
@contextlib.contextmanager
def winsim():  # as on Windows: case-folding normcase (upper so lowercase POSIX paths change), 8.3 long names, profile-dependent temp dir
    rp, RT = os.path.realpath, os.path.realpath(TMP)
    lng = lambda p, **k: (lambda q: q.replace(RT, RT + "-LONGNAME", 1) if q.startswith(RT) else q)(rp(p, **k))
    ptmp = lambda: os.path.join(TMP, "profile-temp-" + sha(os.environ.get("USERPROFILE", "").encode())[:8])
    with mock.patch.object(os.path, "normcase", lambda p: os.path.abspath(p).upper()), mock.patch.object(os.path, "realpath", lng), mock.patch.object(tempfile, "gettempdir", ptmp): yield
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
    def test_10_harness_pins_self_check_empty_part(self):
        self.assertEqual(sha(HARNESS.read_bytes().replace(b"\r\n", b"\n")), HARNESS_SHA256)
        H = harness(); self.assertEqual(H.PARTS, {"0b-2": [], "A1a-1": [["M01", "scripts/notes_store.py", "    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return \"owner_note\"", 9, "scripts/note_origin_reader_tests.py"], ["M02", "scripts/notes_store.py", "    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return seen[0]", 9, "scripts/note_origin_reader_tests.py"], ["M03", "scripts/notes_store.py", "    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return \"unknown\"", 9, "scripts/note_origin_reader_tests.py"], ["M04", "scripts/notes_store.py", "        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n", "        pass\n", 9, "scripts/note_origin_reader_tests.py"], ["M05", "scripts/notes_store.py", "    distinct = set(seen)\n", "    seen = seen[-1:]\n    distinct = set(seen)\n", 9, "scripts/note_origin_reader_tests.py"], ["M06", "scripts/notes_store.py", "    distinct = set(seen)\n", "    seen = seen[:1]\n    distinct = set(seen)\n", 9, "scripts/note_origin_reader_tests.py"], ["M13", "scripts/notes_store.py", "        return seen[0] if seen else \"owner_note\"", "        return seen[0] if seen else \"unknown\"", 9, "scripts/note_origin_reader_tests.py"], ["M14", "scripts/notes_store.py", "                if value == [] or value == \"\":\n                    items.append(\"owner_note\")", "                if value == [] or value == \"\":\n                    items.append(\"unknown\")", 9, "scripts/note_origin_reader_tests.py"], ["M15", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif isinstance(value, str) and value.strip() in NOTE_ORIGINS:\n                    items.append(value.strip())", 9, "scripts/note_origin_reader_tests.py"], ["M16", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n", "    seen = _origin_items(split[0] if split else None)[-1:]\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])[-1:]\n", 9, "scripts/note_origin_reader_tests.py"], ["M17", "scripts/notes_store.py", "            seen += _origin_items(lines[1:end])\n", "            pass\n", 9, "scripts/note_origin_reader_tests.py"], ["M18", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n", "    seen = []\n", 9, "scripts/note_origin_reader_tests.py"], ["M21", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif False:\n                    items.append(value.strip())", 9, "scripts/note_origin_reader_tests.py"], ["M24", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())\n                else:\n                    items.append(\"unknown\")\n        i = j if match else i + 1\n    return items\n\n\ndef read_recorded_origin(text: str) -> str:\n    \"\"\"The one reader of a note's recorded origin. Every origin value in both readings counts.\"\"\"\n    split = split_frontmatter(text)\n    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    distinct = set(seen)\n    if len(distinct) <= 1:\n        return seen[0] if seen else \"owner_note\"\n    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"\n", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value)\n                else:\n                    items.append(\"unknown\")\n        i = j if match else i + 1\n    return items\n\n\ndef read_recorded_origin(text: str) -> str:\n    \"\"\"The one reader of a note's recorded origin. Every origin value in both readings counts.\"\"\"\n    split = split_frontmatter(text)\n    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    distinct = set(seen)\n    if len(distinct) <= 1:\n        result = seen[0] if seen else \"owner_note\"\n    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            result = reading\n            break\n    else:\n        result = \"owner_import\" if \"owner_import\" in distinct else \"unknown\"\n    return result.strip() if isinstance(result, str) and result not in NOTE_ORIGINS and result.strip() in _NOT_OWNER_WRITTEN else result\n", 9, "scripts/note_origin_reader_tests.py"], ["M25", "scripts/notes_store.py", "    raw_meta, body_lines = parsed\n", "    raw_meta, body_lines = parsed\n    meta_probe = read_recorded_origin(text)\n", 9, "scripts/note_origin_reader_tests.py"], ["M26", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n", "    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    seen = []\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    seen += _origin_items(split[0] if split else None)\n", 9, "scripts/note_origin_reader_tests.py"], ["M27", "scripts/notes_store.py", "    raw_meta, body_lines = parsed\n", "    raw_meta, body_lines = parsed\n    meta_probe = getattr(sys.modules[__name__], \"read_recorded_\" + \"origin\")(text)\n", 9, "scripts/note_origin_reader_tests.py"]], "A1a-2a": [["M09", "scripts/notes_store.py", "    meta[\"origin\"] = read_recorded_origin(text)\n", "    meta[\"origin\"] = str(parse_frontmatter_values(raw_meta).get(\"origin\") or \"owner_note\")\n", 11, "scripts/note_origin_wiring_tests.py"], ["M19", "scripts/notes_store.py", ", \"origin\": read_recorded_origin(text)}, text or \"\"", ", \"origin\": \"unknown\"}, text or \"\"", 11, "scripts/note_origin_wiring_tests.py"], ["M10", "scripts/notes_store.py", "        preserved_atom_origin = atom_origin_map.get(str(parent_rec.origin or \"\").strip(), \"imported_unknown\")", "        preserved_atom_origin = atom_origin_map.get(str(parent_rec.origin or \"\").strip(), \"user_local\")", 11, "scripts/note_origin_wiring_tests.py"], ["M11", "scripts/notes_store.py", "    return ORIGIN_LABELS.get(origin, \"origin: unknown, unverified\")", "    return ORIGIN_LABELS[\"owner_note\"]", 11, "scripts/note_origin_wiring_tests.py"], ["M20", "scripts/notes_store.py", "    return ORIGIN_LABELS.get(origin, \"origin: unknown, unverified\")", "    return ORIGIN_LABELS.get(origin, \"origin: owner_note, unverified\")", 11, "scripts/note_origin_wiring_tests.py"], ["M22", "scripts/streaming_chat.py", "\"origin_label\": note_origin_label(rec.origin)", "\"origin_label\": note_origin_label(\"owner_note\")", 11, "scripts/note_origin_wiring_tests.py"], ["M23", "scripts/notes_store.py", "    \"agent_capture\": \"origin: agent_capture, not owner-written, unverified\",", "    \"agent_capture\": \"origin: agent_capture, unverified\",", 11, "scripts/note_origin_wiring_tests.py"], ["M21", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif False:\n                    items.append(value.strip())", 11, "scripts/note_origin_wiring_tests.py"]]})
        rc, out = hmain(H, ["--self-check"])
        self.assertEqual(rc, 0, out); self.assertIn("noop=refused default=accepted PASS", out); self.assertRegex(out, r"spy_clean=[1-9]\d* spy_mutant=[1-9]\d* ")
        self.assertEqual(hmain(H, ["0b-2"]), (0, "MUTANTS_RUN 0 SURVIVED 0\n"))
        for argv in (["probe"], [], ["0b-2", "x"]): self.assertEqual(hmain(H, argv)[0], 2, argv)
    def test_11_harness_guard_cases(self):
        def sweep(count):
            H = harness(); cs, right = guard_cases()
            for name, env in cs.items():
                N["hguard"] += count
                with self.subTest(name, counted=count): self.assertTrue(right(name, guard_env(via(H, ["0b-2"]), env)), name)
            for gid, (a, b, kills) in GUARD.items():
                m = module(SRC.replace(a, b)); H.table = lambda: m
                survived = any(right(k, guard_env(via(H, ["0b-2"]), cs[k])) for k in kills)
                N["hmutants"] += count; N["hguard_survived"] += count and survived
                with self.subTest(gid, counted=count): self.assertFalse(survived, gid)
        sweep(1)
        with winsim(): sweep(0)
    def test_12_harness_check_mutants_H1_H6(self):
        for hid, (a, b, checks) in HMUT.items():
            self.assertEqual(HZ.count(a), 1, hid); M = harness(HZ.replace(a, b)); N["hcheck"] += 1
            survived = any([check(M) for check in checks]); N["hcheck_survived"] += survived
            with self.subTest(hid): self.assertFalse(survived, hid)
    def test_13_fixture_runs_and_cleanup(self):
        H = harness()
        for name in (*FIX, "F-GUARD"):
            ok = fguard(H) if name == "F-GUARD" else probe(H, name); N["hfix"] += 1; N["hfix_survived"] += not ok
            with self.subTest(name): self.assertTrue(ok, name)
        self.assertEqual(leftovers(TMP), [])
        H.PARTS["probe"] = [entry("F-KILL", os.path.join(TMP, "absent.py"))]  # uncounted: a missing test module fails closed
        with scratch() as d:
            rc, out = hmain(H, ["probe"]); self.assertEqual(rc, 1); self.assertIn("test module missing", out); self.assertIn("MUTANTS_RUN 0", out)
            self.assertEqual(leftovers(d), [])
        with scratch() as d:  # uncounted: cleanup after a real exception, raised once the temp copy exists
            def boom(*a): self.assertEqual(len(leftovers(d)), 1); raise OSError("boom")
            H.precheck = boom
            with self.assertRaisesRegex(OSError, "boom"): hmain(H, ["probe"])
            self.assertEqual(leftovers(d), [])
    def test_14_spy_and_new_caller(self):
        for name in FAKES:
            changed, spy, spy2, _, decision = fixture_precheck(name)
            with self.subTest(name): self.assertEqual((changed, decision), (0, "ACCEPTED")); self.assertGreater(int(spy2), int(spy))
    def test_15_backstop_cannot_decide_alone(self):
        changed, spy, spy2, extra, decision = fixture_precheck("S-UNUSED")
        self.assertEqual((changed, spy2 == spy, decision), (0, True, "REFUSED")); self.assertGreaterEqual(extra, 1)
        changed, _, spy2, extra, decision = fixture_precheck("S-COMPUTED")
        self.assertEqual((changed, extra, decision), (0, 0, "ACCEPTED")); self.assertGreaterEqual(int(spy2), 1)
        self.assertEqual(fixture_precheck("S-NOOP")[4], "REFUSED")
    def test_9_guard_mutants_G1_G4(self):
        cs, right = guard_cases()
        self.assertTrue(junction_check(sys.modules[__name__]))
        with winsim():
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
FULL_N = {"cases": 96, "wrong": 16, "wrong_survived": 0, "guard": 13, "guard_survived": 0, "hmutants": 12, "hguard": 26, "hguard_survived": 0, "hcheck": 6, "hcheck_survived": 0, "hfix": 8, "hfix_survived": 0}
CATALOGUE_SORT = "sorted(item_id)"  # deterministic shard order across runs/platforms (Red-team LOW d9f9a926)
ZERO_N, GROUPS = {k: 0 for k in FULL_N}, {f"test_{i}" for i in range(1, 16)}
def parse_shard(s):
    m = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", str(s))
    if not m or int(m[1]) > int(m[2]): raise ValueError("bad shard")
    return int(m[1]), int(m[2])
def parse_workers(w):
    cpu = os.cpu_count() or 1; n = min(4, max(1, cpu)) if str(w) == "auto" else int(w)
    return min(n, cpu) if n >= 1 else (_ for _ in ()).throw(ValueError("bad workers"))
def case_execs():
    rows = [("test_2", f"F{i:02d}") for i in range(1, 27)] + [("test_3", "C19")] + [("test_4", c) for c in ("C14", "C15")] + [("test_5", c) for c in ("N01", "N02", "N04", "N05", "N06", "N07", "N08", "N09", "N11", "N12", "N13")]
    return rows + [("test_6", f"C{i:02d}") for i in range(19)] + [("test_6", c) for c in CASES if str(c).startswith("V4-") and c != "V4-M08"]
def catalogue():
    ids = [f"case:{g}:{c}" for g, c in case_execs()] + [f"guard:{n}" for n in guard_cases()[0]]
    ids += [f"wrong:{t}:{m}" for t in sorted(WRONG) for m in sorted(PRE)] + [f"gmut:{g}" for g in (*GUARD, "P1")]
    return sorted(ids + [f"hmut:{h}" for h in HMUT] + [f"fix:{n}" for n in (*FIX, "F-GUARD")] + ["sweep:harness_guard", "pin:layout", "pin:harness", "spy:backstop"])

def item_groups(ids):
    g, M = set(), {"guard": "test_8", "wrong": "test_7", "gmut": "test_9", "hmut": "test_12", "fix": "test_13", "sweep": "test_11"}
    for iid in ids: q = iid.split(":"); g.update(("test_14", "test_15") if q[0] == "spy" else [q[1] if q[0] == "case" else "test_1" if q[0] == "pin" and q[1] == "layout" else "test_10" if q[0] == "pin" else M[q[0]]])
    return g
def contrib(iid):
    z, k = dict(ZERO_N), iid.split(":")[0]
    z.update({"cases": 1} if k in ("case", "guard") else {"wrong": 1} if k == "wrong" else {"guard": 1} if k == "gmut" else {"hcheck": 1} if k == "hmut" else {"hfix": 1} if k == "fix" else {"hguard": 26, "hmutants": 12} if k == "sweep" else {}); return z
def expect_n(ids):
    e = dict(ZERO_N)
    for iid in ids: [e.__setitem__(k, e[k] + v) for k, v in contrib(iid).items()]
    return e
def assign_ids(ids, k, n): return [iid for i, iid in enumerate(ids) if i % n == k - 1]
def merge_children(children, assigned, expect):
    ids, merged = [], dict(ZERO_N)
    for rc, payload in children:
        if rc != 0 or not isinstance(payload, dict): return False
        ids.extend(payload.get("executed_item_ids") or []); [merged.__setitem__(key, merged.get(key, 0) + val) for key, val in (payload.get("N") or {}).items()]
    return Counter(ids) == Counter(assigned) and merged == expect and all(merged[s] == 0 for s in merged if s.endswith("survived"))
def run_item(iid):
    T, q = NoteOrigin0bTableTests, iid.split(":")
    if iid == "pin:layout": return T("test_1_pins_self_pin_layout").test_1_pins_self_pin_layout()
    if iid == "pin:harness": return T("test_10_harness_pins_self_check_empty_part").test_10_harness_pins_self_check_empty_part()
    if iid == "spy:backstop": t = T("test_14_spy_and_new_caller"); t.test_14_spy_and_new_caller(); return t.test_15_backstop_cannot_decide_alone()
    if iid == "sweep:harness_guard": return T("test_11_harness_guard_cases").test_11_harness_guard_cases()
    if q[0] == "case": return T("case").case(q[2])
    if q[0] == "guard":
        cs, right = guard_cases(); N["cases"] += 1
        if not right(q[1], guard_env(FT, cs[q[1]])): raise AssertionError(q[1])
        return
    if q[0] == "wrong":
        a, b, cid = WRONG[q[1]]; assert SRC.count(a) == 1, q[1]; _, argvs = files(cid); assert run(argvs[0])[0] == 1, cid
        r = subprocess.run([sys.executable, "-c", PRE[q[2]] + RUN, *argvs[0]], input=SRC.replace(a, b), text=True, capture_output=True)
        N["wrong"] += 1; N["wrong_survived"] += r.returncode != 0; assert r.returncode == 0, q[1]; return
    if q[0] == "gmut":
        cs, right = guard_cases(); N["guard"] += 1
        if q[1] == "P1":
            L = HSRC.split("\n"); LS = [x.strip() for x in L]; assert LS.count(CLEARED_NEW) == 1 and LS.count(FAKE_NEW) == 1
            L[LS.index(CLEARED_NEW)] = CLEARED_OLD; L[LS.index(FAKE_NEW)] = "    fake = {}"
            M = hmodule("\n".join(L)); cs2, right2 = M.guard_cases(); survived = any(right2(k, M.guard_env(M.FT, cs2[k])) for k in ("V5-PROFILE",))
        else:
            a, b, kills = GUARD[q[1]]; assert SRC.count(a) == 1, q[1]; m = module(SRC.replace(a, b)); survived = any(right(k, guard_env(m, cs[k])) for k in kills)
        N["guard_survived"] += survived; assert not survived, q[1]; return
    if q[0] == "hmut":
        a, b, checks = HMUT[q[1]]; assert HZ.count(a) == 1, q[1]; M = harness(HZ.replace(a, b)); N["hcheck"] += 1
        survived = any(check(M) for check in checks); N["hcheck_survived"] += survived; assert not survived, q[1]; return
    H = harness(); ok = fguard(H) if q[1] == "F-GUARD" else probe(H, q[1]); N["hfix"] += 1; N["hfix_survived"] += not ok; assert ok, q[1]
def shard_setup(tmp):
    global TMP; FT.guard(); TMP = tmp; os.makedirs(TMP, exist_ok=True)
    for body, ok in BODIES.items(): Path(TMP, f"fixture_{body}.py").write_text(f"import unittest\nclass T(unittest.TestCase):\n    def test(self): self.assertTrue({ok})\nunittest.main()\n", encoding="utf-8")
def take_flags(argv):
    shard, workers, worker, wid, items, tmp_root, rest, i = "1/1", os.environ.get("NOTE_ORIGIN_0B_WORKERS", "1"), False, "0", None, None, [], 0
    args = list(argv)
    while i < len(args):
        x = args[i]
        if x == "--shard-worker": worker = True; i += 1; continue
        if x in ("--shard", "--workers", "--worker-id", "--items", "--tmp-root") and i + 1 < len(args):
            val = args[i + 1]; i += 2
            shard, workers, wid, items, tmp_root = {"--shard": (val, workers, wid, items, tmp_root), "--workers": (shard, val, wid, items, tmp_root), "--worker-id": (shard, workers, val, items, tmp_root), "--items": (shard, workers, wid, val.split(",") if val else [], tmp_root)}.get(x, (shard, workers, wid, items, val)); continue
        rest.append(x); i += 1
    return shard, workers, worker, wid, items, tmp_root, rest
def run_child(cmd, timeout=1800):
    kw = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True, **({"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)} if os.name == "nt" else {"start_new_session": True})}
    p = subprocess.Popen(cmd, **kw)
    try: out, err = p.communicate(timeout=timeout); return p.returncode, out, err
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True) if os.name == "nt" else None
        try: os.killpg(p.pid, 9) if os.name != "nt" else p.kill()
        except OSError: p.kill()
        p.communicate(); return 1, "", "timeout"
def worker_main(k, wid, items, tmp_root):
    shard_setup(os.path.join(tmp_root, f"{k}-{wid}")); executed = []
    try:
        for iid in items: run_item(iid); executed.append(iid)
        print("SHARD_JSON", json.dumps({"executed_item_ids": executed, "N": dict(N)}, sort_keys=True))
        return 0 if executed == list(items) and all(N[s] == 0 for s in N if s.endswith("survived")) else 1
    except Exception as e:
        print("SHARD_JSON", json.dumps({"executed_item_ids": executed, "N": dict(N), "error": str(e)}, sort_keys=True)); return 1
    finally: shutil.rmtree(TMP, ignore_errors=True)

def shard_main(k, n, w):
    setUpModule()
    try:
        ids = catalogue()
        if len(case_execs()) != 70 or len(guard_cases()[0]) != 26 or expect_n(ids) != FULL_N or item_groups(ids) != GROUPS: raise AssertionError("catalogue")
        assigned = assign_ids(ids, k, n)
        if not assigned: return 1
        children = []
        for wid, chunk in enumerate(assigned[i::w] for i in range(w)):
            if not chunk: continue
            rc, out, err = run_child([sys.executable, str(Path(__file__).resolve()), "--shard-worker", "--shard", f"{k}/{n}", "--worker-id", str(wid), "--tmp-root", TMP, "--items", ",".join(chunk)])
            sys.stdout.write(out); sys.stderr.write(err); line = [ln for ln in out.splitlines() if ln.startswith("SHARD_JSON ")]; children.append((rc, json.loads(line[-1][11:]) if line else {}))
        return 0 if merge_children(children, assigned, expect_n(assigned)) else 1
    finally: tearDownModule()
if __name__ == "__main__":
    try:
        shard, workers, worker, wid, items, tmp_root, rest = take_flags(sys.argv[1:]); k, n = parse_shard(shard); w = parse_workers(workers)
        if rest: raise ValueError("argv")
    except Exception: sys.exit(1)
    if worker: sys.exit(worker_main(k, wid, items or [], tmp_root or tempfile.mkdtemp(prefix="note-origin-0b-worker-")))
    if n == 1 and w == 1:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
        print("GENERATED_CASES", N["cases"]); print("WRONG_TABLE_RUNS", N["wrong"], "SURVIVED", N["wrong_survived"]); print("GUARD_MUTANT_RUNS", N["guard"], "SURVIVED", N["guard_survived"])
        print("HARNESS_GUARD_CASES", N["hguard"]); print("HARNESS_GUARD_MUTANT_RUNS", N["hmutants"], "SURVIVED", N["hguard_survived"])
        print("HARNESS_CHECK_RUNS", N["hcheck"], "SURVIVED", N["hcheck_survived"]); print("HARNESS_FIXTURE_RUNS", N["hfix"], "SURVIVED", N["hfix_survived"])
        ok = result.wasSuccessful() and result.testsRun == 15 and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
        sys.exit(0 if ok and N == FULL_N else 1)
    sys.exit(shard_main(k, n, w))
