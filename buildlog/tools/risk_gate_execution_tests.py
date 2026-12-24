#!/usr/bin/env python3
"""Generated family for the risk-gate execution rule. Stdlib only.

Measure: python3 buildlog/tools/risk_gate_execution_tests.py
"""

from __future__ import annotations

import ast
import builtins
import importlib.util
import random
import sys
import unittest
from pathlib import Path


_MODULE_PATH = Path(__file__).resolve().parent / "risk_gate_execution.py"
_SEED = 20261217
_SHA_COUNT = 4


def _load():
    spec = importlib.util.spec_from_file_location("risk_gate_execution", _MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load risk_gate_execution")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sympy_references(source: str) -> list[str]:
    found: list[str] = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names if alias.name.split(".")[0] == "sympy"]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "sympy":
            found.append(node.module or "")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value == "sympy" or node.value.startswith("sympy."):
                found.append(node.value)
    return found


class _BlockSympy:
    def __enter__(self):
        self._saved = {
            name: sys.modules.pop(name)
            for name in list(sys.modules)
            if name == "sympy" or name.startswith("sympy.")
        }
        self._real_import = builtins.__import__

        def _blocked(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "sympy" or name.startswith("sympy."):
                raise ImportError("sympy blocked for family mode")
            return self._real_import(name, globals, locals, fromlist, level)

        builtins.__import__ = _blocked
        return self

    def __exit__(self, *exc):
        builtins.__import__ = self._real_import
        sys.modules.update(self._saved)


def _hex_token(rng: random.Random, length: int = 12) -> str:
    return "".join(rng.choice("0123456789abcdef") for _ in range(length))


def _case(rule, **fields):
    return rule.decide(
        actor=fields["actor"],
        sha=fields["sha"],
        formerly_owner_only=fields["formerly_owner_only"],
        secret=fields["secret"],
        laptop_push_to_master=fields["laptop_push_to_master"],
        halt=fields["halt"],
        overseer_verdict=fields["overseer_verdict"],
        overseer_sha=fields["overseer_sha"],
        risk_gate=fields["risk_gate"],
    )


def _base(sha: str, **overrides):
    fields = {
        "actor": "gork",
        "sha": sha,
        "formerly_owner_only": True,
        "secret": False,
        "laptop_push_to_master": False,
        "halt": False,
        "overseer_verdict": "WORKED",
        "overseer_sha": sha,
        "risk_gate": "GO",
    }
    fields.update(overrides)
    return fields


def _family(rule, rng: random.Random):
    """Yield (label, expected, fields) from tokens, not from repo item names."""
    shas = []
    while len(shas) < _SHA_COUNT:
        token = _hex_token(rng)
        if token not in shas and token.upper() != token:
            shas.append(token)
    actors = ("laptop", "Gork", "gork ", " gork", "gorker", "builder", "")
    verdicts = (None, "", "   ", "worked", "WORKED ", "WORK", "FAILED", "INCONCLUSIVE", "WORKED\n")
    risks = (None, "", "   ", "STOP", "stop", "GO ", "GO-WITH-CHANGE", "MAYBE", "STOPPING")
    cases = []
    for sha in shas:
        longer = sha + rng.choice("0123456789abcdef")
        prefix = sha[:-1]
        upper = sha.upper()
        for clearance in ("GO", "GO-WITH-CHANGES", "GO-WITH-CHANGES note"):
            fields = _base(sha, risk_gate=clearance)
            cases.append(("execute", rule.EXECUTE, fields))
        for actor in actors:
            cases.append(("other-actor", rule.REFUSE, _base(sha, actor=actor)))
        for verdict in verdicts:
            expected = rule.WAIT if verdict is None or (isinstance(verdict, str) and verdict.strip() == "") else rule.REFUSE
            cases.append(("verdict-neighbour", expected, _base(sha, overseer_verdict=verdict)))
        for other in (longer, prefix, upper, ""):
            cases.append(("sha-neighbour", rule.WAIT, _base(sha, overseer_sha=other)))
        cases.append(("sha-neighbour", rule.WAIT, _base(longer, overseer_sha=sha)))
        for risk in risks:
            if risk == "STOP":
                expected = rule.REFUSE
            else:
                expected = rule.WAIT
            cases.append(("risk-neighbour", expected, _base(sha, risk_gate=risk)))
        cases.append(("stop-reason", rule.REFUSE, _base(sha, risk_gate="STOP data loss")))
        cases.append(("stop-reason", rule.REFUSE, _base(sha, risk_gate="STOP ")))
        cases.append(("risk-neighbour", rule.WAIT, _base(sha, risk_gate="STOP\treason")))
        cases.append(("risk-neighbour", rule.WAIT, _base(sha, risk_gate=" STOP")))
        cases.append(("verdict-neighbour", rule.REFUSE, _base(sha, overseer_verdict="WORKED\t")))
        cases.append(("other-actor", rule.REFUSE, _base(sha, actor="gork\n")))
        blank = _base(sha)
        blank["sha"] = "   "
        blank["overseer_sha"] = "   "
        cases.append(("sha-neighbour", rule.WAIT, blank))
        cases.append(("sha-neighbour", rule.WAIT, _base(sha, overseer_sha=None)))
        cases.append(("halt-wins", rule.HALT, _base(sha, halt=True)))
        cases.append(("halt-wins", rule.HALT, _base(sha, halt=True, secret=True, actor="laptop")))
        cases.append(("secret-stays", rule.REFUSE, _base(sha, secret=True)))
        cases.append(("no-laptop-push", rule.REFUSE, _base(sha, laptop_push_to_master=True)))
        cases.append(("ordinary", rule.OUT_OF_SCOPE, _base(sha, formerly_owner_only=False)))
        cases.append(("silent-overseer", rule.WAIT, _base(sha, overseer_verdict=None)))
        cases.append(("silent-risk", rule.WAIT, _base(sha, risk_gate=None)))
        cases.append(("both-silent", rule.WAIT, _base(sha, overseer_verdict=None, risk_gate=None)))
        cases.append(("stop-while-silent", rule.REFUSE, _base(sha, overseer_verdict=None, risk_gate="STOP")))
        cases.append(("failed-exact", rule.REFUSE, _base(sha, overseer_verdict="FAILED")))
        cases.append(("failed-other-sha", rule.WAIT, _base(sha, overseer_verdict="FAILED", overseer_sha=longer)))
    return cases


def _outcomes(rule, cases):
    return [_case(rule, **fields) for _label, _expected, fields in cases]


class RiskGateExecutionFamily(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rule = _load()
        cls.cases = _family(cls.rule, random.Random(_SEED))

    def test_module_names_no_repo_items_and_no_sympy(self):
        source = _MODULE_PATH.read_text(encoding="utf-8")
        self.assertEqual(_sympy_references(source), [])
        for banned in ("held-out", "PINNED", "owner-approvals", "QUEUE.md", "loop-allowlist"):
            self.assertNotIn(banned, source)

    def test_family_matches_the_fixed_gates(self):
        execute = 0
        for label, expected, fields in self.cases:
            got = _case(self.rule, **fields)
            self.assertEqual(got, expected, f"{label} {fields!r} -> {got}, expected {expected}")
            if got == self.rule.EXECUTE:
                execute += 1
                self.assertEqual(fields["actor"], "gork")
                self.assertIs(fields["formerly_owner_only"], True)
                self.assertIs(fields["secret"], False)
                self.assertIs(fields["laptop_push_to_master"], False)
                self.assertIs(fields["halt"], False)
                self.assertEqual(fields["overseer_verdict"], "WORKED")
                self.assertEqual(fields["overseer_sha"], fields["sha"])
                self.assertTrue(fields["sha"].strip())
                risk = fields["risk_gate"]
                self.assertTrue(risk == "GO" or risk == "GO-WITH-CHANGES" or risk.startswith("GO-WITH-CHANGES "))
        self.assertEqual(execute, _SHA_COUNT * 3)
        self.assertGreaterEqual(len(self.cases), 200)

    def test_both_sympy_modes_match(self):
        first = _outcomes(self.rule, self.cases)
        with _BlockSympy():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            blocked_rule = _load()
            second = _outcomes(blocked_rule, self.cases)
        self.assertEqual(first, second)

    def test_malformed_flags_refuse(self):
        fields = _base("a" * 12)
        fields["halt"] = "yes"
        self.assertEqual(_case(self.rule, **fields), self.rule.REFUSE)
        fields = _base("b" * 12)
        fields["actor"] = None
        self.assertEqual(_case(self.rule, **fields), self.rule.REFUSE)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RiskGateExecutionFamily)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    cases = getattr(RiskGateExecutionFamily, "cases", ())
    print(f"family_size={len(cases)}")
    raise SystemExit(0 if result.wasSuccessful() else 1)
