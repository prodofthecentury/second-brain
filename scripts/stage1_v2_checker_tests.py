"""Stage 1 v2 checker PR-1a-1 + PR-1a-3 tests. Partial slice: verify_certificate accepts nothing yet (DE-23)."""
import ast, io, subprocess, sys, tokenize, unittest
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stage1_v2_checker import envelope, literals, verify_certificate

ALLOWED = {"fractions", "hashlib", "math", "types", "datetime"}
Q = "What is 2 + 3?"


def cert(question=Q, answer="5", **changes):
    out = {"schema_version": "stage1_v2.cert.v1", "provenance": "deterministic_stage1_v2", "verifier_required": True,
           "question": question, "question_sha256": sha256(question.encode("utf-8")).hexdigest(),
           "query_kind": "arithmetic", "ir": [], "steps": [], "result": {}, "format_spec": {}, "answer": answer}
    out.update(changes)
    return out


class CheckerSliceTests(unittest.TestCase):
    def bad(self, question, certificate, answer):
        with self.assertRaises(envelope.Reject):
            envelope.envelope_ok(question, certificate, answer, ("arithmetic",))

    def test_01_envelope_accepts_well_formed(self):
        self.assertIsNone(envelope.envelope_ok(Q, cert(), "5", ("arithmetic",)))
        shared = [1]
        envelope.walk_container({"a": shared, "b": shared})
        times = "What is 2 \u00d7 3?"
        self.assertIsNone(envelope.envelope_ok(times, cert(times, "6"), "6", ("arithmetic",)))

    def test_02_envelope_types_and_keys(self):
        for c in (None, [], "x", cert(extra=1), {k: v for k, v in cert().items() if k != "ir"}):
            self.bad(Q, c, "5")
        for q in (None, 5):
            self.bad(q, cert(), "5")
        for q in ("", "   ", "x" * 513):
            self.bad(q, cert(question=q), "5")
        self.bad(type("SubStr", (str,), {})(Q), cert(question=Q), "5")
        self.bad(Q, cert(), None)
        for a in ("", "5\n", "caf\u00e9", "5" * 385):
            self.bad(Q, cert(answer=a), a)

    def test_03_schema_provenance_flag(self):
        for changes in ({"schema_version": "v2"}, {"provenance": "model"}, {"provenance": "llm"},
                        {"verifier_required": False}, {"verifier_required": 1}, {"verifier_required": "true"},
                        {"query_kind": "percent"}, {"query_kind": None}):
            self.bad(Q, cert(**changes), "5")

    def test_04_question_hash_answer_binding(self):
        other = "What is 2 + 4?"
        self.bad(other, cert(), "5")
        self.bad(Q, cert(question=other), "5")
        self.bad(Q, cert(question=other, question_sha256=sha256(Q.encode("utf-8")).hexdigest()), "5")
        for digest in ("0" * 64, cert()["question_sha256"].upper(), "abc", None):
            self.bad(Q, cert(question_sha256=digest), "5")
        self.bad(Q, cert(), "6")
        self.bad(Q, cert(answer="6"), "5")

    def test_05_hostile_containers_and_caps(self):
        cyclic = []
        cyclic.append(cyclic)
        deep = []
        for _ in range(39):
            deep = [deep]
        envelope.envelope_ok(Q, cert(ir=deep), "5", ("arithmetic",))
        deep = [deep]
        for ir in (cyclic, deep, [0] * 5000, "x" * 70000, 10 ** 9 + 1, 1.0, (1, 2), {1: "a"}):
            self.bad(Q, cert(ir=ir), "5")

        self.bad(Q, type("SubDict", (dict,), {})(cert()), "5")
        cyclic_dict = {}
        cyclic_dict["self"] = cyclic_dict
        self.bad(Q, cert(ir=cyclic_dict), "5")

    def test_06_question_hygiene(self):
        for q in ("\ufeffWhat is 2?", "What\u200b is 2?", "What\u202e is 2?", "What\tis 2?",
                  "What is \uff12?", "What is 2 @ 3?", "What is 2 < 3?"):
            self.bad(q, cert(q), "5")

    def test_07_span_bounds_and_non_space_edges(self):
        self.assertEqual(envelope.check_span(Q, [8, 9]), (8, 9))
        for question, span in ((Q, [9, 8]), (Q, [8, 0]), (Q, [8, 8]), (Q, [-1, 2]), (Q, [8, 99]), (Q, [7, 9]),
                               (Q, [8, 10]), (Q, [1, 1]), (Q, [True, 9]), (Q, [8, 9.0]), (Q, [8]), (Q, (8, 9)), (123, [0, 1]), (type("SubStr", (str,), {})(Q), [0, 4])):
            with self.assertRaises(envelope.Reject):
                envelope.check_span(question, span)

    def test_08_literal_values(self):
        F = literals.Fraction
        cases = [("12", "int", 12), ("1,000", "int", 1000), ("01", "int", None), ("1,00", "int", None),
                 ("2.5", "dec", F(5, 2)), (".5", "dec", F(1, 2)), ("1e3", "sci", 1000), ("1e65", "sci", None),
                 ("3/4", "frac", F(3, 4)), ("-3/4", "frac", F(-3, 4)), ("3/0", "frac", None),
                 ("3 / 4", "frac", None), ("50%", "pct", F(1, 2)), ("5", "hex", None), (5, "int", None)]
        hostile = [("1_000", "int"), ("\u0661", "int"), ("\uff11\uff12", "int"), (" 12", "int"), ("12 ", "int"),
                   ("+12", "int"), ("-12", "int"), ("", "int"), ("1,,000", "int"), ("1,0000", "int"),
                   ("nan", "dec"), ("inf", "dec"), ("1.", "dec"), (".", "dec"), ("1.2.3", "dec"), ("1e", "sci"),
                   ("1e1_0", "sci"), ("1e+\u0661", "sci"), ("1,0e3", "sci"), ("3/-4", "frac"), ("3/4/5", "frac"),
                   ("-3/0", "frac"), ("3/04", "frac"), ("50 %", "pct"), ("%", "pct"), ("50%%", "pct"),
                   ("9" * 33, "int"), ("1" * 321, "int"), (True, "int"), (1.5, "dec"), (None, "int"),
                   (type("SubStr", (str,), {})("12"), "int"), ("12", type("SubStr", (str,), {})("int")),
                   ("12", None), (b"12", "int")]
        cases += [("0/1", "frac", 0), ("1/" + "1" * 318, "frac", F(1, int("1" * 318))), ("1." + "0" * 31, "dec", 1), ("1e-2", "sci", F(1, 100)),
                  ("2.5e-1", "sci", F(1, 4)), ("1e+3", "sci", 1000), ("12.5%", "pct", F(1, 8))]
        hostile += [("1/" + "1" * 319, "frac"), ("9" * 160 + "/" + "9" * 160, "frac"), ("1." + "0" * 32, "dec"),
                    ("0." + "1" * 32, "dec"), ("1e01", "sci"), ("1e00", "sci"), ("1e+01", "sci"), ("1e-01", "sci"),
                    ("01,000", "int"), ("0,000", "int"), ("0,001", "int"), ("1,000e2", "sci"), ("1,000e3", "sci"),
                    ("+3/4", "frac"), ("+1/2", "frac"), ("-0/1", "frac"), ("-0/5", "frac"), ("1e2%", "pct"),
                    ("1E2%", "pct"), ("3/4", "int"), ("3/4", "dec"), ("2.5", "int"), ("1e3", "int"), ("1e3", "dec"),
                    ("12", "pct"), ("50%", "int"), ("1\u0661", "int"), ("1.\u0661", "dec"), ("1e\u0661", "sci"),
                    ("1/\u0661", "frac"), ("\u0661/2", "frac"), ("1\u0661%", "pct"), ("1,\u06610\u06610", "int")]
        for text, fmt, expected in cases:
            try:
                got = literals.literal_value(text, fmt)
            except Exception as err:
                got = "raised " + type(err).__name__
            self.assertEqual(got, expected, (text, fmt))
        for text, fmt in hostile:
            try:
                got = literals.literal_value(text, fmt)
            except Exception as err:
                got = "raised " + type(err).__name__
            self.assertIsNone(got, (text, fmt))
        self.assertEqual(literals.literal_value("9" * 32, "int"), F(int("9" * 32)))
        for text, fmt in (("50%", "pct"), ("12.5%", "pct"), ("2.5", "dec"), ("1e-2", "sci"), ("3/4", "frac")):
            self.assertIs(type(literals.literal_value(text, fmt)), F, (text, fmt))

    def test_09_canonical_rationals_and_strict_compare(self):
        self.assertEqual(literals.parse_rational("-3", "4"), literals.Fraction(-3, 4))
        self.assertEqual(literals.parse_rational("0", "1"), 0)
        for num, den in (("+1", "1"), ("05", "1"), (" 1", "1"), ("1 ", "1"), ("1_000", "1"), ("2", "4"), ("1", "0"),
                         ("1", "-2"), ("1", "02"), ("-0", "1"), ("", "1"), ("1", ""), (1, "1"), ("1", 1),
                         (True, "1"), ("1", True), (1.0, "1"), (None, "1"), ("\u0661", "1"), ("1", "\u0661"),
                         (type("SubStr", (str,), {})("1"), "1"), ("1", type("SubStr", (str,), {})("1")),
                         (type("SubInt", (int,), {})(1), "1"), ("1" * 321, "1"), ("1", "1" * 321),
                         (str(2 ** 1024), "1"), ("1", str(2 ** 1024))):
            with self.assertRaises(envelope.Reject):
                literals.parse_rational(num, den)
        self.assertEqual(literals.parse_rational(str(2 ** 1023), "1"), 2 ** 1023)
        self.assertTrue(literals.literal_matches("3/4", "frac", {"type": "rat", "num": "3", "den": "4"}))
        for out in ({"type": "rat", "num": "6", "den": "8"}, {"type": "rat", "num": 3, "den": "4"}, None,
                    {"type": "rat", "num": "3", "den": "4", "x": 1}, ["3", "4"],
                    type("SubDict", (dict,), {})({"type": "rat", "num": "3", "den": "4"})):
            self.assertFalse(literals.literal_matches("3/4", "frac", out))
        self.assertFalse(literals.literal_matches("3/0", "frac", {"type": "rat", "num": "3", "den": "0"}))
        self.assertFalse(literals.same(True, 1))
        self.assertFalse(literals.same(1, 1.0))
        self.assertFalse(literals.same([1], (1,)))
        self.assertFalse(literals.bits_ok(literals.Fraction(2 ** 1025)))
        self.assertTrue(literals.bits_ok(literals.Fraction(2 ** 1023)))
        with self.assertRaises(envelope.Reject):
            literals.parse_rational(str(2 ** 1025), "1")
        for num, den in (("9" * 4301, "1"), ("9" * 10000, "1"), ("1", "9" * 4301), ("1\u0661", "1"), ("1", "1\uff11"),
                         ("1\u0661", "2")):
            with self.assertRaises(envelope.Reject):
                literals.parse_rational(num, den)
        self.assertTrue(literals.canonical_int("9" * 320, True))
        self.assertTrue(literals.canonical_int("-" + "9" * 319, True))
        for text in ("9" * 321, "-" + "9" * 320, "1" * 321):
            self.assertFalse(literals.canonical_int(text, True), len(text))
        huge = "9" * 318 + "/1"
        self.assertFalse(literals.bits_ok(literals.literal_value(huge, "frac")))
        self.assertFalse(literals.literal_matches(huge, "frac", literals.rat_out(literals.literal_value(huge, "frac"))))
        self.assertFalse(literals.literal_matches("-0/1", "frac", {"type": "rat", "num": "0", "den": "1"}))
        self.assertTrue(literals.bits_ok(literals.Fraction(2 ** 1024 - 1)))
        self.assertTrue(literals.bits_ok(literals.Fraction(1, 2 ** 1024 - 1)))
        self.assertFalse(literals.bits_ok(literals.Fraction(2 ** 1024)))
        self.assertFalse(literals.bits_ok(literals.Fraction(-2 ** 1024)))
        self.assertFalse(literals.bits_ok(literals.Fraction(1, 2 ** 1024)))
        sub = type("SubStr", (str,), {})
        for out in ({"type": "rat", "num": sub("3"), "den": "4"}, {"type": "rat", "num": "3", "den": sub("4")},
                    {"type": sub("rat"), "num": "3", "den": "4"}):
            self.assertFalse(literals.literal_matches("3/4", "frac", out), out)
        self.assertFalse(literals.same([1, 2], [1]))
        self.assertFalse(literals.same([1], [1, 2]))
        self.assertFalse(literals.same([[1, 2]], [[1]]))
        self.assertFalse(literals.same({"a": "1"}, {"a": "1", "b": "2"}))
        self.assertFalse(literals.same({"a": ["1", "2"]}, {"a": ["1"]}))
        sub_dict = type("SubDict", (dict,), {})
        self.assertFalse(literals.same(sub_dict({"a": "1"}), {"a": "1"}))
        self.assertFalse(literals.same({"a": "1"}, sub_dict({"a": "1"})))
        self.assertFalse(literals.same({"a": 1}, {"a": True}))
        self.assertTrue(literals.same({"a": ["1", {"b": "2"}]}, {"a": ["1", {"b": "2"}]}))
        deep = []
        for _ in range(2000):
            deep = [deep]
        cyclic = []
        cyclic.append(cyclic)
        for bad in (deep, cyclic):
            self.assertFalse(literals.literal_matches("3/4", "frac", {"type": "rat", "num": bad, "den": "4"}))

    def test_10_public_entry_fails_closed(self):
        given, rejected = cert(), cert()
        for args in ((Q, given, "5"), (Q, rejected, "6"), (None, None, None), (Q, [], "5"), ("", {}, "")):
            self.assertIs(verify_certificate(*args), False)
        self.assertEqual((given, rejected), (cert(), cert()))

    def test_11_ast_import_isolation(self):
        for path in sorted((HERE / "stage1_v2_checker").rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    self.assertLessEqual(node.level, 1, path.name)
                    names = [] if node.level else [(node.module or "").split(".")[0]]
                else:
                    continue
                self.assertTrue(set(names) <= ALLOWED, (path.name, names))

    def test_12_subprocess_meta_path_isolation(self):
        child = "\n".join((
            "import builtins, sys",
            "ALLOWED, VIOLATIONS = " + repr(ALLOWED) + ", []",
            "PKG_DIR = " + repr(str(HERE / "stage1_v2_checker")),
            'SKIP = ("guarded_import", "find_spec", "from_pkg", "note", "canary")\nLOADER = ("get_data", "get_code", "exec_module", "load_module")',
            'IMPORTLIB = ("importlib", "_frozen_importlib", "_frozen_importlib_external")',
            'def from_pkg():\n    frame = sys._getframe(1)',
            '    while frame is not None:\n        name, code = frame.f_globals.get("__name__", ""), frame.f_code',
            '        if code.co_name in LOADER and (name.split(".")[0] in IMPORTLIB or code.co_filename.startswith("<frozen importlib")):\n            return False',
            '        if code.co_filename != "<string>" and code.co_name not in SKIP and name.split(".")[0] not in IMPORTLIB:\n            named = name == "stage1_v2_checker" or name.startswith(("stage1_v2_checker.", "scripts.stage1_v2_checker"))',
            '            return named or code.co_filename.replace(chr(92), "/").startswith(PKG_DIR.replace(chr(92), "/") + "/")\n        frame = frame.f_back',
            '    return False\ndef note(name, level):',
            '    if (level > 1 or (level == 0 and name.split(".")[0] not in ALLOWED | {"stage1_v2_checker"})) and from_pkg():\n        VIOLATIONS.append(name)',
            'class Block:',
            '    def find_spec(self, name, path=None, target=None):',
            '        note(name, 0)',
            'def canary(source, hook):\n    builtins.__import__ = guarded_import if hook else REAL_IMPORT',
            '    VIOLATIONS.clear()',
            '    exec(compile(source, PROBE, "exec"), {"__name__": "stage1_v2_checker.probe"})',
            '    return list(VIOLATIONS)',
            'REAL_IMPORT = builtins.__import__\ndef guarded_import(name, globals=None, locals=None, fromlist=(), level=0):',
            '    note(name, level)\n    return REAL_IMPORT(name, globals, locals, fromlist, level)\nsys.meta_path.insert(0, Block())\nPROBE = PKG_DIR + "/canary_probe.py"',
            'assert {"json", "sys"} <= set(canary("import json\\nimport sys", True)), "hook canary not recorded"',
            'assert "socket" in canary("import socket", False), "meta_path canary not recorded"',
            'builtins.__import__ = guarded_import',
            'VIOLATIONS.clear()',
            'import stage1_v2_checker as c',
            'from stage1_v2_checker import literals',
            'for call in (lambda: c.envelope.envelope_ok("What is 2 + 3?", {}, "5", ("arithmetic",)),',
            '             lambda: c.envelope.check_span("What is 2 + 3?", [8, 9]),',
            '             lambda: c.verify_certificate("What is 2 + 3?", {}, "5"),',
            '             lambda: literals.parse_rational("-3", "4"), lambda: literals.literal_value("3/4", "frac"),',
            '             lambda: literals.literal_matches("3/4", "frac", {"type": "rat", "num": "3", "den": "4"}),',
            '             lambda: literals.literal_value("12", "int"), lambda: literals.literal_value("1,000", "int"),',
            '             lambda: literals.literal_value("2.5", "dec"), lambda: literals.literal_value("1e-3", "sci"),',
            '             lambda: literals.literal_value("1e3", "sci"), lambda: literals.literal_value("50%", "pct"),',
            '             lambda: literals.literal_value("3/0", "frac"), lambda: literals.literal_value("-0/1", "frac"),',
            '             lambda: literals.literal_matches("3/4", "frac", None), lambda: literals.literal_matches("x", "int", None),',
            '             lambda: literals.parse_rational("1", "0"), lambda: literals.parse_rational("1", "2"),',
            '             lambda: literals.literal_value("5", "hex"), lambda: literals.literal_matches("9" * 318 + "/1", "frac", {"type": "rat", "num": "1", "den": "1"})):',
            '    try:',
            '        call()',
            '    except Exception:',
            '        pass',
            'assert c.verify_certificate("What is 2 + 3?", {}, "5") is False',
            'assert VIOLATIONS == [], VIOLATIONS',
            'print("ISOLATED")',
        ))
        run = subprocess.run([sys.executable, "-c", child], cwd=str(HERE), capture_output=True, text=True, timeout=60)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "ISOLATED"), run.stderr)

    def test_13_line_caps_and_no_semicolon_packing(self):
        total = 0
        for path in sorted((HERE / "stage1_v2_checker").rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            total += len(text.splitlines())
            self.assertLessEqual(len(text.splitlines()), 300, path.name)
            for tok in tokenize.generate_tokens(io.StringIO(text).readline):
                self.assertNotEqual(tok.string, ";", path.name)
        self.assertLessEqual(total, 1600)


def main(argv):
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    count = suite.countTestCases()
    ok = unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()
    if "--expect-tests" in argv:
        ok = ok and count == int(argv[argv.index("--expect-tests") + 1])
    print("tests", count)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
