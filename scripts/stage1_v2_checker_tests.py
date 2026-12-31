"""Stage 1 v2 checker tests. verify_certificate accepts scalar arithmetic certificates only (DE-23)."""
import ast, io, subprocess, sys, tokenize, unittest
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stage1_v2_checker import align, coverage, envelope, format as fmt, literals, replay, verify_certificate

ALLOWED = {"fractions", "hashlib", "math", "types", "datetime"}
Q = "What is 2 + 3?"


def cert(question=Q, answer="5", **changes):
    out = {"schema_version": "stage1_v2.cert.v1", "provenance": "deterministic_stage1_v2", "verifier_required": True,
           "question": question, "question_sha256": sha256(question.encode("utf-8")).hexdigest(),
           "query_kind": "arithmetic", "ir": [], "steps": [], "result": {}, "format_spec": {}, "answer": answer}
    out.update(changes)
    return out


def rat(text):
    num, _, den = text.partition("/")
    return {"type": "rat", "num": num, "den": den or "1"}


def lit(text, start, end, raw="int"):
    value = rat(text)
    return {"node": "rat_lit", "num": value["num"], "den": value["den"], "raw_format": raw, "span": [start, end]}


def binary(op, left, right):
    return {"node": "binary", "op": op, "left": left, "right": right, "span": [left["span"][0], right["span"][1]]}


def unary(op, arg, start):
    return {"node": "unary", "op": op, "arg": arg, "span": [start, arg["span"][1]]}


def func(name, args, start, end):
    return {"node": "func", "name": name, "args": args, "span": [start, end]}


def scalar(question, ir, outs, answer, decimal=False, **changes):
    steps = []

    def walk(node, path):
        kind = node["node"]
        if kind == "rat_lit":
            op, inputs = "lit_rat", []
        elif kind == "unary":
            op, inputs = "unary_" + node["op"], [walk(node["arg"], path + ".arg")]
        elif kind == "func":
            op = "func_" + node["name"]
            inputs = [walk(arg, "%s.args[%d]" % (path, j)) for j, arg in enumerate(node["args"])]
        else:
            op, inputs = node["op"], [walk(node["left"], path + ".left"), walk(node["right"], path + ".right")]
        name = "s%d" % len(steps)
        steps.append({"id": name, "ir_path": path, "op": op, "inputs": inputs, "params": {}, "out": rat(outs[len(steps)])})
        return name

    walk(ir, "$")
    spec = {"style": "bare_number", "prefer_decimal": decimal, "force_decimal": False,
            "unit_display": None, "rounding_mode": None, "rounding_places": None}
    out = cert(question, answer, ir=ir, steps=steps, result=rat(outs[-1]), format_spec=spec)
    out.update(changes)
    return out


def five(**changes):
    return dict(scalar(Q, binary("add", lit("2", 8, 9), lit("3", 12, 13)), ["2", "3", "5"], "5"), **changes)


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

    def rejects(self, call, *args):
        try:
            call(*args)
        except envelope.Reject:
            return
        except Exception as err:
            self.fail("raised %s instead of Reject" % type(err).__name__)
        self.fail("accepted %r" % (args,))

    def test_14_coverage_parentheses_and_grouping(self):
        C = coverage
        sub_int = type("SubInt", (int,), {})
        proof = C.Proof("(1 + (2))")
        self.assertEqual(proof.pairs, {0: 8, 8: 0, 5: 7, 7: 5})
        self.assertEqual((bytes(proof.cover), proof.nodes, proof.lopsided_allowed, proof.lopsided_used), (bytes(9), 0, False, 0))
        for q in ("(1", "1)", ")(", "((1)", None, 5, b"(1)", type("SubStr", (str,), {})("(1)")):
            self.rejects(C.Proof, q)
        proof = C.Proof("abcdef")
        proof.mark(1, 3)
        self.assertEqual(bytes(proof.cover), b"\x00\x01\x01\x00\x00\x00")
        proof.mark(3, 4)
        proof.mark(0, 1)
        proof.mark(5, 6)
        for start, end in ((2, 4), (1, 3), (0, 6), (3, 3), (4, 2), (-1, 2), (4, 7), (True, 3), (4, 5.0), (4, True)):
            self.rejects(proof.mark, start, end)
        proof = C.Proof("a  b   c")
        self.assertEqual([proof.left(i) for i in range(9)], [0, 1, 1, 1, 4, 4, 4, 4, 8])
        self.assertEqual([proof.right(i) for i in range(9)], [0, 3, 3, 3, 7, 7, 7, 7, 8])
        self.assertEqual(C.normal_words("  Divided \u00f7  BY "), "divided / by")
        self.assertEqual(C.normal_words("2 \u00d7 3 \u2212 1"), "2 * 3 - 1")
        for text in (None, 5, b"x", type("SubStr", (str,), {})("A")):
            self.rejects(C.normal_words, text)
        self.assertEqual(C.span_of({"span": [1, 4]}), (1, 4))
        for node in (None, [], "x", {}, {"span": [1]}, {"span": [1, 2, 3]}, {"span": (1, 2)}, {"span": [True, 2]}, {"span": [1, True]}, {"span": [1, False]},
                     {"span": [1, sub_int(2)]}, {"span": type("SubList", (list,), {})([0, 1])}, {"span": [1, 2.0]}, type("SubDict", (dict,), {})({"span": [1, 2]})):
            self.rejects(C.span_of, node)
        cases = [("(2 + 3)", 1, 6, True, [0, 6]), ("((2 + 3))", 2, 7, True, [0, 1, 7, 8]),
                 ("( 2 + 3 )", 2, 7, True, [0, 8]), ("abs(2 + 3)", 4, 9, False, []),
                 ("ABS (2)", 5, 6, False, []), ("foo(2)", 4, 5, True, [3, 5]), ("x_(2)", 3, 4, True, [2, 4]),
                 ("(2 + 3) + 4", 1, 6, True, [0, 6]), ("(2 + 3) + 4", 10, 11, False, []),
                 ("(2 + 3 + 4)", 1, 6, False, []), ("2 + 3", 0, 5, False, []), ("(2)", 1, 2, True, [0, 2]),
                 ("", 0, 0, False, []), ("_abs(2)", 5, 6, True, [4, 6]), ("1abs(2)", 5, 6, False, []), ("abs(2)x", 4, 5, False, []),
                 ("((2 + 3))", 2, 8, True, [0, 8])]
        for q, start, end, want, marked in cases:
            proof = C.Proof(q)
            self.assertIs(C.grouped(proof, start, end), want, q)
            self.assertEqual([i for i, b in enumerate(proof.cover) if b], marked, q)
        proof = C.Proof("(2 + 3)")
        proof.mark(0, 1)
        self.rejects(C.grouped, proof, 1, 6)
        for start, end in ((True, 3), (0, True), (sub_int(1), 3), (1, sub_int(3))):
            self.rejects(C.Proof("abcdef").mark, start, end)
        self.assertEqual([C.Proof(" ").left(0), C.Proof("").left(0), C.Proof(" a").left(1)], [0, 0, 0])

    def test_15_operator_gaps_surfaces_and_precedence(self):
        C = coverage
        cases = [("2 + 3", 1, 4, "+", 2, 3), ("(2) + (3)", 3, 6, "+", 4, 5), ("2+3", 1, 2, "+", 1, 2),
                 ("((2)) x 3", 5, 8, "x", 6, 7), ("2  divided by  3", 1, 15, "divided by", 3, 13)]
        for q, start, end, text, a, b in cases:
            proof = C.Proof(q)
            self.assertEqual(C.operator_gap(proof, start, end), (text, a, b), q)
            self.assertEqual([i for i, x in enumerate(proof.cover) if x], list(range(a, b)), q)
        for q, start, end in (("2 3", 1, 1), ("(2)(3)", 2, 4), ("23", 1, 1), ("", 0, 0)):
            self.rejects(C.operator_gap, C.Proof(q), start, end)
        good = [("2 + 3", "add", "+", 2, 3), ("2 plus 3", "add", "plus", 2, 6), ("2 - 3", "sub", "-", 2, 3), ("2 \u2212 3", "sub", "\u2212", 2, 3),
                ("2 minus 3", "sub", "minus", 2, 7), ("2 * 3", "mul", "*", 2, 3), ("2 x 3", "mul", "x", 2, 3), ("2 X 3", "mul", "X", 2, 3),
                ("2 \u00d7 3", "mul", "\u00d7", 2, 3), ("2 times 3", "mul", "times", 2, 7), ("2 / 3", "div", "/", 2, 3),
                ("2 \u00f7 3", "div", "\u00f7", 2, 3), ("2 divided by 3", "div", "divided by", 2, 12), ("2 % 3", "mod", "%", 2, 3),
                ("2 mod 3", "mod", "mod", 2, 5), ("2 ^ 3", "pow", "^", 2, 3), ("2 ** 3", "pow", "**", 2, 4)]
        for q, op, text, a, b in good:
            C.surface_ok(C.Proof(q), op, text, a, b)
        bad = [("2 + 3", "sub", "+", 2, 3), ("2 + 3", "add", "-", 2, 3), ("2 + 3", "pow", "+", 2, 3), ("2x3", "mul", "x", 1, 2),
               ("2x 3", "mul", "x", 1, 2), ("2 x3", "mul", "x", 2, 3), ("x2 x 3", "mul", "x", 0, 1), ("2 x 3", "mul", " x", 1, 3),
               ("2 -3", "sub", "-", 2, 3), ("-3", "sub", "-", 0, 1), ("2 \u22123", "sub", "\u2212", 2, 3), ("2 + 3", "add", "", 1, 4),
               ("2 + 3", "add", "plus plus", 1, 4), ("2 + 3", None, " + ", 1, 4), ("2 + 3", "neg", " + ", 1, 4)]
        for item in bad:
            q, op, text, a, b = item[:5]
            self.rejects(C.surface_ok, C.Proof(q), op, text, a, b)
        self.rejects(C.surface_ok, C.Proof("2 + 3"), "add", None, 1, 4)
        proof = C.Proof("what is 2 -3")
        self.rejects(C.surface_ok, proof, "sub", "-", 10, 11)
        proof.lopsided_allowed = True
        C.surface_ok(proof, "sub", "-", 10, 11)
        self.assertEqual(proof.lopsided_used, 1)
        self.rejects(C.surface_ok, proof, "sub", "-", 10, 11)
        proof = C.Proof("what is 2 -3 - 4")
        proof.lopsided_allowed = True
        C.surface_ok(proof, "sub", "-", 13, 14)
        self.assertEqual(proof.lopsided_used, 0)
        lit, add, mul, pw = {"node": "rat_lit"}, {"node": "binary", "op": "add"}, {"node": "binary", "op": "mul"}, {"node": "binary", "op": "pow"}
        for parent in ("add", "mul", "pow"):
            for side in ("left", "right"):
                for child in (lit, {"node": "func"}, {"node": "var_ref"}, {"node": "quantity"}):
                    C.precedence_ok(parent, side, child, False)
                C.precedence_ok(parent, side, {"node": "unknown"}, True)
        level = {"add": 1, "sub": 1, "mul": 2, "div": 2, "mod": 2, "pow": 4}
        for parent, pp in level.items():
            for child_op, cp in level.items():
                for side in ("left", "right"):
                    if cp > pp or (cp == pp and (side == "left") != (parent == "pow")):
                        C.precedence_ok(parent, side, {"node": "binary", "op": child_op}, False)
                    else:
                        self.rejects(C.precedence_ok, parent, side, {"node": "binary", "op": child_op}, False)
        C.precedence_ok("pow", "right", {"node": "unary"}, False)
        C.precedence_ok("add", "left", {"node": "unary"}, False)
        for parent, side, child in (("add", "right", add), ("pow", "left", pw),
                                    ("pow", "left", {"node": "unary"}), ("add", "left", {"node": "other"}),
                                    ("add", "left", {"node": "binary", "op": "neg"}), ("add", "left", {"node": "binary"}),
                                    ("add", "left", None), ("add", "left", []), ("neg", "left", lit), ("add", "mid", lit),
                                    ("add", "left", type("SubDict", (dict,), {})(lit))):
            self.rejects(C.precedence_ok, parent, side, child, False)
        self.assertEqual([C.operator_gap(C.Proof("(2)+3"), 2, 4), C.operator_gap(C.Proof("2+(3)"), 0, 3)], [("+", 3, 4), ("2+", 0, 2)])
        for q, op, text, a, b in (("2- 3", "sub", " - ", 1, 2), ("2 - 3", type("SubStr", (str,), {})("sub"), "-", 2, 3), ("2 - 3", "sub", type("SubStr", (str,), {})("-"), 2, 3),
                                 ("x ", "mul", "x", 0, 1), ("- 3 ", "sub", "-", 0, 1), ("2- 3", "sub", "-", 1, 2), ("2 \tx\t 3", "mul", "\tx\t", 2, 5), ("2 \nx 3", "mul", "\nx", 2, 4), ("2 \u00a0x 3", "mul", "\u00a0x", 2, 4)):
            self.rejects(C.surface_ok, C.Proof(q), op, text, a, b)
        for q, op, text, a, b in (("2+3", "add", "+", 1, 2), ("2minus 3", "sub", "minus", 1, 6), (" x ", "mul", " x ", 1, 2), (" - 3", "sub", "-", 1, 2), (" − 3", "sub", "−", 1, 2)):
            self.assertIsNone(C.surface_ok(C.Proof(q), op, text, a, b) or envelope.envelope_ok(q, cert(q, "-3"), "-3", ("arithmetic",)))
        for parent, child in ((type("SubStr", (str,), {})("add"), lit), ("add", {"node": "binary", "op": type("SubStr", (str,), {})("mul")})):
            self.rejects(C.precedence_ok, parent, "left", child, False)

    def aligned(self, q, ir, depth=1):
        proof = coverage.Proof(q)
        start, end = coverage.span_of(ir)
        align.frame(proof, start, end, align.CALC_LEADS, True)
        align.check_node(proof, ir, depth)
        align.coverage_complete(proof)
        return proof
    def test_16_alignment_literals_unary_binary_and_frames(self):
        lit = lambda num, a, b, fmt="int", den="1": {"node": "rat_lit", "num": num, "den": den, "raw_format": fmt, "span": [a, b]}
        binary = lambda op, left, right, a, b: {"node": "binary", "op": op, "left": left, "right": right, "span": [a, b]}
        unary = lambda op, arg, a, b: {"node": "unary", "op": op, "arg": arg, "span": [a, b]}
        add = binary("add", lit("2", 8, 9), binary("mul", lit("3", 12, 13), lit("4", 16, 17), 12, 17), 8, 17)
        good = [("What is 2 + 3 * 4?", add, 5),
                ("(2 + 3) * -4", binary("mul", binary("add", lit("2", 1, 2), lit("3", 5, 6), 1, 6), unary("neg", lit("4", 11, 12), 10, 12), 1, 12), 6),
                ("What is 3 squared?", binary("pow", lit("3", 8, 9), lit("2", 10, 17), 8, 17), 3), ("What is 2 cubed?", binary("pow", lit("2", 8, 9), lit("3", 10, 15), 8, 15), 3),
                ("What is -2 ^ 2?", unary("neg", binary("pow", lit("2", 9, 10), lit("2", 13, 14), 9, 14), 8, 14), 4),
                ("What is 1e3 + 1?", binary("add", lit("1000", 8, 11, "sci"), lit("1", 14, 15), 8, 15), 3),
                ("What is 2 + 3.", binary("add", lit("2", 8, 9), lit("3", 12, 13), 8, 13), 3), ("+5", unary("pos", lit("5", 1, 2), 0, 2), 2),
                ("Calculate 5 - -3", binary("sub", lit("5", 10, 11), unary("neg", lit("3", 15, 16), 14, 16), 10, 16), 4),
                ("What is 5 \u2212 3?", binary("sub", lit("5", 8, 9), lit("3", 12, 13), 8, 13), 3), ("-(2 + 3)", unary("neg", binary("add", lit("2", 2, 3), lit("3", 6, 7), 2, 7), 0, 7), 4)]
        for q, ir, nodes in good:
            self.assertEqual(self.aligned(q, ir).nodes, nodes, q)
        plain = binary("add", lit("2", 0, 1), lit("3", 4, 5), 0, 5)
        bad = [("2 + 4", plain), ("2 + 3 4", plain), ("2 + 3 x", plain), ("2 - 3", plain), ("please 2 + 3", plain),
               ("2 +  3", binary("add", lit("2", 0, 1), lit("3", 5, 6), 0, 5)),
               ("2 + 3 * 4", binary("mul", binary("add", lit("2", 0, 1), lit("3", 4, 5), 0, 5), lit("4", 8, 9), 0, 9))]
        for change in ({"num": "3"}, {"raw_format": "hex"}, {"raw_format": 5}, {"raw_format": True}, {"extra": 1}, {"den": "0"}, {"num": "02"}):
            bad.append(("2", dict(lit("2", 0, 1), **change)))
        for kind in ("var_ref", "quantity", "other", None):
            bad.append(("2", dict(lit("2", 0, 1), node=kind)))
        for ir in (None, [], lit("2", True, 1), lit("2", 0, 3), lit("2", 0, 0), lit("2", 1, 0)):
            bad.append(("2", ir))
        neg = unary("neg", lit("4", 1, 2), 0, 2)
        bad += [("-4", dict(neg, op="pos")), ("-4", dict(neg, op="neg", extra=1)), ("-4", dict(neg, op="minus")),
                ("-4x", unary("neg", binary("add", lit("4", 1, 2), lit("1", 3, 4), 1, 4), 0, 4)), ("-(-4)", unary("neg", unary("neg", lit("4", 3, 4), 2, 4), 0, 5)),
                ("-4", unary("neg", lit("4", 1, 2), 0, 1)), ("-4+1", unary("neg", binary("add", lit("4", 1, 2), lit("1", 3, 4), 1, 4), 0, 4)),
                ("-4", unary("neg", lit("4", 0, 2), 0, 2))]
        sq = binary("pow", lit("3", 0, 1), lit("2", 2, 9), 0, 9)
        for change in ({"num": "3"}, {"den": "2"}, {"raw_format": "dec"}, {"node": "unary"}):
            bad.append(("3 squared", dict(sq, right=dict(lit("2", 2, 9), **change))))
        bad += [("3 squared 4", binary("pow", lit("3", 0, 1), lit("2", 2, 9), 0, 11)), ("2 + 3", dict(plain, left=lit("2", 1, 2))),
                ("2 + 3", dict(plain, op="plus")), ("2 + 3", dict(plain, right=[lit("3", 4, 5)]))]
        for q, ir in bad:
            with self.subTest(q=q, ir=ir):
                self.rejects(self.aligned, q, ir)
        self.aligned("3 SQUARED", sq)
        self.assertEqual(self.aligned("2", lit("2", 0, 1), 32).nodes, 1)
        self.rejects(self.aligned, "2", lit("2", 0, 1), 33)
        proof = coverage.Proof("What is 2")
        self.assertEqual(align.frame(proof, 8, 9, align.CALC_LEADS, True), 9)
        for q, s, e, dot in (("Please 2", 7, 8, True), ("2.", 0, 1, True), ("2!", 0, 1, True), ("What is 2 x", 8, 9, True)):
            self.rejects(align.frame, coverage.Proof(q), s, e, align.CALC_LEADS, dot)
        self.assertEqual(align.frame(coverage.Proof("2."), 0, 1, align.CALC_LEADS, False), 1)
        self.assertEqual(align.frame(coverage.Proof("(2)"), 1, 2, align.CALC_LEADS, True), 3)
        proof = coverage.Proof("2 3")
        proof.mark(0, 1)
        self.rejects(align.coverage_complete, proof)
        proof.mark(2, 3)
        self.assertIsNone(align.coverage_complete(proof))

    def test_17_alignment_functions_and_limits(self):
        lit = lambda num, a, b, fmt="int", den="1": {"node": "rat_lit", "num": num, "den": den, "raw_format": fmt, "span": [a, b]}
        func = lambda name, args, a, b: {"node": "func", "name": name, "args": args, "span": [a, b]}
        unary = lambda op, arg, a, b: {"node": "unary", "op": op, "arg": arg, "span": [a, b]}
        good = [("sqrt(16) + abs(-3)", {"node": "binary", "op": "add", "span": [0, 18], "left": func("sqrt", [lit("16", 5, 7)], 0, 8),
                 "right": func("abs", [unary("neg", lit("3", 16, 17), 15, 17)], 11, 18)}, 6),
                ("min(3, 1, 2) * 2", {"node": "binary", "op": "mul", "span": [0, 16], "right": lit("2", 15, 16),
                 "left": func("min", [lit("3", 4, 5), lit("1", 7, 8), lit("2", 10, 11)], 0, 12)}, 6),
                ("max(1, 2) - min(5, 3)", {"node": "binary", "op": "sub", "span": [0, 21], "left": func("max", [lit("1", 4, 5), lit("2", 7, 8)], 0, 9),
                 "right": func("min", [lit("5", 16, 17), lit("3", 19, 20)], 12, 21)}, 7),
                ("floor(2.5) + ceil(2.5)", {"node": "binary", "op": "add", "span": [0, 22], "left": func("floor", [lit("5", 6, 9, "dec", "2")], 0, 10),
                 "right": func("ceil", [lit("5", 18, 21, "dec", "2")], 13, 22)}, 5),
                ("ABS( (2) )", func("abs", [lit("2", 6, 7)], 0, 10), 2), ("abs((2))", func("abs", [lit("2", 5, 6)], 0, 8), 2)]
        for q, ir, nodes in good:
            self.assertEqual(self.aligned(q, ir).nodes, nodes, q)
        ab = func("abs", [lit("2", 4, 5)], 0, 6)
        bad = [("abs(2", dict(ab, span=[0, 5])), ("abs 2)", ab), ("abs(2))", dict(ab, span=[0, 7])), ("abs(2, 3)", func("abs", [lit("2", 4, 5), lit("3", 7, 8)], 0, 9)),
               ("min(3)", func("min", [lit("3", 4, 5)], 0, 6)), ("min(3 1)", func("min", [lit("3", 4, 5), lit("1", 6, 7)], 0, 8)),
               ("min(3, 1", func("min", [lit("3", 4, 5), lit("1", 7, 8)], 0, 8)), ("foo(2)", func("foo", [lit("2", 4, 5)], 0, 6)),
               ("abs(2)", dict(ab, name="Abs")), ("abs(2)", dict(ab, name=5)), ("abs(2)", dict(ab, args=(lit("2", 4, 5),))),
               ("abs(2)", dict(ab, extra=1)), ("abs(2)", dict(ab, args=[])), ("abx(2)", ab), ("abs(3)", ab),
               ("abs(2) x", dict(ab, span=[0, 8])), ("abs(2,)", func("abs", [lit("2", 4, 5)], 0, 7))]
        plain = {"node": "binary", "op": "add", "left": lit("2", 0, 1), "right": lit("3", 4, 5), "span": [0, 5]}
        SS, SL = type("SS", (str,), {}), type("SL", (list,), {})
        pins = [("-(2x3)", unary("neg", {"node": "binary", "op": "add", "left": lit("2", 2, 3), "right": lit("3", 4, 5), "span": [2, 5]}, 0, 5)),
                ("abs(2)", dict(ab, name=SS("abs"))), ("abs(2)", dict(ab, args=SL(ab["args"]))),
                ("min(1,2,)", func("min", [lit("1", 4, 5), lit("2", 6, 7)], 0, 9)), ("min(1,2)x", func("min", [lit("1", 4, 5), lit("2", 6, 7)], 0, 9)),
                ("min(1 2)", func("min", [lit("1", 4, 5), lit("2", 6, 7)], 0, 8)), ("min(1,x2)", func("min", [lit("1", 4, 5), lit("2", 7, 8)], 0, 9)),
                ("abs(2", func("abs", [lit("2", 4, 5)], 0, 5)), ("2 + 3", dict(plain, span=[0, 4])), ("2 + 3", dict(plain, span=[1, 5])),
                ("2 + 3", dict({k: v for k, v in plain.items() if k != "op"}, node="other")),
                ("2 + 3", dict(plain, node="other")), ("min(1- 2)", func("min", [lit("1", 4, 5), lit("2", 7, 8)], 0, 9)),
                ("Compute 7 * (3 - 5)", {"node": "binary", "op": "mul", "span": [7, 18], "left": lit("7", 8, 9),
                 "right": {"node": "binary", "op": "sub", "left": lit("3", 13, 14), "right": lit("5", 17, 18), "span": [13, 18]}})]
        bad += pins
        for q, ir in bad:
            with self.subTest(q=q, ir=ir):
                self.rejects(self.aligned, q, ir)
        q = "min(" + ",".join(["1"] * 17) + ")"
        args = [lit("1", 4 + 2 * i, 5 + 2 * i) for i in range(17)]
        self.rejects(self.aligned, q, func("min", args, 0, len(q)))
        q = "min(" + ",".join(["1"] * 16) + ")"
        self.aligned(q, func("min", [lit("1", 4 + 2 * i, 5 + 2 * i) for i in range(16)], 0, len(q)))
        proof = coverage.Proof("1")
        proof.nodes = 127
        align.check_node(proof, lit("1", 0, 1), 1)
        self.assertEqual(proof.nodes, 128)
        proof = coverage.Proof("1")
        proof.nodes = 128
        self.rejects(align.check_node, proof, lit("1", 0, 1), 1)
        deep = unary("neg", lit("4", 1, 2), 0, 2)
        fdeep = func("abs", [lit("2", 4, 5)], 0, 6)
        for node_q, node, ok_depth, bad_depth in (("-4", deep, 31, 32), ("abs(2)", fdeep, 31, 32), ("2 + 3 * 4", {"node": "binary", "op": "add", "left": lit("2", 0, 1), "span": [0, 9],
                                                  "right": {"node": "binary", "op": "mul", "left": lit("3", 4, 5), "right": lit("4", 8, 9), "span": [4, 9]}}, 30, 31),
                                                 ("min(3, 1, 2) * 2", {"node": "binary", "op": "mul", "span": [0, 16], "right": lit("2", 15, 16),
                                                  "left": func("min", [lit("3", 4, 5), lit("1", 7, 8), lit("2", 10, 11)], 0, 12)}, 30, 31)):
            self.aligned(node_q, node, ok_depth)
            self.rejects(self.aligned, node_q, node, bad_depth)
        sq = {"node": "binary", "op": "pow", "left": lit("3", 0, 1), "right": lit("2", 2, 9), "span": [0, 9]}
        self.aligned("3 squared", sq, 31)
        self.rejects(self.aligned, "3 squared", sq, 32)
        proof = self.aligned("What is 2 + 3 * 4?", {"node": "binary", "op": "add", "left": lit("2", 8, 9), "span": [8, 17],
                             "right": {"node": "binary", "op": "mul", "left": lit("3", 12, 13), "right": lit("4", 16, 17), "span": [12, 17]}})
        self.assertEqual((bytes(proof.cover), proof.lopsided_allowed), (b"\x01\x01\x01\x01\x00\x01\x01\x00\x01\x00\x01\x00\x01\x00\x01\x00\x01\x01", True))
        proof = self.aligned("(2)", lit("2", 1, 2))
        self.assertIs(proof.lopsided_allowed, False)
        self.aligned("What is ((2 + 3))?", {"node": "binary", "op": "add", "left": lit("2", 10, 11), "right": lit("3", 14, 15), "span": [10, 15]})
        self.aligned("((2))", lit("2", 2, 3))
        proof = self.aligned("What's 7 * 8? ", {"node": "binary", "op": "mul", "left": lit("7", 7, 8), "right": lit("8", 11, 12), "span": [7, 12]})
        self.assertEqual(bytes(proof.cover), b"\x01\x01\x01\x01\x01\x01\x00\x01\x00\x01\x00\x01\x01\x00")

    def test_18_replay_postorder_steps_and_binary_ops(self):
        L = lambda num, den="1": {"node": "rat_lit", "num": num, "den": den, "raw_format": "int", "span": [0, 1]}
        B = lambda op, left, right: {"node": "binary", "op": op, "left": left, "right": right, "span": [0, 1]}
        U = lambda op, arg: {"node": "unary", "op": op, "arg": arg, "span": [0, 1]}
        S = lambda i, path, op, inputs, num, den="1": {"id": "s%d" % i, "ir_path": path, "op": op, "inputs": inputs, "params": {},
                                                        "out": {"type": "rat", "num": num, "den": den}}
        add = B("add", L("2"), B("mul", L("3"), L("4")))
        steps = [S(0, "$.left", "lit_rat", [], "2"), S(1, "$.right.left", "lit_rat", [], "3"), S(2, "$.right.right", "lit_rat", [], "4"),
                 S(3, "$.right", "mul", ["s1", "s2"], "12"), S(4, "$", "add", ["s0", "s3"], "14")]
        self.assertEqual([p for p, _ in replay.postorder(add, "$", [])], ["$.left", "$.right.left", "$.right.right", "$.right", "$"])
        self.assertEqual(replay.replay(add, steps), literals.Fraction(14))
        self.assertEqual(replay.replay(L("3", "4"), [S(0, "$", "lit_rat", [], "3", "4")]), literals.Fraction(3, 4))
        good = [(B("sub", L("2"), L("5")), "sub", "-3"), (B("div", L("1"), L("3")), "div", "1/3"), (B("mod", L("10"), L("3")), "mod", "1"),
                (B("pow", L("2"), L("10")), "pow", "1024"), (B("pow", L("2"), L("-2")), "pow", "1/4"), (B("pow", L("0"), L("3")), "pow", "0"),
                (B("mod", L("0"), L("3")), "mod", "0"), (B("mul", L("-2"), L("3")), "mul", "-6")]
        for ir, op, want in good:
            num, _, den = want.partition("/")
            st = [S(0, "$.left", "lit_rat", [], ir["left"]["num"]), S(1, "$.right", "lit_rat", [], ir["right"]["num"]), S(2, "$", op, ["s0", "s1"], num, den or "1")]
            with self.subTest(op=op, want=want):
                self.assertEqual(replay.replay(ir, st), literals.Fraction(want))
        for op, arg_op in (("neg", "unary_neg"), ("pos", "unary_pos")):
            st = [S(0, "$.arg", "lit_rat", [], "4"), S(1, "$", arg_op, ["s0"], "-4" if op == "neg" else "4")]
            self.assertEqual(replay.replay(U(op, L("4")), st), literals.Fraction(-4 if op == "neg" else 4))
        bad = []
        def changed(index, **fields):
            st = [dict(s) for s in steps]
            st[index].update(fields)
            return st
        bad += [steps[:-1], steps + [S(5, "$", "add", ["s0", "s3"], "14")], [], tuple(steps), None]
        bad += [changed(4, id="s5"), changed(0, id="s1"), changed(3, ir_path="$"), changed(3, op="add"), changed(3, inputs=["s2", "s1"]),
                changed(3, inputs=("s1", "s2")), changed(3, params={"x": 1}), changed(3, out={"type": "rat", "num": "12", "den": "1", "x": 1}),
                changed(4, out={"type": "rat", "num": "15", "den": "1"}), changed(4, out={"type": "rat", "num": "28", "den": "2"}),
                changed(4, out={"type": "int", "num": "14", "den": "1"}), changed(4, out=["14"]), changed(0, inputs=["s0"]),
                changed(3, extra=1), [dict(s, params=[]) for s in steps]]
        bad.append([dict(s) for s in steps[:4]] + [{k: v for k, v in steps[4].items() if k != "params"}])
        bad.append([type("SD", (dict,), {})(s) for s in steps])
        for st in bad:
            with self.subTest(st=st):
                self.rejects(replay.replay, add, st)
        for ir, op in ((B("div", L("1"), L("0")), "div"), (B("mod", L("-1"), L("3")), "mod"), (B("mod", L("1"), L("0")), "mod"),
                       (B("mod", L("5"), L("2", "2")), "mod"), (B("mod", L("5", "2"), L("2")), "mod"), (B("pow", L("0"), L("0")), "pow"),
                       (B("pow", L("0"), L("-1")), "pow"), (B("pow", L("2"), L("65")), "pow"), (B("pow", L("2"), L("1", "2")), "pow"),
                       (B("pow", L("2"), L("-65")), "pow")):
            st = [S(0, "$.left", "lit_rat", [], ir["left"]["num"], ir["left"]["den"]), S(1, "$.right", "lit_rat", [], ir["right"]["num"], ir["right"]["den"]),
                  S(2, "$", op, ["s0", "s1"], "0")]
            with self.subTest(op=op, ir=ir):
                self.rejects(replay.replay, ir, st)
        big = B("pow", L("2"), L("64"))
        self.assertEqual(replay.replay(big, [S(0, "$.left", "lit_rat", [], "2"), S(1, "$.right", "lit_rat", [], "64"), S(2, "$", "pow", ["s0", "s1"], str(2 ** 64))]),
                         literals.Fraction(2 ** 64))
        self.assertEqual(replay.power(literals.Fraction(3), 5), literals.Fraction(243))
        self.rejects(replay.power, literals.Fraction(2), 1025)
        self.rejects(replay.power, literals.Fraction(1, 2), -1025)
        chain = L("1")
        for _ in range(64):
            chain = B("add", chain, L("1"))
        self.rejects(replay.replay, chain, [])
        self.assertEqual(len(replay.postorder(chain, "$", [])), 129)
        for wrong in ("add", "unary_pos"):
            self.rejects(replay.replay, L("3", "4"), [S(0, "$", wrong, [], "3", "4")])
        wrong_ops = [(B("add", L("2"), L("3")), "mul", "5"), (B("sub", L("5"), L("3")), "mod", "2"), (B("mul", L("2"), L("3")), "add", "6")]
        for ir, op, out in wrong_ops:
            self.rejects(replay.replay, ir, [S(0, "$.left", "lit_rat", [], ir["left"]["num"]), S(1, "$.right", "lit_rat", [], ir["right"]["num"]), S(2, "$", op, ["s0", "s1"], out)])
        zero = B("mul", L("5"), L("0"))
        try:
            zero_value = replay.replay(zero, [S(0, "$.left", "lit_rat", [], "5"), S(1, "$.right", "lit_rat", [], "0"), S(2, "$", "mul", ["s0", "s1"], "0")])
        except envelope.Reject:
            self.fail("5 * 0 was rejected")
        self.assertEqual(zero_value, 0)
        child = "import sys\nsys.path.insert(0, %r)\nfrom fractions import Fraction\nfrom stage1_v2_checker import replay\n" % str(HERE)
        child += "try:\n    replay.power(Fraction(2), 100000000)\nexcept replay.Reject:\n    print('REJECTED')\n"
        try:
            run = subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=3)
            self.assertEqual((run.returncode, run.stdout.strip()), (0, "REJECTED"), run.stderr)
        except subprocess.TimeoutExpired:
            self.fail("power(2, 100000000) was not rejected within 3 s")
        for op, arg_op, ins in (("neg", "unary_pos", ["s0"]), ("pos", "unary_neg", ["s0"]), ("neg", "unary_neg", []), ("neg", "unary_neg", ["s1"])):
            self.rejects(replay.replay, U(op, L("4")), [S(0, "$.arg", "lit_rat", [], "4"), S(1, "$", arg_op, ins, "-4" if op == "neg" else "4")])
        self.assertEqual(replay.replay(B("mod", L("7"), L("1")), [S(0, "$.left", "lit_rat", [], "7"), S(1, "$.right", "lit_rat", [], "1"), S(2, "$", "mod", ["s0", "s1"], "0")]), 0)
        self.rejects(replay.replay, B("pow", L("0"), L("0")), [S(0, "$.left", "lit_rat", [], "0"), S(1, "$.right", "lit_rat", [], "0"), S(2, "$", "pow", ["s0", "s1"], "1")])
        self.rejects(replay.replay, B("pow", L("3"), L("65")), [S(0, "$.left", "lit_rat", [], "3"), S(1, "$.right", "lit_rat", [], "65"), S(2, "$", "pow", ["s0", "s1"], str(3 ** 65))])
        half = B("pow", L("65536"), L("63"))
        wide = B("mul", half, half)
        wst = [S(0, "$.left.left", "lit_rat", [], "65536"), S(1, "$.left.right", "lit_rat", [], "63"), S(2, "$.left", "pow", ["s0", "s1"], str(65536 ** 63)),
               S(3, "$.right.left", "lit_rat", [], "65536"), S(4, "$.right.right", "lit_rat", [], "63"), S(5, "$.right", "pow", ["s3", "s4"], str(65536 ** 63)),
               S(6, "$", "mul", ["s2", "s5"], str(65536 ** 126))]
        self.rejects(replay.replay, wide, wst)
        self.assertEqual(replay.replay(B("pow", L("0"), L("1")), [S(0, "$.left", "lit_rat", [], "0"), S(1, "$.right", "lit_rat", [], "1"), S(2, "$", "pow", ["s0", "s1"], "0")]), 0)
        self.rejects(replay.power, literals.Fraction(2), 1024)
        self.rejects(replay.power, literals.Fraction(1, 2), -1024)
        self.assertEqual(replay.power(literals.Fraction(2), 1023), literals.Fraction(2 ** 1023))
        SL, SD = type("SL", (list,), {}), type("SD", (dict,), {})
        self.rejects(replay.replay, add, SL(steps))
        self.rejects(replay.replay, add, [dict(s, inputs=SL(s["inputs"])) for s in steps])
        self.rejects(replay.replay, add, [dict(s, out=SD(s["out"])) for s in steps])
        chain = L("1")
        for _ in range(30):
            chain = B("add", chain, L("1"))
        chain = {"node": "func", "name": "min", "args": [chain, L("1"), L("1")], "span": [0, 1]}
        cst = []
        for path, node in replay.postorder(chain, "$", []):
            cst.append(S(len(cst), path, "lit_rat" if node["node"] == "rat_lit" else "", [], "0"))
        ids = {s["ir_path"]: s["id"] for s in cst}
        nodes = dict((path, node) for path, node in replay.postorder(chain, "$", []))
        vals = {}
        for s in cst:
            node = nodes[s["ir_path"]]
            if node["node"] == "rat_lit":
                s["inputs"], v = [], literals.Fraction(1)
            elif node["node"] == "func":
                s["op"] = "func_min"
                s["inputs"] = [ids[s["ir_path"] + ".args[%d]" % j] for j in range(3)]
                v = min(vals[i] for i in s["inputs"])
            else:
                s["op"] = "add"
                s["inputs"] = [ids[s["ir_path"] + ".left"], ids[s["ir_path"] + ".right"]]
                v = vals[s["inputs"][0]] + vals[s["inputs"][1]]
            vals[s["id"]] = v
            s["out"] = {"type": "rat", "num": str(v.numerator), "den": "1"}
        self.assertEqual(len(cst), 64)
        self.assertEqual(replay.replay(chain, cst), 1)
        big = {"node": "unary", "op": "pos", "arg": chain, "span": [0, 1]}
        bst = [dict(s, ir_path="$.arg" + s["ir_path"][1:]) for s in cst]
        bst.append(S(64, "$", "unary_pos", ["s63"], "1"))
        self.assertEqual(len(replay.postorder(big, "$", [])), 65)
        self.rejects(replay.replay, big, bst)

    def test_19_replay_functions_and_other_kinds(self):
        L = lambda num, den="1": {"node": "rat_lit", "num": num, "den": den, "raw_format": "int", "span": [0, 1]}
        F = lambda name, args: {"node": "func", "name": name, "args": args, "span": [0, 1]}
        S = lambda i, path, op, inputs, num, den="1": {"id": "s%d" % i, "ir_path": path, "op": op, "inputs": inputs, "params": {},
                                                        "out": {"type": "rat", "num": num, "den": den}}
        cases = [(F("sqrt", [L("16")]), "4"), (F("sqrt", [L("9", "4")]), "3/2"), (F("abs", [L("-3")]), "3"), (F("abs", [L("3")]), "3"),
                 (F("min", [L("3"), L("1"), L("2")]), "1"), (F("max", [L("3"), L("1"), L("2")]), "3"), (F("floor", [L("5", "2")]), "2"),
                 (F("floor", [L("-5", "2")]), "-3"), (F("ceil", [L("5", "2")]), "3"), (F("ceil", [L("-5", "2")]), "-2"), (F("ceil", [L("4")]), "4")]
        for ir, want in cases:
            num, _, den = want.partition("/")
            st = [S(j, "$.args[%d]" % j, "lit_rat", [], a["num"], a["den"]) for j, a in enumerate(ir["args"])]
            st.append(S(len(st), "$", "func_" + ir["name"], ["s%d" % j for j in range(len(ir["args"]))], num, den or "1"))
            with self.subTest(name=ir["name"], want=want):
                self.assertEqual(replay.replay(ir, st), literals.Fraction(want))
        sq = F("sqrt", [L("16")])
        base = [S(0, "$.args[0]", "lit_rat", [], "16"), S(1, "$", "func_sqrt", ["s0"], "4")]
        self.assertEqual([p for p, _ in replay.postorder(F("min", [L("3"), L("1")]), "$", [])], ["$.args[0]", "$.args[1]", "$"])
        for st in ([base[0], dict(base[1], op="func_abs")], [base[0], dict(base[1], inputs=[])], [base[0], dict(base[1], op="sqrt")],
                   [base[0], dict(base[1], inputs=["s1"])]):
            self.rejects(replay.replay, sq, st)
        for ir, out in ((F("sqrt", [L("2")]), "1"), (F("sqrt", [L("-4")]), "2"), (F("sqrt", [L("2", "3")]), "1"), (F("foo", [L("2")]), "2")):
            self.rejects(replay.replay, ir, [S(0, "$.args[0]", "lit_rat", [], ir["args"][0]["num"], ir["args"][0]["den"]), S(1, "$", "func_" + ir["name"], ["s0"], out)])
        for kind in ("var_ref", "quantity", "percent_op", "convert"):
            node = {"node": kind, "span": [0, 1], "expr": L("1"), "left": L("1"), "right": L("1")}
            self.rejects(replay.replay, node, [S(0, "$", "lit_rat", [], "1")])
        pct = {"node": "percent_op", "left": L("1"), "right": L("2"), "span": [0, 1]}
        self.assertEqual([p for p, _ in replay.postorder(pct, "$", [])], ["$.left", "$.right", "$"])
        qty = {"node": "quantity", "expr": L("5"), "span": [0, 1]}
        self.assertEqual([p for p, _ in replay.postorder(qty, "$", [])], ["$.expr", "$"])
        with self.assertRaises(KeyError):
            replay.replay({"span": [0, 1]}, [S(0, "$", "lit_rat", [], "1")])
        self.assertEqual(replay.postorder(L("1"), "$", [("keep", None)])[0], ("keep", None))
        self.assertEqual(replay.replay(F("sqrt", [L("0")]), [S(0, "$.args[0]", "lit_rat", [], "0"), S(1, "$", "func_sqrt", ["s0"], "0")]), 0)
        for ir, num, den in ((F("sqrt", [L("9", "8")]), "3", "2"), (F("sqrt", [L("9", "2")]), "3", "1"), (F("sqrt", [L("8", "9")]), "2", "3")):
            self.rejects(replay.replay, ir, [S(0, "$.args[0]", "lit_rat", [], ir["args"][0]["num"], ir["args"][0]["den"]), S(1, "$", "func_sqrt", ["s0"], num, den)])

    def shown(self, call, *args):
        target, lines = fmt.has_decimal.__code__.co_filename, [0]
        def trace(frame, event, arg):
            if event == "line" and frame.f_code.co_filename == target:
                lines[0] += 1
                if lines[0] > 5000:
                    raise RuntimeError("format.py ran over 5000 lines")
            return trace
        sys.settrace(trace)
        try:
            return call(*args)
        except Exception as err:
            self.fail("raised %s" % type(err).__name__)
        finally:
            sys.settrace(None)

    def test_20_format_decimal_detection(self):
        L = lambda raw: {"node": "rat_lit", "num": "1", "den": "2", "raw_format": raw, "span": [0, 1]}
        B = lambda left, right: {"node": "binary", "op": "add", "left": left, "right": right, "span": [0, 1]}
        for raw, want in (("dec", True), ("pct", True), ("int", False), ("sci", False), ("frac", False), ("Dec", False), (None, False)):
            with self.subTest(raw=raw):
                self.assertIs(self.shown(fmt.has_decimal, L(raw)), want)
        nested = [B(L("int"), {"node": "unary", "op": "neg", "arg": L("dec"), "span": [0, 1]}),
                  {"node": "func", "name": "min", "args": [L("int"), [L("sci"), L("pct")]], "span": [0, 1]},
                  [L("int"), {"deep": {"deeper": [L("dec")]}}], {"node": "rat_lit", "raw_format": "dec"}]
        for node in nested:
            self.assertIs(self.shown(fmt.has_decimal, node), True)
        plain = [B(L("int"), L("frac")), [L("sci"), {"node": "binary", "raw_format": "dec", "left": L("int")}], {}, [], (), "dec", 5, None,
                 {"node": "rat_lit", "num": "dec"}, {"args": ({"raw_format": "pct", "node": "int"},)}, (L("pct"),)]
        for node in plain:
            self.assertIs(self.shown(fmt.has_decimal, node), False)
        self.assertIs(self.shown(fmt.has_decimal, type("LD", (dict,), {})(L("dec"))), False)
        self.assertIs(self.shown(fmt.has_decimal, type("LL", (list,), {})([L("pct")])), False)

    def test_21_format_rational_text(self):
        F = literals.Fraction
        cases = [("7", True, "7"), ("7", False, "7"), ("-7", True, "-7"), ("0", True, "0"), ("-7", False, "-7"),
                 ("1/2", True, "0.5"), ("1/2", False, "1/2"), ("-1/2", True, "-0.5"), ("-1/2", False, "-1/2"),
                 ("1/8", True, "0.125"), ("5/4", True, "1.25"), ("-5/4", True, "-1.25"), ("3/2", True, "1.5"),
                 ("1/5", True, "0.2"), ("2/5", True, "0.4"), ("6/5", True, "1.2"), ("4/25", True, "0.16"), ("-2/5", True, "-0.4"),
                 ("1/40", True, "0.025"), ("3/40", True, "0.075"), ("1/3", True, "1/3"), ("-1/3", True, "-1/3"), ("1/6", True, "1/6"),
                 ("1/7", True, "1/7"), ("2/15", True, "2/15"), ("7/20", False, "7/20"), ("1/3", False, "1/3"),
                 ("1/1024", True, "0.0009765625"), ("1/125", True, "0.008"), ("123/8", True, "15.375"),
                 ("1/16777216", True, "0.000000059604644775390625"), ("1/33554432", True, "1/33554432"),
                 ("-1/16777216", True, "-0.000000059604644775390625"), ("1/59604644775390625", True, "0.000000000000000016777216"),
                 ("1/298023223876953125", True, "1/298023223876953125"), ("1/1000000000000000000000000", True, "0.000000000000000000000001"),
                 ("1/10000000000000000000000000", True, "1/10000000000000000000000000"), ("3/1073741824", True, "3/1073741824")]
        for text, prefer, want in cases:
            with self.subTest(value=text, prefer=prefer):
                self.assertEqual(self.shown(fmt.format_rational, F(text), prefer), want)
        for prefer, want in ((1, "0.5"), (0, "1/2"), (None, "1/2"), ("yes", "0.5")):
            self.assertEqual(self.shown(fmt.format_rational, F(1, 2), prefer), want)

    def verdict(self, question, certificate, answer):
        space, lines = verify_certificate.__globals__, [0]
        inner = space.get("format_rational")

        def count(frame, event, arg):
            if event == "line":
                lines[0] += 1
                if lines[0] > 5000:
                    raise RuntimeError("format.py ran over 5000 lines")
            return count

        def bounded(*args):
            before = sys.gettrace()
            sys.settrace(count)
            try:
                return inner(*args)
            finally:
                sys.settrace(before)

        space["format_rational"] = bounded
        try:
            result = verify_certificate(question, certificate, answer)
        except Exception as err:
            self.fail("verify_certificate raised %s" % type(err).__name__)
        finally:
            space["format_rational"] = inner
        if lines[0] > 5000:
            self.fail("format.py ran over 5000 lines")
        self.assertIs(type(result), bool)
        return result

    def accepts(self, certificate):
        self.assertIs(self.verdict(certificate["question"], certificate, certificate["answer"]), True, certificate["question"])

    def declines(self, certificate):
        self.assertIs(self.verdict(certificate["question"], certificate, certificate["answer"]), False, certificate["question"])

    def test_22_scalar_certificates_accepted(self):
        half = lit("1/2", 0, 3, "dec")
        cases = [
            (Q, binary("add", lit("2", 8, 9), lit("3", 12, 13)), ["2", "3", "5"], "5", False),
            ("7", lit("7", 0, 1), ["7"], "7", False),
            ("0.5", half, ["1/2"], "0.5", True),
            ("25%", lit("1/4", 0, 3, "pct"), ["1/4"], "0.25", True),
            ("1e3", lit("1000", 0, 3, "sci"), ["1000"], "1000", False),
            ("1 / 4", binary("div", lit("1", 0, 1), lit("4", 4, 5)), ["1", "4", "1/4"], "1/4", False),
            ("-0.5", unary("neg", lit("1/2", 1, 4, "dec"), 0), ["1/2", "-1/2"], "-0.5", True),
            ("-1 / 3", binary("div", unary("neg", lit("1", 1, 2), 0), lit("3", 5, 6)), ["1", "-1", "3", "-1/3"], "-1/3", False),
            ("+5", unary("pos", lit("5", 1, 2), 0), ["5", "5"], "5", False),
            ("2 - 5", binary("sub", lit("2", 0, 1), lit("5", 4, 5)), ["2", "5", "-3"], "-3", False),
            ("3 * 4", binary("mul", lit("3", 0, 1), lit("4", 4, 5)), ["3", "4", "12"], "12", False),
            ("2 ^ 10", binary("pow", lit("2", 0, 1), lit("10", 4, 6)), ["2", "10", "1024"], "1024", False),
            ("10 % 3", binary("mod", lit("10", 0, 2), lit("3", 5, 6)), ["10", "3", "1"], "1", False),
            ("sqrt(16)", func("sqrt", [lit("16", 5, 7)], 0, 8), ["16", "4"], "4", False),
            ("max(1, 2)", func("max", [lit("1", 4, 5), lit("2", 7, 8)], 0, 9), ["1", "2", "2"], "2", False),
            ("What is 2 + 3 * 4?", binary("add", lit("2", 8, 9), binary("mul", lit("3", 12, 13), lit("4", 16, 17))),
             ["2", "3", "4", "12", "14"], "14", False),
            ("(2 + 3) * -4", binary("mul", binary("add", lit("2", 1, 2), lit("3", 5, 6)), unary("neg", lit("4", 11, 12), 10)),
             ["2", "3", "5", "4", "-4", "-20"], "-20", False),
            ("1.5 / 3", binary("div", lit("3/2", 0, 3, "dec"), lit("3", 6, 7)), ["3/2", "3", "1/2"], "0.5", True),
            ("0.5 / 3", binary("div", half, lit("3", 6, 7)), ["1/2", "3", "1/6"], "1/6", True),
            ("3 squared", binary("pow", lit("3", 0, 1), lit("2", 2, 9)), ["3", "2", "9"], "9", False),
        ]
        for question, ir, outs, answer, decimal in cases:
            with self.subTest(question=question):
                self.accepts(scalar(question, ir, outs, answer, decimal))
        for lead in ("What is", "What's", "How much is", "Calculate", "Compute", "Evaluate"):
            start = len(lead) + 1
            with self.subTest(lead=lead):
                self.accepts(scalar(lead + " 4.", lit("4", start, start + 1), ["4"], "4"))
        self.accepts(scalar("What is 5 -3", binary("sub", lit("5", 8, 9), lit("3", 11, 12)), ["5", "3", "2"], "2"))
        given = five()
        self.accepts(given)
        self.assertEqual(given, five())

    def test_23_scalar_rejections_fail_closed(self):
        for key, value in (("schema_version", "stage1_v2.cert.v0"), ("provenance", "model"), ("verifier_required", 1),
                           ("question_sha256", "0" * 64), ("answer", "6"), ("extra", 1)):
            with self.subTest(key=key):
                self.assertIs(self.verdict(Q, five(**{key: value}), "5"), False)
        for kind in ("unit_convert", "percent", "let_program", "date_diff", "date_offset", "weekday", "Arithmetic", None):
            with self.subTest(kind=kind):
                self.declines(five(query_kind=kind))
        self.declines(scalar("2", lit("3", 0, 1), ["3"], "3"))
        self.declines(scalar("3/4", lit("3/4", 0, 3, "frac"), ["3/4"], "3/4"))
        self.declines(scalar("(2", lit("2", 1, 2), ["2"], "2"))
        self.declines(scalar("Please 2", lit("2", 7, 8), ["2"], "2"))
        self.declines(scalar("2.", lit("2", 0, 1), ["2"], "2"))
        self.declines(scalar("2 + 3 please", binary("add", lit("2", 0, 1), lit("3", 4, 5)), ["2", "3", "5"], "5"))
        self.declines(scalar("2 - 3", binary("add", lit("2", 0, 1), lit("3", 4, 5)), ["2", "3", "5"], "5"))
        self.declines(scalar("2 + 3 * 4", binary("mul", binary("add", lit("2", 0, 1), lit("3", 4, 5)), lit("4", 8, 9)),
                             ["2", "3", "5", "4", "20"], "20"))
        self.declines(scalar("1 / 0", binary("div", lit("1", 0, 1), lit("0", 4, 5)), ["1", "0", "0"], "0"))
        self.declines(scalar("sqrt(2)", func("sqrt", [lit("2", 5, 6)], 0, 7), ["2", "1"], "1"))
        self.declines(five(steps=five()["steps"][:2]))
        self.declines(scalar(Q, five()["ir"], ["2", "3", "6"], "5", result=rat("5")))
        for result in (rat("6"), rat("5/2"), dict(rat("5"), type="int"), dict(rat("5"), den=1), {}, None, ["5"]):
            with self.subTest(result=result):
                self.declines(five(result=result))
        spec = five()["format_spec"]
        for key, value in (("style", "decimal"), ("prefer_decimal", True), ("prefer_decimal", 0), ("force_decimal", True),
                           ("force_decimal", 0), ("unit_display", "m"), ("rounding_mode", "half_up"), ("rounding_places", 2),
                           ("extra", None)):
            with self.subTest(key=key, value=value):
                self.declines(five(format_spec=dict(spec, **{key: value})))
        for key in spec:
            self.declines(five(format_spec={k: v for k, v in spec.items() if k != key}))
        for bad in (None, [], "bare_number", {}, 0, False):
            with self.subTest(spec=bad):
                self.declines(five(format_spec=bad))
        self.declines(scalar("0.5", lit("1/2", 0, 3, "dec"), ["1/2"], "1/2", False))
        self.declines(scalar("1 / 2", binary("div", lit("1", 0, 1), lit("2", 4, 5)), ["1", "2", "1/2"], "0.5", True))
        for answer in ("6", "4", "5.0", "05", " 5", "5 ", "+5", "5/1", "50"):
            with self.subTest(answer=answer):
                self.declines(five(answer=answer))
        self.declines(scalar("0.5", lit("1/2", 0, 3, "dec"), ["1/2"], "1/2", True))

    def test_24_scalar_depth_hostile_inputs_and_errors(self):
        for depth, want in ((32, True), (33, False)):
            count = depth - 1
            question = "+(" * count + "1" + ")" * count
            node = lit("1", 2 * count, 2 * count + 1)
            for level in range(count):
                node = unary("pos", node, 2 * (count - 1 - level))
            with self.subTest(depth=depth):
                self.assertIs(self.verdict(question, scalar(question, node, ["1"] * depth, "1"), "1"), want)
        sub_str, sub_dict = type("SubStr", (str,), {}), type("SubDict", (dict,), {})
        hostile = [(None, five(), "5"), (5, five(), "5"), (Q.encode(), five(), "5"), (sub_str(Q), five(), "5"),
                   (Q, None, "5"), (Q, [five()], "5"), (Q, sub_dict(five()), "5"), (Q, {}, "5"),
                   (Q, five(), None), (Q, five(), 5), (Q, five(), b"5"), (Q, five(), sub_str("5")),
                   (Q, five(ir=None), "5"), (Q, five(ir=[]), "5"), (Q, five(steps=None), "5"), (Q, five(ir={"span": [8, 13]}), "5")]
        for args in hostile:
            with self.subTest(args=repr(args)[:60]):
                self.assertIs(self.verdict(*args), False)
        space = verify_certificate.__globals__
        for name in ("Proof", "span_of", "frame", "check_node", "coverage_complete", "replay_steps", "rat_out", "same",
                     "has_decimal", "format_rational"):
            for error in (envelope.Reject, RuntimeError, RecursionError, MemoryError):
                def boom(*args, error=error):
                    raise error
                self.assertIn(name, space)
                saved = space[name]
                space[name] = boom
                try:
                    result = self.verdict(Q, five(), "5")
                finally:
                    space[name] = saved
                with self.subTest(name=name, error=error.__name__):
                    self.assertIs(result, False)
        self.accepts(five())

    def test_10_public_entry_fails_closed(self):
        given, rejected = cert(), cert()
        for args in ((Q, given, "5"), (Q, rejected, "6"), (None, None, None), (Q, [], "5"), ("", {}, "")):
            self.assertIs(self.verdict(*args), False)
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
            'from stage1_v2_checker import align, coverage, format as fmt, literals, replay',
            'LP = coverage.Proof("what is 2 -3")\nLP.lopsided_allowed = True',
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
            '             lambda: literals.literal_value("5", "hex"), lambda: literals.literal_matches("9" * 318 + "/1", "frac", {"type": "rat", "num": "1", "den": "1"}),',
            '             lambda: coverage.grouped(coverage.Proof("(2 + 3)"), 1, 6), lambda: coverage.grouped(coverage.Proof("((2 + 3))"), 2, 7),',
            '             lambda: coverage.grouped(coverage.Proof("abs(2 + 3)"), 4, 9), lambda: coverage.grouped(coverage.Proof("(2 + 3 + 4)"), 1, 6),',
            '             lambda: coverage.grouped(coverage.Proof("(1"), 0, 1), lambda: coverage.operator_gap(coverage.Proof("2 + 3"), 1, 4),',
            '             lambda: coverage.operator_gap(coverage.Proof("(2) + (3)"), 2, 7), lambda: coverage.operator_gap(coverage.Proof("2 3"), 1, 1), lambda: coverage.grouped(coverage.Proof(""), 0, 0),',
            '             lambda: coverage.Proof(")"), lambda: coverage.Proof(None), lambda: coverage.Proof("(1 + (2))").mark(1, 2),',
            '             lambda: coverage.Proof("abcdef").mark(3, 3), lambda: coverage.Proof("a  b").left(3), lambda: coverage.Proof("a  b").right(1),',
            '             lambda: coverage.normal_words("  A \u00f7 b "), lambda: coverage.normal_words(None),',
            '             lambda: coverage.span_of({"span": [1, 2]}), lambda: coverage.span_of({"span": [True, 2]}),',
            '             lambda: coverage.surface_ok(coverage.Proof("2 x 3"), "mul", "x", 2, 3),',
            '             lambda: coverage.surface_ok(coverage.Proof("2x3"), "mul", "x", 1, 2),',
            '             lambda: coverage.surface_ok(coverage.Proof("2 \u2212 3"), "sub", "\u2212", 2, 3),',
            '             lambda: coverage.surface_ok(coverage.Proof("2 - 3"), "sub", "-", 2, 3),',
            '             lambda: coverage.surface_ok(coverage.Proof("2 + 3"), "sub", "+", 2, 3),',
            '             lambda: coverage.surface_ok(LP, "sub", "-", 10, 11), lambda: coverage.surface_ok(LP, "sub", "-", 10, 11),',
            '             lambda: coverage.precedence_ok("add", "left", {"node": "rat_lit"}, False),',
            '             lambda: coverage.precedence_ok("add", "left", {"node": "unary"}, False),',
            '             lambda: coverage.precedence_ok("pow", "left", {"node": "unary"}, False),',
            '             lambda: coverage.precedence_ok("pow", "left", {"node": "binary", "op": "pow"}, False),',
            '             lambda: coverage.precedence_ok("pow", "right", {"node": "binary", "op": "pow"}, False),',
            '             lambda: coverage.precedence_ok("mul", "left", {"node": "binary", "op": "mul"}, False),',
            '             lambda: coverage.precedence_ok("add", "right", {"node": "binary", "op": "add"}, False),',
            '             lambda: coverage.precedence_ok("add", "left", {"node": "binary", "op": "mul"}, False),',
            '             lambda: coverage.precedence_ok("add", "left", {"node": "other"}, False),',
            '             lambda: coverage.precedence_ok("add", "left", None, True), lambda: coverage.precedence_ok("neg", "left", None, False)):',

            '    try:',
            '        call()',
            '    except Exception:',
            '        pass',
            'L = lambda num, a, b: {"node": "rat_lit", "num": num, "den": "1", "raw_format": "int", "span": [a, b]}\nB = lambda op, left, right, a, b: {"node": "binary", "op": op, "left": left, "right": right, "span": [a, b]}',
            'U = lambda op, arg, a, b: {"node": "unary", "op": op, "arg": arg, "span": [a, b]}\nF = lambda name, args, a, b: {"node": "func", "name": name, "args": args, "span": [a, b]}\ndef aligned(q, ir, depth=1):',
            '    proof = coverage.Proof(q)\n    start, end = coverage.span_of(ir)\n    align.frame(proof, start, end, align.CALC_LEADS, True)\n    align.check_node(proof, ir, depth)\n    align.coverage_complete(proof)',
            'for q, ir in (("What is 2 + 3 * 4?", B("add", L("2", 8, 9), B("mul", L("3", 12, 13), L("4", 16, 17), 12, 17), 8, 17)),',
            '              ("(2 + 3) * -4", B("mul", B("add", L("2", 1, 2), L("3", 5, 6), 1, 6), U("neg", L("4", 11, 12), 10, 12), 1, 12)),',
            '              ("What is 3 squared?", B("pow", L("3", 8, 9), L("2", 10, 17), 8, 17)), ("What is 2 cubed?", B("pow", L("2", 8, 9), L("3", 10, 15), 8, 15)),',
            '              ("What is -2 ^ 2?", U("neg", B("pow", L("2", 9, 10), L("2", 13, 14), 9, 14), 8, 14)), ("+5", U("pos", L("5", 1, 2), 0, 2)),',
            '              ("-(2 + 3)", U("neg", B("add", L("2", 2, 3), L("3", 6, 7), 2, 7), 0, 7)), ("Calculate 5 - -3", B("sub", L("5", 10, 11), U("neg", L("3", 15, 16), 14, 16), 10, 16)),',
            '              ("sqrt(16) + abs(-3)", B("add", F("sqrt", [L("16", 5, 7)], 0, 8), F("abs", [U("neg", L("3", 16, 17), 15, 17)], 11, 18), 0, 18)),',
            '              ("min(3, 1, 2) * 2", B("mul", F("min", [L("3", 4, 5), L("1", 7, 8), L("2", 10, 11)], 0, 12), L("2", 15, 16), 0, 16)),',
            '              ("floor(2.5) + ceil(2.5)", B("add", F("floor", [dict(L("5", 6, 9), den="2", raw_format="dec")], 0, 10), F("ceil", [dict(L("5", 18, 21), den="2", raw_format="dec")], 13, 22), 0, 22)),',
            '              ("ABS( (2) )", F("abs", [L("2", 6, 7)], 0, 10)), ("(2)", L("2", 1, 2)), ("2.", L("2", 0, 1)), ("x", {"node": "var_ref", "span": [0, 1]}),',
            '              ("x", {"node": "quantity", "span": [0, 1]}), ("2 + 4", B("add", L("2", 0, 1), L("3", 4, 5), 0, 5)), ("abs(2", F("abs", [L("2", 4, 5)], 0, 5)),',
            '              ("min(3)", F("min", [L("3", 4, 5)], 0, 6)), ("-4+1", U("neg", B("add", L("4", 1, 2), L("1", 3, 4), 1, 4), 0, 4)), ("please 2", L("2", 7, 8))):\n    try:\n        aligned(q, ir)\n    except Exception:\n        pass',
            'align.frame(coverage.Proof("2."), 0, 1, align.CALC_LEADS, False)',
            'RS = lambda i, path, op, inputs, num: {"id": "s%d" % i, "ir_path": path, "op": op, "inputs": inputs, "params": {}, "out": {"type": "rat", "num": num, "den": "1"}}',
            'RL = lambda num: {"node": "rat_lit", "num": num, "den": "1", "raw_format": "int", "span": [0, 1]}\nRB = lambda op, a, b: {"node": "binary", "op": op, "left": RL(a), "right": RL(b), "span": [0, 1]}',
            'for ir, op, val in ((RB("add", "2", "3"), "add", "5"), (RB("sub", "2", "3"), "sub", "-1"), (RB("mul", "2", "3"), "mul", "6"), (RB("div", "3", "2"), "div", "1"),',
            '                   (RB("mod", "7", "3"), "mod", "1"), (RB("pow", "2", "3"), "pow", "8"), (RB("div", "1", "0"), "div", "0"),',
            '                   ({"node": "unary", "op": "neg", "arg": RL("4"), "span": [0, 1]}, "neg", "-4"),',
            '                   ({"node": "func", "name": "sqrt", "args": [RL("9")], "span": [0, 1]}, "sqrt", "3"),',
            '                   ({"node": "func", "name": "floor", "args": [RL("9")], "span": [0, 1]}, "floor", "9"),',
            '                   ({"node": "func", "name": "ceil", "args": [RL("9")], "span": [0, 1]}, "ceil", "9"),',
            '                   ({"node": "func", "name": "min", "args": [RL("9"), RL("2")], "span": [0, 1]}, "min", "2"),',
            '                   ({"node": "func", "name": "max", "args": [RL("9"), RL("2")], "span": [0, 1]}, "max", "9"),',
            '                   ({"node": "func", "name": "abs", "args": [RL("9")], "span": [0, 1]}, "abs", "9"), ({"node": "quantity", "expr": RL("1"), "span": [0, 1]}, "q", "1")):',
            '    try:\n        if ir["node"] == "binary":\n'
            '            replay.replay(ir, [RS(0, "$.left", "lit_rat", [], ir["left"]["num"]), RS(1, "$.right", "lit_rat", [], ir["right"]["num"]), RS(2, "$", op, ["s0", "s1"], val)])\n'
            '        elif ir["node"] == "unary":\n            replay.replay(ir, [RS(0, "$.arg", "lit_rat", [], "4"), RS(1, "$", "unary_neg", ["s0"], val)])\n'
            '        else:\n'
            '            replay.replay(ir, [RS(j, "$.args[%d]" % j, "lit_rat", [], a["num"]) for j, a in enumerate(ir.get("args", [RL("1")]))] + [RS(len(ir.get("args", [1])), "$", "func_" + '
            'ir.get("name", "q"), ["s%d" % j for j in range(len(ir.get("args", [1])))], val)])\n'
            '    except Exception:\n        pass\nreplay.power(literals.Fraction(2), 3)',
            'FMT_FILE, FMT_N = fmt.has_decimal.__code__.co_filename, [0]\n' 'def fmt_trace(frame, event, arg):\n' '    if event == "line" and frame.f_code.co_filename == FMT_FILE:\n' '        FMT_N[0] += 1\n' '        if FMT_N[0] > 5000:\n' '            raise RuntimeError("format.py ran over 5000 lines")\n' '    return fmt_trace\n' 'FMT_N[0] = 0\n' 'sys.settrace(fmt_trace)',
            'for node in ({"node": "rat_lit", "raw_format": "dec"}, [{"node": "rat_lit", "raw_format": "pct"}], {"a": {"b": [{"raw_format": "dec", "node": "rat_lit"}]}}, "dec", 5, None):\n    try:\n        fmt.has_decimal(node)\n    except Exception:\n        sys.settrace(fmt_trace)\nFMT_N[0] = 0\nsys.settrace(fmt_trace)',
            'for v, p in ((literals.Fraction(1, 2), True), (literals.Fraction(-5, 4), True), (literals.Fraction(2, 5), True), (literals.Fraction(1, 3), True),\n' '             (literals.Fraction(1, 2), False), (literals.Fraction(7), True), (literals.Fraction(1, 2 ** 24), True), (literals.Fraction(1, 5 ** 25), True)):\n' '    try:\n' '        fmt.format_rational(v, p)\n' '    except Exception:\n' '        sys.settrace(fmt_trace)\nsys.settrace(None)',
            "GOOD = " + repr(scalar("0.5", lit("1/2", 0, 3, "dec"), ["1/2"], "0.5", True)),
            'FMT_N[0] = 0\nsys.settrace(fmt_trace)\ntry:\n    c.verify_certificate("0.5", GOOD, "0.5")\nexcept Exception:\n    pass\nsys.settrace(None)',
            'try:\n    BAD = c.verify_certificate("What is 2 + 3?", {}, "5")\nexcept Exception:\n    BAD = None\nassert BAD is False',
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
