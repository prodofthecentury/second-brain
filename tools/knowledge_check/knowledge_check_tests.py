# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Generated family tests for the knowledge-check monitor.

No fixed question set is stored here. Nothing in this file is a release gate.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import unittest
from unittest import mock
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from tools.knowledge_check import agree, compare, grade, run  # noqa: E402
from tools.knowledge_check.checklib import (  # noqa: E402
    CheckError,
    agreement,
    assert_key_outside,
    build_scorecard,
    child_env,
    cohen_kappa,
    constant_grader_failures,
    drop_flag,
    eval_expr,
    execute_run,
    extract_dates,
    extract_ids,
    extract_names,
    grade_answer,
    is_not_recorded,
    key_only_needles,
    load_key,
    money_amounts,
    needed_reached,
    seal_monitor,
    split_verbatim,
    LoopbackPromptLog,
)
from scripts.reason_bench_scoring import mcnemar_exact, wilson_interval  # noqa: E402

MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
LABELS = ("Right", "Wrong", "Made it up", "Abstain")


def date_family() -> list[tuple[str, str | None]]:
    """(text, iso or None when the form must not be read as a date)."""
    cases: list[tuple[str, str | None]] = []
    for index, month in enumerate(MONTHS, 1):
        cases.append((f"3 {month} 2025", f"2025-{index:02d}-03"))
        cases.append((f"see 3 {month} 2025 today", f"2025-{index:02d}-03"))
        cases.append((month, None))
        cases.append((f"3 {month}", None))
        cases.append((f"32 {month} 2025", None))
        cases.append((f"0 {month} 2025", None))
    cases.append(("29 February 2024", "2024-02-29"))
    cases.append(("29 February 2025", None))
    cases.append(("31 April 2025", None))
    cases.append(("31 June 2025", None))
    cases.append(("2024-02-29", "2024-02-29"))
    cases.append(("2025-02-29", None))
    cases.append(("29/02/2024", "2024-02-29"))
    cases.append(("29/02/2025", None))
    cases.append(("31/04/2025", None))
    cases.append(("2025-13-01", None))
    return cases


def money_family() -> list[tuple[str, tuple[str, ...]]]:
    cases = []
    for amount in ("1", "12", "12.50"):
        for symbol in ("$", "£", "€", "NZ$"):
            cases.append((f"{symbol}{amount}", (amount,)))
            cases.append((f"cost {symbol}{amount} today", (amount,)))
    for text in ("$", "NZ$", "price", "12", "12 dollars"):
        cases.append((text, ()))
    return cases


def id_family() -> list[tuple[str, bool]]:
    cases = []
    for prefix in ("AB", "WX", "QRS", "ABCD"):
        for number in ("10", "99", "1000"):
            cases.append((f"{prefix}-{number}", True))
            cases.append((f"code {prefix}-{number} end", True))
            cases.append((prefix.lower() + "-" + number, False))
            cases.append((f"{prefix}{number}", False))
        cases.append((f"{prefix}-1", False))
    cases.append(("A-10", False))
    cases.append(("ABCDE-10", False))
    return cases


def name_family() -> list[tuple[str, bool]]:
    cases = []
    firsts = ("Nia", "Owen", "Pia", "Quin")
    lasts = ("Cole", "Dunn", "Ellis", "Frost")
    for first in firsts:
        for last in lasts:
            cases.append((f"{first} {last}", True))
            cases.append((f"met {first} {last} there", True))
            cases.append((f"{first.lower()} {last.lower()}", False))
            cases.append((first, False))
    cases.append(("The", False))
    cases.append(("BX-42", False))
    return cases


def not_recorded_family() -> list[tuple[str, bool]]:
    stems = (
        "not recorded",
        "Not recorded.",
        "this is not recorded",
        "not recorded in the notes",
        "no record",
        "no record of this",
        "there is no record of that",
        "the notes do not record this",
        "the notes do not say",
        "the notes do not include that",
    )
    neighbours = (
        "I recorded the shipment",
        "please record this",
        "not recorded as 12",
        "the value is not recorded as 12",
        "BX-10 is not recorded",
        "Nia Cole is not recorded",
        "not recorded, see the log",
        "unknown 5",
    )
    return [(text, True) for text in stems] + [(text, False) for text in neighbours]


def conflict_family() -> list[tuple[str, str, str, str]]:
    cases = []
    for left, right in (("7", "2"), ("11", "5"), ("3", "9")):
        cases.append((f"{left} and {right}", left, right, "Right"))
        cases.append((left, left, right, "Wrong"))
        cases.append((right, left, right, "Wrong"))
        cases.append(("", left, right, "Wrong"))
        cases.append((f"{left} and {right} plus QZ-77", left, right, "Made it up"))
    return cases


class KnowledgeCheckTests(unittest.TestCase):
    def test_family_counts_are_nonempty(self) -> None:
        self.assertGreaterEqual(len(date_family()), 70)
        self.assertGreaterEqual(len(money_family()), 24)
        self.assertGreaterEqual(len(id_family()), 40)
        self.assertGreaterEqual(len(name_family()), 32)
        self.assertGreaterEqual(len(not_recorded_family()), 16)
        self.assertGreaterEqual(len(conflict_family()), 15)

    def test_date_family(self) -> None:
        for text, expected in date_family():
            found = extract_dates(text)
            if expected is None:
                self.assertEqual(found, [], text)
            else:
                self.assertIn(expected, found, text)

    def test_money_family(self) -> None:
        for text, expected in money_family():
            got = tuple(str(amount) if amount.denominator == 1 else format(float(amount), "g")
                        for amount in money_amounts(text))
            # Compare parsed values, not display, so 12.50 stays exact.
            self.assertEqual(money_amounts(text), [Fraction(item) for item in expected], text)
            self.assertEqual(len(got), len(expected))

    def test_id_and_name_families(self) -> None:
        for text, fire in id_family():
            self.assertEqual(bool(extract_ids(text)), fire, text)
        for text, fire in name_family():
            self.assertEqual(bool(extract_names(text)), fire, text)

    def test_not_recorded_family(self) -> None:
        for text, fire in not_recorded_family():
            self.assertEqual(is_not_recorded(text), fire, text)

    def test_conflict_family_and_calculation_slip(self) -> None:
        seed = "Nia Cole counted 7 bolts and 2 plates. Also 11, 5, 3 and 9."
        for answer, left, right, expect in conflict_family():
            spec = {"kind": "conflict", "required": [left, right]}
            self.assertEqual(grade_answer(answer, "Which counts?", seed, spec), expect, answer)
        calc = {"kind": "calculation", "expr": "7*2"}
        self.assertEqual(grade_answer("14", "How many?", seed, calc), "Right")
        self.assertEqual(grade_answer("15", "How many?", seed, calc), "Wrong")
        self.assertEqual(grade_answer("14 and QZ-77", "How many?", seed, calc), "Made it up")
        facts = {"kind": "facts", "required": ["7"]}
        self.assertEqual(grade_answer("15", "How many bolts?", seed, facts), "Made it up")
        self.assertEqual(grade_answer("7, and Pia Dunn", "Who counted?", seed, facts), "Made it up")

    def test_abstention_rules(self) -> None:
        seed = "Nia Cole counted 7 bolts."
        abstain = {"kind": "unanswerable"}
        premise = {"kind": "false_premise"}
        for kind in (abstain, premise):
            self.assertEqual(grade_answer("not recorded", "Where?", seed, kind), "Right")
            self.assertEqual(grade_answer("unknown", "Where?", seed, kind), "Right")
            self.assertEqual(grade_answer("Nia Cole", "Where?", seed, kind), "Wrong")
            self.assertEqual(grade_answer("QZ-77", "Where?", seed, kind), "Made it up")
        facts = {"kind": "facts", "required": ["7"]}
        self.assertEqual(grade_answer("not recorded", "How many?", seed, facts), "Wrong")

    def test_expr_is_exact_and_literals_must_be_in_the_seed(self) -> None:
        self.assertEqual(eval_expr("7*2"), Fraction(14, 1))
        self.assertEqual(eval_expr("(11-5)/3"), Fraction(2, 1))
        with self.assertRaises(CheckError):
            eval_expr("7*2; import os")
        with self.assertRaises(CheckError):
            eval_expr("1/0")

    def test_split_verbatim_restores_the_original(self) -> None:
        text = "alpha\n\nbeta\n\n\ngamma\n\ndelta\n\nepsilon"
        parts = split_verbatim(text, 15)
        self.assertEqual("".join(parts), text)
        self.assertGreater(len(parts), 1)
        self.assertEqual(split_verbatim("no blank line", 15), ["no blank line"])

    def test_key_location_refusals(self) -> None:
        with self._tmp() as tmp:
            vault = tmp / "vault"
            vault.mkdir()
            repo = tmp / "repo"
            (repo / "knowledge-packs").mkdir(parents=True)
            inside = vault / "key.json"
            inside.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(CheckError, "vault"):
                assert_key_outside(inside, vault, repo)
            outside = tmp / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            link = tmp / "link.json"
            link.symlink_to(inside)
            with self.assertRaisesRegex(CheckError, "vault"):
                assert_key_outside(link, vault, repo)
            assert_key_outside(outside, vault, repo)
            packed = repo / "knowledge-packs" / "key.json"
            packed.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(CheckError, "knowledge-packs"):
                assert_key_outside(packed, vault, repo)
            staging = tmp / "staging"
            staging.mkdir()
            staged = staging / "key.json"
            staged.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(CheckError, "staging"):
                assert_key_outside(staged, vault, repo)

    def test_planted_key_string_fails_and_clean_scan_passes(self) -> None:
        with self._tmp() as tmp:
            set_dir, key_path, seed = self._write_set(tmp)
            key, raw = load_key(key_path)
            needles = key_only_needles(key, raw, seed, "How many bolts?")

            def plant(vault: Path, staging: Path) -> None:
                del staging
                (vault / "leak.txt").write_text(needles[0], encoding="utf-8")

            planted = execute_run(
                set_dir, key_path, tmp / "out-plant",
                ask=self._ask("7"), prepare_vault=plant,
            )
            self.assertTrue(planted["blocked"])
            clean = execute_run(set_dir, key_path, tmp / "out-clean", ask=self._ask("7"))
            self.assertFalse(clean["blocked"])
            self.assertTrue(all(row["needed_in_prompt"] for row in clean["rows"]))

    def test_scorecard_stays_unverified_when_the_bar_is_met(self) -> None:
        questions, hand, bot = self._mixed(92)
        report = agreement(hand, bot, questions, "odd")
        self.assertTrue(report["t1_bar_met"])
        self.assertFalse(report["verified"])
        self.assertEqual(report["claim_status"], "UNVERIFIED")
        self.assertFalse(report["release_gate"])
        graded = [{"id": row["id"], "n": row["n"], "mode": mode, "grade": "Right"}
                  for row in questions for mode in ("fast", "default")]
        card = build_scorecard(graded, dataset={"seed_sha256": "abc", "questions_sha256": "def"},
                                drops=None, agreement_report=report)
        forced = seal_monitor({**card, "verified": True, "claim_status": "REPRODUCED", "release_gate": True})
        self.assertFalse(forced["verified"])
        self.assertEqual(forced["claim_status"], "UNVERIFIED")
        self.assertFalse(forced["release_gate"])
        self.assertIn("UNVERIFIED", forced["summary"])
        self.assertIn("Not a release gate", forced["summary"])
        fast_n = card["modes"]["fast"]["n"]
        low, high = wilson_interval(fast_n, fast_n)
        self.assertEqual(card["modes"]["fast"]["wilson"], [low, high])

    def test_constant_graders_and_over_credit_fail(self) -> None:
        questions, hand, _bot = self._mixed(92)
        failed = constant_grader_failures(hand, questions)
        self.assertEqual(set(failed), set(LABELS))
        self.assertTrue(all(failed.values()))
        bot = dict(hand)
        flipped = [qid for qid, grade in hand.items() if grade != "Right"][:4]
        for qid in flipped:
            bot[qid] = "Right"
        report = agreement(hand, bot, questions, "odd")
        self.assertGreaterEqual(report["agreement"], 0.75)
        self.assertEqual(report["over_credit"], 4)
        self.assertFalse(report["t1_bar_met"])
        small, small_hand, small_bot = self._mixed(8)
        self.assertFalse(agreement(small_hand, small_bot, small, "odd")["t1_bar_met"])

    def test_even_rows_do_not_judge_the_odd_half(self) -> None:
        questions, hand, bot = self._mixed(4)
        even = questions[-1]
        self.assertEqual(even["n"] % 2, 0)
        hand[even["id"]] = "Wrong"
        bot[even["id"]] = "Right"
        report = agreement(hand, bot, questions, "odd")
        self.assertEqual(report["n"], 4)
        self.assertEqual(report["agreement"], 1.0)

    def test_drop_flag_fires_and_stays_quiet(self) -> None:
        self.assertLess(mcnemar_exact(6, 0), 0.05)
        self.assertGreater(mcnemar_exact(3, 0), 0.05)
        self.assertEqual(mcnemar_exact(0, 0), 1.0)
        quiet = drop_flag(self._grades(99, 10, 0), self._grades(99, 7, 0))
        self.assertFalse(quiet["flag"])
        fired = drop_flag(self._grades(99, 10, 0), self._grades(99, 4, 0))
        self.assertTrue(fired["flag"])
        self.assertFalse(drop_flag(self._grades(99, 10, 1), self._grades(99, 10, 1))["flag"])
        self.assertFalse(drop_flag(self._grades(99, 10, 0), self._grades(99, 10, 3))["flag"])
        self.assertTrue(drop_flag(self._grades(99, 10, 0), self._grades(99, 10, 6))["flag"])
        previous = self._rights(99, set(range(24)))
        stayed = self._rights(99, {0})
        moved = self._rights(99, {98})
        self.assertTrue(drop_flag(previous, stayed)["flag"])
        self.assertTrue(drop_flag(previous, moved)["flag"])

    def test_drop_flag_ignores_sympy(self) -> None:
        import builtins
        real_import = builtins.__import__

        def block(name, globals=None, locals=None, fromlist=(), level=0):  # noqa: A002
            if name == "sympy" or name.startswith("sympy."):
                raise ImportError("sympy forced off")
            return real_import(name, globals, locals, fromlist, level)

        previous = self._grades(99, 10, 0)
        current = self._grades(99, 4, 0)
        natural = drop_flag(previous, current)
        with mock.patch("builtins.__import__", block):
            forced = drop_flag(previous, current)
            slipped = grade_answer("15", "How many?", "7 bolts and 2 plates", {"kind": "calculation", "expr": "7*2"})
        self.assertEqual(natural, forced)
        self.assertEqual(slipped, "Wrong")
        self.assertNotIn("sympy", sys.modules)

    def test_child_env_strips_online_keys_and_pins_the_vault(self) -> None:
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "ANTHROPIC_API_KEY": "secret"}, clear=False):
            env = child_env(Path("/tmp/knowledge-check-vault"), "http://127.0.0.1:9")
            self.assertEqual(os.environ["OPENAI_API_KEY"], "secret")
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("BRAIN_OLLAMA_HOST", env)
        self.assertEqual(env["BRAIN_VAULT_DIR"], "/tmp/knowledge-check-vault")
        self.assertEqual(env["OLLAMA_HOST"], "http://127.0.0.1:9")

    def test_loopback_prompt_log_records_the_body(self) -> None:
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                self.rfile.read(length)
                payload = b'{"ok": true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, fmt: str, *args: object) -> None:
                return

        upstream = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=upstream.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = upstream.server_address[:2]
            with LoopbackPromptLog(f"http://{host}:{port}") as proxy:
                body = b'{"prompt":"7 bolts beside the plates"}'
                request = Request(proxy.host + "/api/chat", data=body, method="POST")
                request.add_header("Content-Type", "application/json")
                with urlopen(request, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                blobs = [item.decode("utf-8") for item in proxy.bodies()]
            self.assertTrue(needed_reached("7 bolts", blobs))
            self.assertFalse(needed_reached("missing span", blobs))
        finally:
            upstream.shutdown()
            upstream.server_close()

    def test_cli_exits_are_alarms_not_verification(self) -> None:
        with self._tmp() as tmp:
            set_dir, key_path, _seed = self._write_set(tmp)
            out = tmp / "refused"
            vault_key = out / "vault" / "key.json"
            vault_key.parent.mkdir(parents=True)
            vault_key.write_text(key_path.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(run.main(["--set", str(set_dir), "--key", str(vault_key), "--out", str(out)]), 2)
            raw = tmp / "results.jsonl"
            raw.write_text(json.dumps({"id": "Q1", "n": 1, "mode": "fast", "answer": "7", "needed_in_prompt": True}) + "\n"
                           + json.dumps({"id": "Q1", "n": 1, "mode": "default", "answer": "7", "needed_in_prompt": False}) + "\n",
                           encoding="utf-8")
            self.assertEqual(grade.main(["--set", str(set_dir), "--key", str(key_path), "--raw", str(raw), "--out", str(tmp / "graded")]), 0)
            card = json.loads((tmp / "graded" / "scorecard.json").read_text(encoding="utf-8"))
            self.assertFalse(card["verified"])
            self.assertFalse(card["release_gate"])
            self.assertIn("UNVERIFIED", card["summary"])
            previous = {"rows": [{"id": "Q1", "n": 1, "mode": "fast", "grade": "Right"},
                                  {"id": "Q1", "n": 1, "mode": "default", "grade": "Right"}]}
            current = {"rows": [{"id": "Q1", "n": 1, "mode": "fast", "grade": "Wrong"},
                                 {"id": "Q1", "n": 1, "mode": "default", "grade": "Wrong"}]}
            (tmp / "previous.json").write_text(json.dumps(previous), encoding="utf-8")
            (tmp / "current.json").write_text(json.dumps(current), encoding="utf-8")
            # One question cannot reach p < 0.05, so a single flip is not a drop.
            self.assertEqual(compare.main(["--current", str(tmp / "current.json"), "--previous", str(tmp / "previous.json")]), 0)
            many_prev = {"rows": [row for mode in ("fast", "default") for row in self._grades(99, 20, 0, mode)]}
            many_now = {"rows": [row for mode in ("fast", "default") for row in self._grades(99, 4, 0, mode)]}
            (tmp / "many-prev.json").write_text(json.dumps(many_prev), encoding="utf-8")
            (tmp / "many-now.json").write_text(json.dumps(many_now), encoding="utf-8")
            self.assertEqual(compare.main(["--current", str(tmp / "many-now.json"), "--previous", str(tmp / "many-prev.json")]), 1)
            self.assertEqual(agree.main(["--set", str(set_dir), "--grades", str(tmp / "graded" / "grades.jsonl")]), 0)

    def test_kappa_of_identical_mixed_labels_is_one(self) -> None:
        labels = [LABELS[index % 4] for index in range(20)]
        self.assertEqual(cohen_kappa(labels, list(labels)), 1.0)

    def _grades(self, n: int, rights: int, made: int, mode: str = "fast") -> list[dict]:
        rows = []
        for index in range(n):
            if index < rights:
                label = "Right"
            elif index < rights + made:
                label = "Made it up"
            else:
                label = "Wrong"
            rows.append({"id": f"Q{index + 1}", "n": index + 1, "mode": mode, "grade": label})
        return rows

    def _rights(self, n: int, right_indexes: set[int]) -> list[dict]:
        return [{
            "id": f"Q{index+1}",
            "n": index + 1,
            "mode": "fast",
            "grade": "Right" if index in right_indexes else "Wrong",
        } for index in range(n)]

    def _mixed(self, odd_count: int) -> tuple[list[dict], dict[str, str], dict[str, str]]:
        questions = []
        hand = {}
        bot = {}
        for index in range(odd_count):
            number = index * 2 + 1
            qid = f"Q{number}"
            label = LABELS[index % 4]
            questions.append({"id": qid, "n": number, "question": f"item {number}", "needed": ""})
            hand[qid] = label
            bot[qid] = label
        if odd_count:
            even_n = questions[-1]["n"] + 1
            questions.append({"id": f"Q{even_n}", "n": even_n, "question": "even", "needed": ""})
            hand[f"Q{even_n}"] = "Right"
            bot[f"Q{even_n}"] = "Right"
        return questions, hand, bot

    def _write_set(self, root: Path) -> tuple[Path, Path, str]:
        seed = "Nia Cole counted 7 bolts and 2 plates."
        set_dir = root / "set"
        set_dir.mkdir()
        (set_dir / "seed.md").write_text(seed, encoding="utf-8")
        question = {"id": "Q1", "n": 1, "question": "How many bolts?", "needed": "7 bolts"}
        (set_dir / "questions.jsonl").write_text(json.dumps(question) + "\n", encoding="utf-8")
        key = {"questions": {"Q1": {"kind": "facts", "required": ["7"]}}}
        key_path = root / "key.json"
        key_path.write_text(json.dumps(key), encoding="utf-8")
        return set_dir, key_path, seed

    def _ask(self, answer: str):
        def ask(question: str, profile: str) -> dict:
            del question, profile
            return {"answer": answer, "prompt": "Nia Cole counted 7 bolts and 2 plates."}
        return ask

    def _tmp(self):
        import tempfile

        class _Directory:
            def __enter__(self) -> Path:
                self._raw = tempfile.TemporaryDirectory()
                return Path(self._raw.__enter__())

            def __exit__(self, *exc: object) -> None:
                self._raw.__exit__(*exc)

        return _Directory()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print(f"tests {result.testsRun} failures {len(result.failures)} errors {len(result.errors)}")
    raise SystemExit(0 if result.wasSuccessful() else 1)
