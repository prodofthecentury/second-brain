"""PR-1a-2 + PR-1a-3 mutant runner: envelope, isolation and literal killer mutants M01-M07, M09, M11-M27.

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
       "M25", "M26", "M27")
T02, T03, T04 = "test_02_envelope_types_and_keys", "test_03_schema_provenance_flag", "test_04_question_hash_answer_binding"
T05, T06, T07 = "test_05_hostile_containers_and_caps", "test_06_question_hygiene", "test_07_span_bounds_and_non_space_edges"
T08, T09 = "test_08_literal_values", "test_09_canonical_rationals_and_strict_compare"
T10, T11, T12 = "test_10_public_entry_fails_closed", "test_11_ast_import_isolation", "test_12_subprocess_meta_path_isolation"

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
    parser = argparse.ArgumentParser(description="Stage 1 v2 checker PR-1a-2 + PR-1a-3 mutant runner")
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
