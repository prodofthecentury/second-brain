"""PR-1a-2 + PR-1a-3 + PR-1b-2 + PR-1c-2 + PR-1d-2 mutant runner: envelope, isolation, literal, coverage,
alignment and replay killer mutants M01-M07, M09, M11-M123.

Read-only on the source tree: the checker package and its tests are copied into a fresh
temporary directory for the baseline and for every mutant. A mutant counts as KILLED only if
its old_exact text occurs exactly once, new_exact differs, the mutated file still parses,
the test run exits non-zero, the output has no SyntaxError, IndentationError or TabError, and stderr has a
unittest FAIL or ERROR header line for the mutant's own expected test method.
"""
import argparse
import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE = "stage1_v2_checker"
TESTS = "stage1_v2_checker_tests.py"
IDS = ("M01", "M02", "M03", "M04", "M05", "M06", "M07", "M09", "M11",
       "M12", "M13", "M14", "M15", "M16", "M17", "M18", "M19", "M20", "M21", "M22", "M23", "M24",
       "M25", "M26", "M27",
       "M28", "M29", "M30", "M31", "M32", "M33", "M34", "M35",
       "M36", "M37", "M38", "M39", "M40", "M41", "M42", "M43",
       "M44", "M45", "M46", "M47", "M48", "M49", "M50", "M51",
       "M52", "M53", "M54", "M55",
       "M56", "M57", "M58", "M59", "M60", "M61", "M62", "M63", "M64",
       "M65", "M66", "M67", "M68", "M69", "M70", "M71", "M72", "M73",
       "M74", "M75", "M76", "M77", "M78", "M79", "M80", "M81", "M82",
       "M83", "M84", "M85", "M86", "M87", "M88", "M89",
       "M90", "M91", "M92", "M93", "M94", "M95", "M96", "M97", "M98", "M99",
       "M100", "M101", "M102", "M103", "M104", "M105", "M106", "M107", "M108", "M109",
       "M110", "M111", "M112", "M113", "M114", "M115", "M116", "M117", "M118", "M119",
       "M120", "M121", "M122", "M123")
T02, T03, T04 = "test_02_envelope_types_and_keys", "test_03_schema_provenance_flag", "test_04_question_hash_answer_binding"
T05, T06, T07 = "test_05_hostile_containers_and_caps", "test_06_question_hygiene", "test_07_span_bounds_and_non_space_edges"
T08, T09 = "test_08_literal_values", "test_09_canonical_rationals_and_strict_compare"
T10, T11, T12 = "test_10_public_entry_fails_closed", "test_11_ast_import_isolation", "test_12_subprocess_meta_path_isolation"
T14, T15 = "test_14_coverage_parentheses_and_grouping", "test_15_operator_gaps_surfaces_and_precedence"
T16 = "test_16_alignment_literals_unary_binary_and_frames"
T17 = "test_17_alignment_functions_and_limits"
T18 = "test_18_replay_postorder_steps_and_binary_ops"
T19 = "test_19_replay_functions_and_other_kinds"

MUTANTS = (
    ("M01", "envelope.py", "digest == sha256(encoded).hexdigest() and ", "", T04),
    ("M02", "envelope.py", ' and certificate["question"] == question', "", T04),
    ("M03", "envelope.py", ' and certificate["answer"] == answer', "", T04),
    ("M04", "envelope.py", 'certificate["schema_version"] == SCHEMA_VERSION and ', "", T03),
    ("M05", "envelope.py", ' and certificate["provenance"] == PROVENANCE', "", T03),
    ("M06", "envelope.py", 'certificate["verifier_required"] is True', 'bool(certificate["verifier_required"])', T03),
    ("M07", "envelope.py", "certificate.keys() == CERT_KEYS", "True", T02),
    ("M09", "envelope.py", "        else:\n            raise Reject\n        require(nodes",
     "        else:\n            pass\n        require(nodes", T05),
    ("M11", "envelope.py", "require(depth <= 40)", "require(True)", T05),
    ("M12", "envelope.py", "require(nodes <= 4096 and estimate <= 65536)", "require(True)", T05),
    ("M13", "envelope.py", "require(abs(value) <= 10 ** 9)", "require(True)", T05),
    ("M14", "envelope.py", "require(char not in BAD_ASCII if code <= 0x7E else char in SYMBOL_MAP)", "require(True)", T06),
    ("M15", "envelope.py", 'require(question[start] != " " and question[end - 1] != " ")', "require(True)", T07),
    ("M16", "envelope.py", "type(start) is int and type(end) is int", "isinstance(start, int) and isinstance(end, int)", T07),
    ("M17", "envelope.py", "require(0 <= start < end <= len(question))", "require(0 <= start and end <= len(question))", T07),
    ("M18", "literals.py", 'require(canonical_int(numerator, True) and canonical_int(denominator, False) and denominator != "0")',
     'require(denominator != "0")', T09),
    ("M19", "literals.py", "gcd(abs(top), bottom) == 1 and ", "", T09),
    ("M20", "literals.py", " and max(abs(top).bit_length(), bottom.bit_length()) <= 1024", "", T09),
    ("M21", "literals.py", "if type(left) is not type(right):", "if False:", T09),
    ("M22", "literals.py", '(len(text) == 1 or text[0] != "0")', "True", T08),
    ("M23", "literals.py", " or int(exponent) > 64", "", T08),
    ("M24", "literals.py", " or int(b) == 0", "", T08),
    ("M25", "__init__.py", "\n    return False\n", "\n    return True\n", T10),
    ("M26", "envelope.py", "from hashlib import sha256\n", "from hashlib import sha256\nimport json\n", T11),
    ("M27", "envelope.py", "def envelope_ok(question, certificate, answer, kinds):\n",
     'def envelope_ok(question, certificate, answer, kinds):\n    __import__("json")\n', T12),
    ("M28", "coverage.py", "                require(len(stack) > 0)\n", "                pass\n", T14),
    ("M29", "coverage.py", "        require(not any(self.cover[start:end]))\n", "", T14),
    ("M30", "coverage.py", "        if question[word_start:word_end].lower() in FUNCTIONS:", "        if False:", T14),
    ("M31", "coverage.py", '    while tail > index and question[tail - 1] == "(":', "    while False:", T15),
    ("M32", "coverage.py", "    require(surface in OP_SURFACES[op])\n", "", T15),
    ("M33", "coverage.py", '        require(spaced and text.strip(" ") in ("x", "X"))', '        require(text.strip(" ") in ("x", "X"))', T15),
    ("M34", "coverage.py", "            require(proof.lopsided_allowed and proof.lopsided_used == 0)", "            require(proof.lopsided_allowed)", T15),
    ("M35", "coverage.py", '        require(not (parent_op == "pow" and side == "left"))', "        require(True)", T15),
    ("M36", "coverage.py", "require(type(start) is int and type(end) is int and 0 <= start < end <= len(self.question))",
     "require(0 <= start < end <= len(self.question))", T14),
    ("M37", "coverage.py", "        require(not stack)\n", "", T14),
    ("M38", "coverage.py", '(question[word_start - 1].isalpha() or question[word_start - 1] == "_")', '(question[word_start - 1] == "_")', T14),
    ("M39", "coverage.py", 'if left == 0 or question[left - 1] != "(":', 'if left == 0 or question[left - 1] == "(":', T14),
    ("M40", "coverage.py", 'if any(char not in " )" for char in middle):', "if False:", T14),
    ("M41", "coverage.py", 'while index < end and question[index] == ")":', "while False:", T15),
    ("M42", "coverage.py", "return question[index:tail], index, tail", "return question[index:tail], start, end", T15),
    ("M43", "coverage.py", '        require(op_start > 0 and question[op_start - 1] == " ")', "        require(op_start > 0)", T15),
    ("M44", "coverage.py", 'require(child_prec > parent_prec or (child_prec == parent_prec and parent_op == "pow"))',
     "require(child_prec >= parent_prec)", T15),
    ("M45", "coverage.py", 'require(child_prec > parent_prec or (child_prec == parent_prec and parent_op != "pow"))',
     "require(child_prec >= parent_prec)", T15),
    ("M46", "coverage.py", 'require(kind == "binary" and type(child.get("op")) is str and child.get("op") in PRECEDENCE)',
     'require(kind == "binary")', T15),
    ("M47", "coverage.py", 'return " ".join(mapped.lower().split())', 'return mapped.lower().strip()', T14),
    ("M48", "coverage.py", "type(span[0]) is int and type(span[1]) is int", "isinstance(span[0], int) and isinstance(span[1], int)", T14),
    ("M49", "coverage.py", "def operator_gap(proof, start, end):\n    question = proof.question\n",
     'def operator_gap(proof, start, end):\n    __import__("json")\n    question = proof.question\n', T12),
    ("M50", "coverage.py", '(question[word_start - 1].isalpha() or question[word_start - 1] == "_")', "(question[word_start - 1].isalpha())", T14),
    ("M51", "coverage.py", "0 <= start < end <= len(self.question)", "start < end <= len(self.question)", T14),
    ("M52", "coverage.py", 'require(spaced and text.strip(" ") in ("x", "X"))', "require(spaced)", T15),
    ("M53", "coverage.py", "type(span) is list and len(span) == 2", "isinstance(span, list) and len(span) == 2", T14),
    ("M54", "coverage.py", '"add": 1, "sub": 1, "mul": 2', '"add": 1, "sub": 2, "mul": 2', T15),
    ("M55", "coverage.py", "while index > 0 and self.question[index - 1]", "while index > 1 and self.question[index - 1]", T14),
    ('M56', "align.py", 'require(depth <= 32 and proof.nodes <= 128 and type(node) is dict)',
     'require(depth <= 33 and proof.nodes <= 128 and type(node) is dict)', T16),
    ('M57', "align.py", 'proof.nodes <= 128 and',
     'proof.nodes <= 129 and', T17),
    ('M58', "align.py", '    proof.nodes += 1\n    require(depth',
     '    require(depth', T16),
    ('M59', "align.py", 'require(node.keys() == {"node", "num", "den", "raw_format", "span"})',
     'require(True)', T16),
    ('M60', "align.py", 'require(literal_value(question[start:end], raw_format) == parse_rational(node["num"], node["den"]))',
     'require(True)', T16),
    ('M61', "align.py", 'require(node.keys() == {"node", "op", "arg", "span"} and node["op"] in ("neg", "pos"))',
     'require(node["op"] in ("neg", "pos"))', T16),
    ('M62', "align.py", 'require(question[start] in ("-", "\\u2212") if node["op"] == "neg" else question[start] == "+")',
     'require(True)', T16),
    ('M63', "align.py", 'else question[start] == "+")',
     'else True)', T16),
    ('M64', "align.py", 'require(start < arg_start and arg_end == end)',
     'require(start < arg_start)', T16),
    ('M65', "align.py", 'require(is_grouped or power_arg or arg.get("node") in ("rat_lit", "func", "quantity", "var_ref"))',
     'require(True)', T16),
    ('M66', "align.py", 'require(node.keys() == {"node", "name", "args", "span"})',
     'require(True)', T17),
    ('M67', "align.py", 'require(type(name) is str and',
     'require(isinstance(name, str) and', T17),
    ('M68', "align.py", 'and type(args) is list)',
     'and isinstance(args, list))', T17),
    ('M69', "align.py", '2 <= len(args) <= 16 if',
     '1 <= len(args) <= 16 if', T17),
    ('M70', "align.py", '2 <= len(args) <= 16 if',
     '2 <= len(args) <= 17 if', T17),
    ('M71', "align.py", 'else len(args) == 1)',
     'else len(args) >= 1)', T17),
    ('M72', "align.py", 'require(index < end - 1 and question[index] == ",")',
     'require(True)', T17),
    ('M73', "align.py", 'require(kind == "binary" and node.keys() == {"node", "op", "left", "right", "span"})',
     'require(node.keys() == {"node", "op", "left", "right", "span"})', T17),
    ('M74', "align.py", 'require(start == left_start and end == right_end and left_end < right_start)',
     'require(end == right_end and left_end < right_start)', T17),
    ('M75', "align.py", 'require(start == left_start and end == right_end and left_end < right_start)',
     'require(left_end < right_start)', T17),
    ('M76', "align.py", 'require(right.get("node") == "rat_lit" and right.get("raw_format") == "int" and right.get("den") == "1")',
     'require(right.get("raw_format") == "int" and right.get("den") == "1")', T16),
    ('M77', "align.py", ' and right.get("raw_format") == "int"',
     '', T16),
    ('M78', "align.py", ' and right.get("den") == "1"',
     '', T16),
    ('M79', "align.py", 'require(right.get("num") == ("2" if word == "squared" else "3"))',
     'require(True)', T16),
    ('M80', "align.py", '            proof.nodes += 1\n',
     '', T16),
    ('M81', "align.py", '        precedence_ok(op, "left", left, grouped_left)\n',
     '', T16),
    ('M82', "align.py", 'CALC_LEADS = frozenset(("what is", "what\'s", "how much is", "calculate", "compute", "evaluate"))',
     'CALC_LEADS = frozenset(("what is", "what\'s", "how much is", "calculate", "compute", "evaluate", "please"))', T16),
    ('M83', "align.py", 'require(lead == "" or lead in leads)',
     'require(True)', T16),
    ('M84', "align.py", 'require(trail in ("", "?") or (trail == "." and (lead != "" or not dot_needs_lead)))',
     'require(True)', T16),
    ('M85', "align.py", 'trail in ("", "?")',
     'trail in ("", "?", "!")', T16),
    ('M86', "align.py", '(lead != "" or not dot_needs_lead)',
     'True', T16),
    ('M87', "align.py", 'proof.lopsided_allowed = lead != ""',
     'proof.lopsided_allowed = True', T17),
    ('M88', "align.py", 'require(char == " " or proof.cover[index] == 1)',
     'require(True)', T16),
    ('M89', "align.py", 'def check_node(proof, node, depth):\n',
     'def check_node(proof, node, depth):\n    __import__("json")\n', T12),
    ('M90', "replay.py", 'step["id"] == "s" + str(index) and ', '', T18),
    ('M91', "replay.py", ' and step["ir_path"] == path', '', T18),
    ('M92', "replay.py", 'require(op == "lit_rat" and inputs == [])', 'require(True)', T18),
    ('M93', "replay.py", 'op == ("unary_neg" if node["op"] == "neg" else "unary_pos") and ', '', T18),
    ('M94', "replay.py", ' and inputs == [ids[path + ".arg"]]', '', T18),
    ('M95', "replay.py", 'require(op == node["op"] and inputs == [ids[path + ".left"], ids[path + ".right"]])\n        left, right = values[inputs[0]], values[inputs[1]]\n        if op in ("add", "sub"):',
     'require(inputs == [ids[path + ".left"], ids[path + ".right"]])\n        left, right = values[inputs[0]], values[inputs[1]]\n        op = node["op"]\n        if op in ("add", "sub"):', T18),
    ('M96', "replay.py", ' and inputs == [ids[path + ".left"], ids[path + ".right"]]', '', T18),
    ('M97', "replay.py", ' and step.keys() == STEP_KEYS', '', T18),
    ('M98', "replay.py", ' and step["params"] == {}', '', T18),
    ('M99', "replay.py", 'type(step["inputs"]) is list and ', '', T18),
    ('M100', "replay.py", 'require(same(step["out"], rat_out(result)))', 'require(True)', T18),
    ('M101', "replay.py", 'require(op == "mul" or right != 0)', 'require(True)', T18),
    ('M102', "replay.py", 'require(left.denominator == 1 and right.denominator == 1 and left >= 0 and right > 0)',
     'require(True)', T18),
    ('M103', "replay.py", ' and right > 0', '', T18),
    ('M104', "replay.py", ' and not (left == 0 and right <= 0)', '', T18),
    ('M105', "replay.py", 'right <= 0)', 'right < 0)', T18),
    ('M106', "replay.py", ' and abs(right.numerator) <= 64', '', T18),
    ('M107', "replay.py", 'abs(right.numerator) <= 64', 'abs(right.numerator) <= 65', T18),
    ('M108', "replay.py", '        require(bits_ok(result))\n        return result', '        return result', T18),
    ('M109', "replay.py", '    require(bits_ok(result))\n    return result', '    return result', T18),
    ('M110', "replay.py", '        require(args[0] >= 0)\n', '', T19),
    ('M111', "replay.py", 'require(top * top == args[0].numerator and bottom * bottom == args[0].denominator)',
     'require(True)', T19),
    ('M112', "replay.py", 'top * top == args[0].numerator and ', '', T19),
    ('M113', "replay.py", '    require(kind == "func")\n', '', T19),
    ('M114', "replay.py", 'op == "func_" + name and ', '', T19),
    ('M115', "replay.py", ' and inputs == [ids[path + ".args[" + str(j) + "]"] for j in range(len(node["args"]))]',
     '', T19),
    ('M116', "replay.py", '    require(name == "ceil")\n', '', T19),
    ('M117', "replay.py", 'len(steps) <= 64', 'len(steps) <= 65', T18),
    ('M118', "replay.py", 'type(steps) is list and ', '', T18),
    ('M119', "replay.py", 'def replay(ir, steps):\n', 'def replay(ir, steps):\n    __import__("json")\n', T12),
    ('M120', "replay.py", 'op == "lit_rat" and ', '', T18),
    ('M121', "replay.py", 'op == node["op"] and ', '', T18),
    ('M122', "replay.py", ' and bottom * bottom == args[0].denominator', '', T19),
    ('M123', "replay.py", 'op == "mul" or ', '', T18),
)


def child_env():
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["BRAIN_VAULT_DIR"] = "/nonexistent-vault"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_copy(scripts, expect_tests, mutant=None):
    """Copy the checker and tests into a fresh temp dir, plant mutant there, run the tests."""
    with tempfile.TemporaryDirectory(prefix="s1v2_mut_") as tmp:
        root = Path(tmp)
        shutil.copytree(scripts / PACKAGE, root / PACKAGE, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(scripts / TESTS, root / TESTS)
        if mutant is not None:
            _, filename, old, new, _ = mutant
            pkg_dir = (root / PACKAGE).resolve()
            target = pkg_dir / filename
            if Path(filename).is_absolute() or Path(filename).name != filename or not target.resolve().is_relative_to(pkg_dir):
                return None, "mutant filename is not a plain name inside the temp package copy", ""
            source = target.read_text(encoding="utf-8")
            count = source.count(old)
            if count != 1:
                return None, "old_exact count %d (need 1)" % count, ""
            if new == old:
                return None, "no-op mutant (new_exact == old_exact)", ""
            mutated = source.replace(old, new, 1)
            try:
                ast.parse(mutated, filename=filename)
            except SyntaxError as err:
                return None, "mutated source does not parse (%s)" % type(err).__name__, ""
            target.write_text(mutated, encoding="utf-8")
        try:
            run = subprocess.run([sys.executable, TESTS, "--expect-tests", str(expect_tests)], cwd=str(root),
                                 env=child_env(), capture_output=True, text=True, encoding="utf-8", timeout=300)
        except subprocess.TimeoutExpired:
            return None, "test run timed out", ""
        return run.returncode, run.stdout, run.stderr


def judge(mutant, rc, stdout, stderr):
    """Return (killed, reason). rc None means the mutant was refused before any test ran."""
    if rc is None:
        return False, "INVALID: " + stdout
    if rc == 0:
        return False, "SURVIVED: tests passed"
    output = stdout + stderr
    if "SyntaxError" in output or "IndentationError" in output or "TabError" in output:
        return False, "INVALID: syntax error in test output"
    expected = mutant[4]
    if not any(line.startswith(("FAIL: " + expected + " (", "ERROR: " + expected + " (")) for line in stderr.splitlines()):
        return False, "NOT KILLED BY EXPECTED TEST: no FAIL or ERROR header for %s on stderr" % expected
    return True, "KILLED"


def label(test_name):
    return "T" + test_name.split("_")[1]


def self_test(scripts, expect_tests):
    noop = ("NOOP", "envelope.py", "require(depth <= 40)", "require(depth <= 40)", T05)
    rc, stdout, stderr = run_copy(scripts, expect_tests, noop)
    killed, reason = judge(noop, rc, stdout, stderr)
    unchanged = ("NOOP_RUN", "envelope.py", "require(depth <= 40)", "require(depth < 41)", T05)
    rc2, stdout2, stderr2 = run_copy(scripts, expect_tests, unchanged)
    killed2, reason2 = judge(unchanged, rc2, stdout2, stderr2)
    ok = (not killed) and rc is None and (not killed2) and rc2 == 0
    print("self-test no-op (new == old):", reason, "counted_killed=%s" % killed)
    print("self-test equivalent rewrite (rc %s):" % rc2, reason2, "counted_killed=%s" % killed2)
    print("self-test", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv):
    parser = argparse.ArgumentParser(description="Stage 1 v2 checker PR-1a-2 + PR-1a-3 + PR-1b-2 + PR-1c-2 + PR-1d-2 mutant runner")
    parser.add_argument("--scripts-dir", default=str(Path(__file__).resolve().parent))
    parser.add_argument("--expect-mutants", type=int, default=None)
    parser.add_argument("--expect-tests", type=int, default=13)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    scripts = Path(args.scripts_dir).resolve()
    if not (scripts / PACKAGE).is_dir() or not (scripts / TESTS).is_file():
        print("FAIL: scripts dir lacks %s/ or %s" % (PACKAGE, TESTS))
        return 1
    if args.self_test:
        return self_test(scripts, args.expect_tests)
    ids = tuple(m[0] for m in MUTANTS)
    if args.expect_mutants is None:
        print("FAIL: --expect-mutants N is required")
        return 1
    if ids != IDS or len(MUTANTS) != args.expect_mutants:
        print("FAIL: mutant list is %d ids, expected %d and exactly %s" % (len(MUTANTS), args.expect_mutants, " ".join(IDS)))
        return 1
    rc, stdout, stderr = run_copy(scripts, args.expect_tests)
    if rc != 0:
        print("FAIL: baseline unmutated copy did not pass (rc %s)" % rc)
        print(stdout + stderr)
        return 1
    print("baseline PASS (unmutated copy, --expect-tests %d)" % args.expect_tests)
    killed = 0
    for mutant in MUTANTS:
        rc, stdout, stderr = run_copy(scripts, args.expect_tests, mutant)
        ok, reason = judge(mutant, rc, stdout, stderr)
        killed += ok
        if ok:
            print("%s KILLED (%s)" % (mutant[0], label(mutant[4])))
        else:
            print("%s %s" % (mutant[0], reason))
    survived = len(MUTANTS) - killed
    print("mutants=%d killed=%d survived=%d" % (len(MUTANTS), killed, survived))
    return 0 if survived == 0 and killed == len(MUTANTS) == args.expect_mutants else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
