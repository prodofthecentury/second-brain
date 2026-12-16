"""Specification tests for the product-answer measurer.

The measurer reports observations. These tests pin that report. They do not
ask the product to change so a number looks better.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from measure_product_answers import (  # noqa: E402
    ACCEPTED_TIER2_ANSWER_BUDGET_S,
    FIXED_COMMAND,
    HUMAN_OWNER_HOLD_MESSAGE,
    UNACCEPTED_PROPOSAL_STATUS,
    UNACCEPTED_TIER2_ANSWER_BUDGET_PROPOSAL_S,
    VERDICT_CONCLUSIVE,
    VERDICT_INCONCLUSIVE,
    MeasurementError,
    abstain_happened,
    canonical_bytes,
    dataset_file,
    direct_answer_happened,
    exact_whole_number,
    human_first_hold_happened,
    main,
    measure,
    read_dataset_record,
    read_product_tier2_8thread_answer_budget_ms,
)


def valid_run(**overrides: object) -> dict[str, object]:
    run: dict[str, object] = {
        "direct_answer": True,
        "abstain": True,
        "human_first_hold": True,
        "dataset_id": "second-brain-retrieval-curated-90",
        "dataset_status": "pending_owner_review",
        "product_tier2_8thread_answer_budget_ms": 45000,
    }
    run.update(overrides)
    return run


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ConstantTests(unittest.TestCase):
    def test_accepted_tier2_budget_is_the_integer_35_seconds(self) -> None:
        self.assertIs(type(ACCEPTED_TIER2_ANSWER_BUDGET_S), int)
        self.assertEqual(ACCEPTED_TIER2_ANSWER_BUDGET_S, 35)

    def test_45_second_figure_is_an_unaccepted_proposal(self) -> None:
        self.assertIs(type(UNACCEPTED_TIER2_ANSWER_BUDGET_PROPOSAL_S), int)
        self.assertEqual(UNACCEPTED_TIER2_ANSWER_BUDGET_PROPOSAL_S, 45)
        self.assertEqual(UNACCEPTED_PROPOSAL_STATUS, "unaccepted")

    def test_fixed_command_has_no_measurement_flags(self) -> None:
        self.assertEqual(FIXED_COMMAND, "uv run --locked python scripts/measure_product_answers.py")


class ExactNumberTests(unittest.TestCase):
    def test_integral_float_becomes_the_same_int(self) -> None:
        self.assertEqual(exact_whole_number(45000.0, "budget"), 45000)
        self.assertIs(type(exact_whole_number(45000.0, "budget")), int)

    def test_int_is_unchanged(self) -> None:
        self.assertEqual(exact_whole_number(35000, "budget"), 35000)
        self.assertEqual(exact_whole_number(2**62 + 3, "budget"), 2**62 + 3)

    def test_non_integral_float_is_refused(self) -> None:
        for value in (45.2, 35.0001, 44999.6, 0.5):
            with self.assertRaises(MeasurementError) as caught:
                exact_whole_number(value, "budget")
            self.assertIn("refusing to round", str(caught.exception))

    def test_nan_and_infinity_are_refused(self) -> None:
        for value in (math.nan, math.inf, -math.inf):
            with self.assertRaises(MeasurementError) as caught:
                exact_whole_number(value, "budget")
            self.assertIn("refusing to round", str(caught.exception))

    def test_negative_zero_is_refused(self) -> None:
        with self.assertRaises(MeasurementError) as caught:
            exact_whole_number(-0.0, "budget")
        self.assertIn("refusing to round", str(caught.exception))

    def test_bool_and_string_are_not_coerced(self) -> None:
        for value in (True, False, "35", "45000.0", None):
            with self.assertRaises(MeasurementError):
                exact_whole_number(value, "budget")

    def test_negative_int_is_rejected(self) -> None:
        with self.assertRaises(MeasurementError):
            exact_whole_number(-1, "budget")


class DecisionTests(unittest.TestCase):
    def test_direct_answer_requires_one_claim_and_zero_model_calls(self) -> None:
        events = [
            {"type": "context", "verified": [{"claim": "Production deploys require a tested rollback plan."}]},
            {"type": "done", "total_ms": 1.4},
        ]
        self.assertTrue(direct_answer_happened(events=events, model_calls=0))

    def test_direct_answer_is_false_when_the_model_is_called(self) -> None:
        events = [{"type": "context", "verified": [{"claim": "A claim."}]}, {"type": "done"}]
        self.assertFalse(direct_answer_happened(events=events, model_calls=1))

    def test_direct_answer_is_false_on_abstain_error_token_or_empty_claim(self) -> None:
        claim = [{"type": "context", "verified": [{"claim": "A claim."}]}]
        self.assertFalse(direct_answer_happened(events=claim + [{"type": "abstain", "text": "no"}], model_calls=0))
        self.assertFalse(direct_answer_happened(events=claim + [{"type": "error", "error": "x"}], model_calls=0))
        self.assertFalse(direct_answer_happened(events=claim + [{"type": "token", "text": "x"}], model_calls=0))
        self.assertFalse(direct_answer_happened(events=[{"type": "context", "verified": []}, {"type": "done"}], model_calls=0))
        self.assertFalse(
            direct_answer_happened(events=[{"type": "context", "verified": [{"claim": " "}]}], model_calls=0)
        )

    def test_direct_answer_does_not_coerce_model_call_counts(self) -> None:
        events = [{"type": "context", "verified": [{"claim": "A claim."}]}]
        for bad in (0.0, True, False, "0", None):
            with self.assertRaises(MeasurementError):
                direct_answer_happened(events=events, model_calls=bad)

    def test_abstain_requires_an_abstain_event_and_zero_model_calls(self) -> None:
        events = [
            {"type": "context", "verified": []},
            {"type": "abstain", "text": "Nothing in your verified memory or notes matches this question yet."},
            {"type": "done"},
        ]
        self.assertTrue(abstain_happened(events=events, model_calls=0))

    def test_abstain_is_false_when_a_claim_or_model_call_is_present(self) -> None:
        abstain = {"type": "abstain", "text": "No matching claim."}
        self.assertFalse(
            abstain_happened(
                events=[{"type": "context", "verified": [{"claim": "A claim."}]}, abstain],
                model_calls=0,
            )
        )
        self.assertFalse(abstain_happened(events=[{"type": "context", "verified": []}, abstain], model_calls=2))
        self.assertFalse(
            abstain_happened(
                events=[{"type": "context", "verified": []}, abstain, {"type": "token", "text": "x"}],
                model_calls=0,
            )
        )
        self.assertFalse(
            abstain_happened(events=[{"type": "context", "verified": []}, {"type": "abstain", "text": ""}], model_calls=0)
        )

    def test_human_first_hold_is_agent_blocked_human_not_blocked_and_no_files(self) -> None:
        self.assertEqual(HUMAN_OWNER_HOLD_MESSAGE, "Verification requires an explicit human owner actor.")
        self.assertTrue(
            human_first_hold_happened(
                agent_error=HUMAN_OWNER_HOLD_MESSAGE,
                human_error="Select at least 12 characters of the note to verify.",
                files_written=False,
            )
        )

    def test_human_first_hold_rejects_near_misses(self) -> None:
        message = HUMAN_OWNER_HOLD_MESSAGE
        self.assertFalse(human_first_hold_happened(agent_error=message, human_error=message, files_written=False))
        self.assertFalse(human_first_hold_happened(agent_error=None, human_error="other", files_written=False))
        self.assertFalse(human_first_hold_happened(agent_error="other", human_error="other", files_written=False))
        self.assertFalse(human_first_hold_happened(agent_error=message + " ", human_error="other", files_written=False))
        self.assertFalse(human_first_hold_happened(agent_error=message.lower(), human_error="other", files_written=False))
        self.assertFalse(human_first_hold_happened(agent_error=message, human_error="other", files_written=True))
        self.assertTrue(human_first_hold_happened(agent_error=message, human_error=None, files_written=False))


class MeasureTests(unittest.TestCase):
    def test_every_boolean_combination_is_conclusive_only_when_the_runs_match(self) -> None:
        names = ("direct_answer", "abstain", "human_first_hold")
        for left_bits in range(8):
            for right_bits in range(8):
                left = valid_run()
                right = valid_run()
                for index, name in enumerate(names):
                    left[name] = bool(left_bits & (1 << index))
                    right[name] = bool(right_bits & (1 << index))
                queued = [dict(left), dict(right)]
                report = measure(lambda queued=queued: queued.pop(0))
                self.assertEqual(report["runs"], [left, right])
                self.assertEqual(report["accepted_tier2_answer_budget_s"], 35)
                self.assertEqual(report["tier2_answer_budget_proposal_s"], 45)
                self.assertEqual(report["tier2_answer_budget_proposal_status"], "unaccepted")
                if left_bits == right_bits:
                    self.assertEqual(report["verdict"], VERDICT_CONCLUSIVE)
                    self.assertEqual(report["observed"], left)
                else:
                    self.assertEqual(report["verdict"], VERDICT_INCONCLUSIVE)
                    self.assertNotIn("observed", report)

    def test_a_one_millisecond_budget_gap_is_inconclusive(self) -> None:
        second = valid_run(product_tier2_8thread_answer_budget_ms=45001)
        queued = [valid_run(), second]
        report = measure(lambda queued=queued: queued.pop(0))
        self.assertEqual(report["verdict"], "INCONCLUSIVE")
        self.assertNotIn("observed", report)
        self.assertEqual(report["runs"][0]["product_tier2_8thread_answer_budget_ms"], 45000)
        self.assertEqual(report["runs"][1]["product_tier2_8thread_answer_budget_ms"], 45001)

    def test_dataset_status_and_id_differences_are_not_normalized(self) -> None:
        for overrides in (
            {"dataset_status": "pending_owner_review "},
            {"dataset_status": "owner_approved"},
            {"dataset_id": "second-brain-retrieval-curated-90 "},
        ):
            queued = [valid_run(), valid_run(**overrides)]
            report = measure(lambda queued=queued: queued.pop(0))
            self.assertEqual(report["verdict"], "INCONCLUSIVE", overrides)

    def test_matching_false_outcomes_stay_false(self) -> None:
        run = valid_run(direct_answer=False, abstain=False, human_first_hold=False)
        report = measure(lambda run=run: dict(run))
        self.assertEqual(report["verdict"], "CONCLUSIVE")
        self.assertEqual(
            report["observed"],
            {
                "direct_answer": False,
                "abstain": False,
                "human_first_hold": False,
                "dataset_id": "second-brain-retrieval-curated-90",
                "dataset_status": "pending_owner_review",
                "product_tier2_8thread_answer_budget_ms": 45000,
            },
        )

    def test_accepted_budget_stays_35_when_the_product_budget_is_45000(self) -> None:
        report = measure(lambda: valid_run())
        self.assertEqual(report["accepted_tier2_answer_budget_s"], 35)
        self.assertEqual(report["observed"]["product_tier2_8thread_answer_budget_ms"], 45000)
        self.assertEqual(report["tier2_answer_budget_proposal_status"], "unaccepted")

    def test_proposal_stays_unaccepted_when_both_runs_show_the_35_second_budget(self) -> None:
        run = valid_run(product_tier2_8thread_answer_budget_ms=35000)
        report = measure(lambda run=run: dict(run))
        self.assertEqual(report["accepted_tier2_answer_budget_s"], 35)
        self.assertEqual(report["tier2_answer_budget_proposal_s"], 45)
        self.assertEqual(report["tier2_answer_budget_proposal_status"], "unaccepted")
        self.assertEqual(report["observed"]["product_tier2_8thread_answer_budget_ms"], 35000)

    def test_runner_is_called_twice_and_not_a_third_time(self) -> None:
        calls: list[int] = []

        def runner() -> dict[str, object]:
            calls.append(1)
            run = valid_run()
            if len(calls) == 2:
                run["abstain"] = False
            return run

        report = measure(runner)
        self.assertEqual(calls, [1, 1])
        self.assertEqual(report["verdict"], "INCONCLUSIVE")
        self.assertTrue(report["runs"][0]["abstain"])
        self.assertFalse(report["runs"][1]["abstain"])

    def test_first_snapshot_is_kept_when_the_runner_reuses_one_dict(self) -> None:
        state = valid_run()
        calls = {"n": 0}

        def runner() -> dict[str, object]:
            calls["n"] += 1
            if calls["n"] == 2:
                state["direct_answer"] = False
            return state

        report = measure(runner)
        self.assertTrue(report["runs"][0]["direct_answer"])
        self.assertFalse(report["runs"][1]["direct_answer"])
        self.assertEqual(report["verdict"], "INCONCLUSIVE")

    def test_runner_dict_is_not_mutated(self) -> None:
        original = valid_run()
        snapshot = dict(original)
        measure(lambda original=original: original)
        self.assertEqual(original, snapshot)

    def test_non_bool_outcomes_are_rejected(self) -> None:
        for name, bad in (
            ("direct_answer", 1),
            ("direct_answer", "true"),
            ("abstain", 0),
            ("human_first_hold", None),
        ):
            run = valid_run(**{name: bad})
            with self.assertRaises(MeasurementError):
                measure(lambda run=run: dict(run))

    def test_extra_and_missing_fields_are_rejected(self) -> None:
        extra = valid_run()
        extra["rounded_ms"] = 1
        with self.assertRaises(MeasurementError):
            measure(lambda extra=extra: dict(extra))
        missing = valid_run()
        del missing["abstain"]
        with self.assertRaises(MeasurementError):
            measure(lambda missing=missing: dict(missing))

    def test_float_budget_inside_a_run_is_rejected(self) -> None:
        run = valid_run(product_tier2_8thread_answer_budget_ms=45000.0)
        with self.assertRaises(MeasurementError) as caught:
            measure(lambda run=run: dict(run))
        self.assertIn("refusing to round", str(caught.exception))

    def test_measure_does_not_call_round(self) -> None:
        with patch("builtins.round", side_effect=AssertionError("measurer rounded")):
            report = measure(lambda: valid_run())
        self.assertEqual(report["verdict"], "CONCLUSIVE")


class CanonicalBytesTests(unittest.TestCase):
    def test_conclusive_bytes_are_exact_and_sorted(self) -> None:
        raw = canonical_bytes(measure(lambda: valid_run()))
        self.assertTrue(raw.endswith(b"\n"))
        self.assertFalse(raw.endswith(b"\n\n"))
        self.assertNotIn(b" ", raw)
        self.assertNotIn(b"35.0", raw)
        self.assertNotIn(b"45.0", raw)
        self.assertNotIn(b"45000.0", raw)
        self.assertTrue(raw.startswith(b'{"accepted_tier2_answer_budget_s":35,"observed":'))
        self.assertIn(b'"tier2_answer_budget_proposal_s":45', raw)
        self.assertIn(b'"tier2_answer_budget_proposal_status":"unaccepted"', raw)
        self.assertIn(b'"verdict":"CONCLUSIVE"', raw)
        self.assertIn(
            b'"abstain":true,"dataset_id":"second-brain-retrieval-curated-90",'
            b'"dataset_status":"pending_owner_review","direct_answer":true,'
            b'"human_first_hold":true,"product_tier2_8thread_answer_budget_ms":45000',
            raw,
        )
        parsed = json.loads(raw)
        self.assertIs(type(parsed["accepted_tier2_answer_budget_s"]), int)
        self.assertIs(type(parsed["tier2_answer_budget_proposal_s"]), int)
        self.assertIs(type(parsed["observed"]["product_tier2_8thread_answer_budget_ms"]), int)
        self.assertEqual(parsed["verdict"], "CONCLUSIVE")

    def test_inconclusive_bytes_omit_observed(self) -> None:
        queued = [valid_run(), valid_run(direct_answer=False)]
        raw = canonical_bytes(measure(lambda queued=queued: queued.pop(0)))
        self.assertTrue(raw.startswith(b'{"accepted_tier2_answer_budget_s":35,"runs":'))
        self.assertNotIn(b'"observed"', raw)
        self.assertIn(b'"verdict":"INCONCLUSIVE"', raw)

    def test_non_ascii_status_is_not_escaped(self) -> None:
        run = valid_run(dataset_status="revu\u00e9")
        raw = canonical_bytes(measure(lambda run=run: dict(run)))
        self.assertIn("revu\u00e9".encode("utf-8"), raw)
        self.assertNotIn(b"\\u00e9", raw)

    def test_a_smuggled_float_is_refused(self) -> None:
        report = measure(lambda: valid_run())
        report["accepted_tier2_answer_budget_s"] = 35.0
        with self.assertRaises(MeasurementError) as caught:
            canonical_bytes(report)
        self.assertIn("refusing to round", str(caught.exception))

    def test_canonical_bytes_are_stable(self) -> None:
        report = measure(lambda: valid_run())
        self.assertEqual(canonical_bytes(report), canonical_bytes(report))


class DatasetAndBudgetTests(unittest.TestCase):
    def test_shipped_90_case_set_stays_pending_owner_review(self) -> None:
        path = dataset_file()
        before = path.read_bytes()
        record = read_dataset_record(path)
        self.assertEqual(record, {
            "dataset_id": "second-brain-retrieval-curated-90",
            "dataset_status": "pending_owner_review",
        })
        self.assertEqual(path.read_bytes(), before)
        payload = json.loads(before)
        self.assertEqual(payload["status"], "pending_owner_review")
        self.assertNotIn("owner_approval", payload)

    def test_reader_does_not_rewrite_a_different_status(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.json"
            path.write_text(
                json.dumps({
                    "dataset_id": "second-brain-retrieval-curated-90",
                    "status": "owner_approved",
                    "owner_approval": {"actor": "owner"},
                }),
                encoding="utf-8",
            )
            before = path.read_bytes()
            record = read_dataset_record(path)
            self.assertEqual(record["dataset_status"], "owner_approved")
            self.assertEqual(path.read_bytes(), before)

    def test_reader_does_not_invent_a_status(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.json"
            path.write_text(json.dumps({"dataset_id": "second-brain-retrieval-curated-90"}), encoding="utf-8")
            with self.assertRaises(MeasurementError):
                read_dataset_record(path)

    def test_product_8_thread_budget_is_read_exactly(self) -> None:
        seen: dict[str, object] = {}

        def classify(**kwargs: object) -> object:
            seen.update(kwargs)
            return type("Profile", (), {"answer_p95_slo_ms": 45000.0})()

        with patch("hardware_profile.classify_hardware_tier", side_effect=classify):
            budget = read_product_tier2_8thread_answer_budget_ms()
        self.assertEqual(budget, 45000)
        self.assertIs(type(budget), int)
        self.assertEqual(seen["cpu_threads"], 8)

    def test_non_integral_product_budget_is_refused(self) -> None:
        def classify(**_kwargs: object) -> object:
            return type("Profile", (), {"answer_p95_slo_ms": 45000.4})()

        with patch("hardware_profile.classify_hardware_tier", side_effect=classify):
            with self.assertRaises(MeasurementError) as caught:
                read_product_tier2_8thread_answer_budget_ms()
        self.assertIn("refusing to round", str(caught.exception))


class CommandTests(unittest.TestCase):
    def _run_main(self, argv: list[str], runner):
        buffer = io.BytesIO()
        error = io.StringIO()

        class _Out:
            def __init__(self) -> None:
                self.buffer = buffer

        with patch("measure_product_answers.observe_product_once", side_effect=runner), patch("sys.stdout", _Out()), patch(
            "sys.stderr", error
        ):
            code = main(argv)
        return code, buffer.getvalue(), error.getvalue()

    def test_arguments_are_rejected(self) -> None:
        for argv in (["--help"], ["--round"], ["--budget", "45"]):
            code, out, err = self._run_main(argv, lambda: valid_run())
            self.assertEqual(code, 2, argv)
            self.assertEqual(out, b"")
            self.assertIn("accepts no arguments", err)

    def test_conclusive_command_exits_0(self) -> None:
        code, out, err = self._run_main([], lambda: valid_run())
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        parsed = json.loads(out)
        self.assertEqual(parsed["verdict"], "CONCLUSIVE")
        self.assertEqual(parsed["observed"]["direct_answer"], True)
        self.assertEqual(parsed["observed"]["abstain"], True)
        self.assertEqual(parsed["observed"]["human_first_hold"], True)

    def test_inconclusive_command_exits_2_and_prints_both_runs(self) -> None:
        queued = [valid_run(human_first_hold=True), valid_run(human_first_hold=False)]
        code, out, err = self._run_main([], lambda queued=queued: queued.pop(0))
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        parsed = json.loads(out)
        self.assertEqual(parsed["verdict"], "INCONCLUSIVE")
        self.assertNotIn("observed", parsed)
        self.assertEqual(parsed["runs"][0]["human_first_hold"], True)
        self.assertEqual(parsed["runs"][1]["human_first_hold"], False)

    def test_probe_failure_exits_1_without_a_verdict(self) -> None:
        def runner() -> dict[str, object]:
            raise MeasurementError("direct_answer probe failed: RuntimeError")

        code, out, err = self._run_main([], runner)
        self.assertEqual(code, 1)
        self.assertEqual(out, b"")
        self.assertIn("direct_answer probe failed", err)
        self.assertNotIn("CONCLUSIVE", err)
        self.assertNotIn("INCONCLUSIVE", err)


class ProductBoundaryTests(unittest.TestCase):
    def test_measurer_source_does_not_call_round_or_divide_milliseconds(self) -> None:
        source = (ROOT / "scripts" / "measure_product_answers.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                self.assertNotEqual(name, "round")
        self.assertNotIn("/ 1000", source)
        self.assertNotIn("/1000", source)
        self.assertNotIn("35.0", source)
        self.assertNotIn("45.0", source)

    def test_tier2_product_line_and_dataset_file_stay_put(self) -> None:
        hardware = (ROOT / "scripts" / "hardware_profile.py").read_text(encoding="utf-8")
        self.assertEqual(hardware.count("answer_p95_slo_ms=35000.0 if cpu_threads >= 12 else 45000.0,"), 1)
        dataset = dataset_file()
        before = _sha256(dataset)
        hardware_before = _sha256(ROOT / "scripts" / "hardware_profile.py")
        code, out, err = self._live()
        self.assertEqual(_sha256(dataset), before)
        self.assertEqual(_sha256(ROOT / "scripts" / "hardware_profile.py"), hardware_before)
        self.assertEqual(err, "")
        self.assertEqual(code, 0)
        parsed = json.loads(out)
        self.assertEqual(parsed["verdict"], "CONCLUSIVE")
        self.assertEqual(parsed["accepted_tier2_answer_budget_s"], 35)
        self.assertEqual(parsed["tier2_answer_budget_proposal_s"], 45)
        self.assertEqual(parsed["tier2_answer_budget_proposal_status"], "unaccepted")
        self.assertEqual(parsed["runs"][0], parsed["runs"][1])
        self.assertEqual(parsed["observed"], parsed["runs"][0])
        self.assertEqual(parsed["observed"]["dataset_id"], "second-brain-retrieval-curated-90")
        self.assertEqual(parsed["observed"]["dataset_status"], "pending_owner_review")
        self.assertEqual(parsed["observed"]["direct_answer"], True)
        self.assertEqual(parsed["observed"]["abstain"], True)
        self.assertEqual(parsed["observed"]["human_first_hold"], True)
        self.assertEqual(parsed["observed"]["product_tier2_8thread_answer_budget_ms"], 45000)
        self.assertIs(type(parsed["observed"]["product_tier2_8thread_answer_budget_ms"]), int)

    def _live(self):
        buffer = io.BytesIO()
        error = io.StringIO()

        class _Out:
            def __init__(self) -> None:
                self.buffer = buffer

        with patch("sys.stdout", _Out()), patch("sys.stderr", error):
            code = main([])
        return code, buffer.getvalue(), error.getvalue()


if __name__ == "__main__":
    unittest.main()
