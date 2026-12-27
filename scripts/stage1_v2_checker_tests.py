"""Stage 1 v2 checker PR-1a-1 tests. Partial slice: verify_certificate accepts nothing yet (DE-23)."""
import ast, io, subprocess, sys, tokenize, unittest
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stage1_v2_checker import envelope, verify_certificate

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
            'for call in (lambda: c.envelope.envelope_ok("What is 2 + 3?", {}, "5", ("arithmetic",)),',
            '             lambda: c.envelope.check_span("What is 2 + 3?", [8, 9]),',
            '             lambda: c.verify_certificate("What is 2 + 3?", {}, "5")):',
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
