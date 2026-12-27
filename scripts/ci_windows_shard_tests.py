"""CI Windows sharding checks for 0b/wiring (card H-20261228-ci-windows-shard-scripts-pr2a-v4)."""
import hashlib, importlib.util, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT, SCRIPTS, PY = Path(__file__).resolve().parents[1], Path(__file__).resolve().parent, sys.executable
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "BRAIN_VAULT_DIR": os.environ.get("BRAIN_VAULT_DIR", "/nonexistent-vault")}
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def run(args, timeout=1800): return subprocess.run([PY, *args], cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=timeout)
B0, BW, UNSH = load("b0", SCRIPTS / "note_origin_0b_tests.py"), load("bw", SCRIPTS / "note_origin_wiring_tests.py"), None
def unsharded():
    global UNSH
    if UNSH is None: UNSH = run([str(SCRIPTS / "note_origin_0b_tests.py")])
    return UNSH
def with_tmp(fn):
    B0.setUpModule()
    try: return fn()
    finally: B0.tearDownModule()

def independent_ids():
    rows = [("test_2", f"F{i:02d}") for i in range(1, 27)] + [("test_3", "C19")] + [("test_4", c) for c in ("C14", "C15")]
    rows += [("test_5", c) for c in ("N01", "N02", "N04", "N05", "N06", "N07", "N08", "N09", "N11", "N12", "N13")]
    rows += [("test_6", f"C{i:02d}") for i in range(19)] + [("test_6", c) for c in B0.CASES if str(c).startswith("V4-") and c != "V4-M08"]
    ids = [f"case:{g}:{c}" for g, c in rows] + [f"guard:{n}" for n in B0.guard_cases()[0]]
    ids += [f"wrong:{t}:{m}" for t in sorted(B0.WRONG) for m in sorted(B0.PRE)] + [f"gmut:{g}" for g in (*B0.GUARD, "P1")]
    return sorted(ids + [f"hmut:{h}" for h in B0.HMUT] + [f"fix:{n}" for n in (*B0.FIX, "F-GUARD")] + ["sweep:harness_guard", "pin:layout", "pin:harness", "spy:backstop"]), rows
class T(unittest.TestCase):
    def test_t01_independent_recount(self):
        r = unsharded(); self.assertEqual(r.returncode, 0, r.stderr[-300:] + r.stdout[-300:]); self.assertEqual(re.findall(r"^Ran (\d+) tests? in ", r.stderr, re.M), ["15"]); self.assertIn("GENERATED_CASES 96", r.stdout)
        ids, rows = with_tmp(independent_ids); self.assertEqual((len(rows), with_tmp(lambda: len(B0.guard_cases()[0])), with_tmp(B0.catalogue), B0.expect_n(ids)), (70, 26, ids, B0.FULL_N))
    def test_t02_0b_bijection(self):
        ids = with_tmp(B0.catalogue)
        for n in (1, 4, 6): flat = [i for k in range(1, n + 1) for i in B0.assign_ids(ids, k, n)]; self.assertEqual((sorted(flat), len(set(flat))), (ids, len(ids)))
    def test_t03_wiring_bijection(self):
        methods = sorted(m for m in dir(BW.WiringTests) if m.startswith("test_w")); self.assertEqual(len(methods), 11)
        for n in (1, 2, 3): flat = [methods[i] for k in range(1, n + 1) for i in range(11) if i % n == k - 1]; self.assertEqual((sorted(flat), len(set(flat))), (methods, 11))
    def test_t04_sum_expect(self):
        ids = with_tmp(B0.catalogue)
        for n in (1, 4, 6):
            acc = dict(B0.ZERO_N)
            for k in range(1, n + 1):
                for key, val in B0.expect_n(B0.assign_ids(ids, k, n)).items(): acc[key] += val
            self.assertEqual(acc, B0.FULL_N)
    def test_t05_fail_closed_bad_shard(self):
        for args in (["--shard", "0/2"], ["--shard", "3/2"], ["--shard", "x"], ["--workers", "0"]): self.assertNotEqual(run([str(SCRIPTS / "note_origin_0b_tests.py"), *args], 30).returncode, 0)
        self.assertNotEqual(run([str(SCRIPTS / "note_origin_wiring_tests.py"), "--shard", "0/2"], 30).returncode, 0)
    def test_t06_child_rc_rejected(self):
        assigned, expect = ["pin:layout"], B0.expect_n(["pin:layout"])
        self.assertFalse(B0.merge_children([(1, {"executed_item_ids": assigned, "N": expect})], assigned, expect)); self.assertTrue(B0.merge_children([(0, {"executed_item_ids": assigned, "N": expect})], assigned, expect))
    def test_t07_omit_dup_rejected(self):
        assigned, expect = ["pin:layout", "pin:harness"], B0.expect_n(["pin:layout", "pin:harness"])
        self.assertFalse(B0.merge_children([(0, {"executed_item_ids": ["pin:layout"], "N": expect})], assigned, expect)); self.assertFalse(B0.merge_children([(0, {"executed_item_ids": assigned + ["pin:layout"], "N": expect})], assigned, expect))
    def test_t08_tmp_isolation(self):
        src = (SCRIPTS / "note_origin_0b_tests.py").read_text(encoding="utf-8")
        self.assertIn('os.path.join(tmp_root, f"{k}-{wid}")', src); self.assertIn("subprocess.Popen", src); self.assertNotIn("threading", src)
        r = run([str(SCRIPTS / "note_origin_0b_tests.py"), "--shard", "1/6", "--workers", "2"]); self.assertEqual(r.returncode, 0, r.stderr[-400:] + r.stdout[-400:]); self.assertIn("SHARD_JSON", r.stdout)
    def test_t09_novault_isolation(self):
        src = (SCRIPTS / "note_origin_0b_tests.py").read_text(encoding="utf-8")
        self.assertIn('assert not any(FT.ROOT.glob(".note-origin-0b-novault-*"))', src); self.assertEqual(unsharded().returncode, 0); self.assertFalse(any(ROOT.glob(".note-origin-0b-novault-*")))
    def test_t10_wiring_module_default(self):
        r = run(["-m", "unittest", "scripts.note_origin_wiring_tests"], 3600); self.assertEqual(r.returncode, 0, r.stderr[-300:]); self.assertRegex(r.stderr, r"Ran 11 tests? in ")
    def test_t11_m_unittest_shard_fails(self): self.assertNotEqual(run(["-m", "unittest", "scripts.note_origin_wiring_tests", "--shard", "1/2"], 30).returncode, 0)
    def test_t12_direct_shard_strip(self):
        src = (SCRIPTS / "note_origin_wiring_tests.py").read_text(encoding="utf-8"); self.assertIn("shard, sys.argv = _wiring_shard(sys.argv)", src)
        for shard in ("1/2", "2/2"): r = run([str(SCRIPTS / "note_origin_wiring_tests.py"), "--shard", shard], 3600); self.assertEqual(r.returncode, 0, r.stderr[-300:])
    def test_t13_w10_unsharded(self):
        src = (SCRIPTS / "note_origin_wiring_tests.py").read_text(encoding="utf-8"); self.assertIn('env.pop("NOTE_ORIGIN_WIRING_SHARD", None)', src); self.assertIn("sys.argv = [sys.argv[1], '-v']", src); self.assertIn('self.assertEqual(ran, ["11"]', src)
    def test_t14_test_all_parity(self):
        src, safety = (SCRIPTS / "test_all.py").read_text(encoding="utf-8"), (SCRIPTS / "system_safety_tests.py").read_text(encoding="utf-8")
        self.assertIn("ignore_cleanup_errors=True", src); self.assertIn("ci_windows_shard_tests", src); self.assertIn('("-m", "unittest", "scripts.note_origin_wiring_tests")', src); self.assertIn('"ci_windows_shard_tests"', safety)
    def test_t15_pin_integrity(self):
        raw = (SCRIPTS / "note_origin_0b_tests.py").read_bytes(); blanked = re.sub(rb'SELF_SHA256 = "[0-9a-f]{64}"', b'SELF_SHA256 = ""', raw, count=1)
        self.assertEqual(hashlib.sha256(blanked.replace(b"\r\n", b"\n")).hexdigest(), B0.SELF_SHA256); self.assertEqual(B0.HARNESS_SHA256, "8d41e7e969ff4ab5d9eba72c515053007868b5570fe92897378504ce216d70d0")
        self.assertEqual(([x.strip() for x in raw.decode().split("\n")].count(B0.CLEARED_NEW), [x.strip() for x in raw.decode().split("\n")].count(B0.FAKE_NEW), B0.CATALOGUE_SORT), (1, 1, "sorted(item_id)"))
MUTANTS = (
    ("M01", "scripts/note_origin_0b_tests.py", '["sweep:harness_guard", "pin:layout", "pin:harness", "spy:backstop"]', '["sweep:harness_guard", "pin:layout", "pin:harness"]'),
    ("M02", "scripts/note_origin_0b_tests.py", "if i % n == k - 1]", "if i % n == k]"),
    ("M03", "scripts/note_origin_0b_tests.py", "if rc != 0 or not isinstance(payload, dict): return False", "if not isinstance(payload, dict): return False"),
    ("M04", "scripts/note_origin_0b_tests.py", "return Counter(ids) == Counter(assigned) and merged == expect and all(merged[s] == 0 for s in merged if s.endswith(\"survived\"))", "return merged == expect and all(merged[s] == 0 for s in merged if s.endswith(\"survived\"))"),
    ("M05", "scripts/note_origin_0b_tests.py", "p = subprocess.Popen(cmd, **kw)", "p = type('T', (), {'pid': 0, 'returncode': 0, 'communicate': lambda self, timeout=None: ('', ''), 'kill': lambda self: None})()"),
    ("M06", "scripts/note_origin_wiring_tests.py", "shard, sys.argv = _wiring_shard(sys.argv)", "shard = '1/1'"),
    ("M07", "scripts/note_origin_wiring_tests.py", 'env.pop("NOTE_ORIGIN_WIRING_SHARD", None)', "pass"),
)
def mutant_killed(mid, path, old, new):
    src = (ROOT / path).read_text(encoding="utf-8")
    if src.count(old) != 1: return False
    mutated = src.replace(old, new, 1)
    if mid == "M05":
        ns = {"__name__": "mut", "__file__": str(ROOT / path)}; exec(compile(mutated, path, "exec"), ns)
        rc, out, _ = ns["run_child"]([PY, "-c", "print(123)"], 10); return not (rc == 0 and "123" in out)
    if mid in ("M06", "M07"):
        tmp = SCRIPTS / "_wiring_shard_mut.py"; tmp.write_text(mutated, encoding="utf-8")
        try:
            if mid == "M06": return run([str(tmp), "--shard", "1/2"], 30).returncode != 0
            os.environ["NOTE_ORIGIN_WIRING_SHARD"] = "2/2"
            try: load("wmut", tmp).WiringTests("test_w10_sympy_off_subprocess").test_w10_sympy_off_subprocess(); return False
            except Exception: return True
            finally: os.environ.pop("NOTE_ORIGIN_WIRING_SHARD", None)
        finally: tmp.unlink(missing_ok=True)

    ns = {"__name__": "mut", "__file__": str(ROOT / path)}; exec(compile(mutated, path, "exec"), ns)
    if mid == "M01":
        ns["setUpModule"]()
        try: return ns["catalogue"]() != with_tmp(lambda: independent_ids()[0])
        finally: ns["tearDownModule"]()
    if mid == "M02": return ns["assign_ids"](["a", "b", "c", "d"], 1, 2) != B0.assign_ids(["a", "b", "c", "d"], 1, 2)
    assigned = ["pin:layout"] if mid == "M03" else ["pin:layout", "pin:harness"]; expect = B0.expect_n(assigned)
    payload = {"executed_item_ids": assigned if mid == "M03" else ["pin:layout"], "N": expect}
    return ns["merge_children"]([(1 if mid == "M03" else 0, payload)], assigned, expect) is True
if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
    survived = [mid for mid, path, old, new in MUTANTS if not mutant_killed(mid, path, old, new)]
    print("MUTANTS_RUN", len(MUTANTS), "SURVIVED", len(survived), survived)
    sys.exit(0 if result.wasSuccessful() and result.testsRun == 15 and not survived else 1)
