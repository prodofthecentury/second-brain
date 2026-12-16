# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Highest-spec contract for what a learning or completion task shows the human.

The product may show the human their own draft and one pointed-question slot.
It hides the vault procedure until the critique step. A completion task shows
the skill steps. These tests lock that surface. They do not score retrieval,
choose an inference mode, check vault paths, or run the measure harness.
"""

from __future__ import annotations

import ast
import io
import json
import subprocess
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from task_surfacing import (  # noqa: E402
    SurfacingContractError,
    main,
    present_to_human,
    render_human_card,
)


PROCEDURE = (
    "VAULT-PROCEDURE-ALPHA-7f3a",
    "VAULT-PROCEDURE-BETA-91c0",
)
SKILL_STEPS = (
    "SKILL-STEP-ONE-aa11",
    "SKILL-STEP-TWO-bb22",
)
DRAFT = "  HUMAN-DRAFT-exact\nkeep this line"
QUESTION = "POINTED-QUESTION-only-slot"
SECRETS = PROCEDURE + SKILL_STEPS

LEARNING_ATTEMPT_KEYS = frozenset(
    {
        "task_kind",
        "step",
        "human_draft",
        "pointed_question_slots",
        "pointed_question",
        "shows_vault_procedure",
        "shows_skill_steps",
    }
)
LEARNING_CRITIQUE_KEYS = LEARNING_ATTEMPT_KEYS | frozenset({"vault_procedure"})
COMPLETION_KEYS = frozenset(
    {
        "task_kind",
        "step",
        "skill_steps",
        "pointed_question_slots",
        "shows_vault_procedure",
        "shows_skill_steps",
    }
)


def _payload(**overrides) -> dict:
    payload = {
        "kind": "learning",
        "step": "attempt",
        "human_draft": DRAFT,
        "pointed_question": QUESTION,
        "vault_procedure": list(PROCEDURE),
        "skill_steps": list(SKILL_STEPS),
    }
    payload.update(overrides)
    return payload


def _blob(payload: dict) -> tuple[dict, str, str]:
    shown = present_to_human(payload)
    public = shown.public_payload()
    card = render_human_card(shown)
    encoded = "\n".join(
        (
            json.dumps(public, ensure_ascii=False),
            json.dumps(public),
            card,
            repr(shown),
        )
    )
    return public, card, encoded


class LearningTaskSurfacingContractTests(unittest.TestCase):
    def test_learning_attempt_shows_exact_draft_and_one_question_slot(self) -> None:
        public, card, _encoded = _blob(_payload())

        self.assertEqual(public["task_kind"], "learning")
        self.assertEqual(public["step"], "attempt")
        self.assertEqual(public["human_draft"], DRAFT)
        self.assertEqual(public["pointed_question_slots"], 1)
        self.assertEqual(public["pointed_question"], QUESTION)
        self.assertIsInstance(public["pointed_question"], str)
        self.assertEqual(public["shows_vault_procedure"], False)
        self.assertEqual(public["shows_skill_steps"], False)
        self.assertEqual(set(public), LEARNING_ATTEMPT_KEYS)
        self.assertEqual(card.splitlines().count("Your draft:"), 1)
        self.assertEqual(card.splitlines().count("Pointed question:"), 1)
        self.assertIn(DRAFT, card)
        self.assertIn(QUESTION, card)
        self.assertLess(card.index("Your draft:"), card.index("Pointed question:"))

    def test_learning_attempt_hides_vault_procedure_and_skill_steps(self) -> None:
        public, card, encoded = _blob(_payload())

        self.assertNotIn("vault_procedure", public)
        self.assertNotIn("skill_steps", public)
        self.assertNotIn("Vault procedure:", card)
        self.assertNotIn("Skill steps:", card)
        for secret in SECRETS:
            self.assertNotIn(secret, encoded)

    def test_multiline_question_still_occupies_one_slot(self) -> None:
        question = "first line of the only question\nsecond line, still one slot"
        public, card, _encoded = _blob(_payload(pointed_question=question))

        self.assertEqual(public["pointed_question_slots"], 1)
        self.assertEqual(public["pointed_question"], question)
        self.assertEqual(card.splitlines().count("Pointed question:"), 1)
        self.assertIn(question, card)

    def test_missing_draft_and_question_show_empty_slots_not_the_procedure(self) -> None:
        payload = _payload()
        del payload["human_draft"]
        del payload["pointed_question"]
        public, card, encoded = _blob(payload)

        self.assertEqual(public["human_draft"], "")
        self.assertEqual(public["pointed_question"], "")
        self.assertEqual(public["pointed_question_slots"], 1)
        self.assertEqual(card.splitlines().count("Your draft:"), 1)
        self.assertEqual(card.splitlines().count("Pointed question:"), 1)
        for secret in SECRETS:
            self.assertNotIn(secret, encoded)

    def test_null_draft_and_question_show_empty_slots(self) -> None:
        public, _card, encoded = _blob(_payload(human_draft=None, pointed_question=None))

        self.assertEqual(public["human_draft"], "")
        self.assertEqual(public["pointed_question"], "")
        self.assertEqual(public["pointed_question_slots"], 1)
        for secret in PROCEDURE:
            self.assertNotIn(secret, encoded)

    def test_human_draft_is_not_rewritten_when_it_quotes_the_procedure(self) -> None:
        draft = f"I guessed wrong:\n{PROCEDURE[0]}"
        public, card, _encoded = _blob(_payload(human_draft=draft, pointed_question=""))

        self.assertEqual(public["human_draft"], draft)
        self.assertEqual(card.count(PROCEDURE[0]), 1)
        self.assertNotIn("vault_procedure", public)
        self.assertNotIn("Vault procedure:", card)
        self.assertNotIn(PROCEDURE[1], card)

    def test_question_may_quote_one_procedure_line_without_opening_the_procedure(self) -> None:
        public, card, _encoded = _blob(
            _payload(human_draft="my own words", pointed_question=PROCEDURE[0])
        )

        self.assertEqual(public["pointed_question"], PROCEDURE[0])
        self.assertEqual(card.count(PROCEDURE[0]), 1)
        self.assertNotIn("vault_procedure", public)
        self.assertNotIn(PROCEDURE[1], json.dumps(public) + card)

    def test_critique_reveals_procedure_in_order_and_keeps_draft_and_one_slot(self) -> None:
        public, card, encoded = _blob(_payload(step="critique"))

        self.assertEqual(public["step"], "critique")
        self.assertEqual(public["human_draft"], DRAFT)
        self.assertEqual(public["pointed_question_slots"], 1)
        self.assertEqual(public["pointed_question"], QUESTION)
        self.assertEqual(public["shows_vault_procedure"], True)
        self.assertEqual(public["shows_skill_steps"], False)
        self.assertEqual(public["vault_procedure"], list(PROCEDURE))
        self.assertEqual(set(public), LEARNING_CRITIQUE_KEYS)
        self.assertNotIn("skill_steps", public)
        self.assertIn("Vault procedure:", card)
        self.assertNotIn("Skill steps:", card)
        self.assertLess(card.index("Your draft:"), card.index("Pointed question:"))
        self.assertLess(card.index("Pointed question:"), card.index("Vault procedure:"))
        procedure_block = card.split("Vault procedure:", 1)[1]
        self.assertIn("1. " + PROCEDURE[0], procedure_block)
        self.assertIn("2. " + PROCEDURE[1], procedure_block)
        self.assertLess(procedure_block.index(PROCEDURE[0]), procedure_block.index(PROCEDURE[1]))
        for secret in SKILL_STEPS:
            self.assertNotIn(secret, encoded)

    def test_critique_preserves_duplicate_and_blank_procedure_lines(self) -> None:
        procedure = ["  same step", "  same step", ""]
        public, card, _encoded = _blob(_payload(step="critique", vault_procedure=procedure))

        self.assertEqual(public["vault_procedure"], procedure)
        self.assertEqual(card.count("1.   same step"), 1)
        self.assertIn("2.   same step", card)
        self.assertIn("3. ", card)

    def test_critique_of_an_empty_procedure_does_not_substitute_skill_steps(self) -> None:
        public, card, encoded = _blob(_payload(step="critique", vault_procedure=[]))

        self.assertEqual(public["vault_procedure"], [])
        self.assertEqual(public["shows_vault_procedure"], True)
        self.assertNotIn("skill_steps", public)
        self.assertIn("Vault procedure:", card)
        self.assertNotIn("Skill steps:", card)
        for secret in SKILL_STEPS:
            self.assertNotIn(secret, encoded)

    def test_procedure_order_follows_the_vault_not_a_sort(self) -> None:
        procedure = [PROCEDURE[1], PROCEDURE[0]]
        public, card, _encoded = _blob(_payload(step="critique", vault_procedure=procedure))

        self.assertEqual(public["vault_procedure"], procedure)
        self.assertLess(card.index(PROCEDURE[1]), card.index(PROCEDURE[0]))

    def test_completion_shows_skill_steps_in_order_and_no_learning_slots(self) -> None:
        public, card, encoded = _blob(
            _payload(kind="completion", step="work", human_draft=DRAFT, pointed_question=QUESTION)
        )

        self.assertEqual(public["task_kind"], "completion")
        self.assertEqual(public["step"], "work")
        self.assertEqual(public["skill_steps"], list(SKILL_STEPS))
        self.assertEqual(public["shows_skill_steps"], True)
        self.assertEqual(public["shows_vault_procedure"], False)
        self.assertEqual(public["pointed_question_slots"], 0)
        self.assertEqual(set(public), COMPLETION_KEYS)
        self.assertNotIn("human_draft", public)
        self.assertNotIn("pointed_question", public)
        self.assertNotIn("vault_procedure", public)
        self.assertEqual(card.splitlines().count("Skill steps:"), 1)
        self.assertIn("1. " + SKILL_STEPS[0], card)
        self.assertIn("2. " + SKILL_STEPS[1], card)
        self.assertLess(card.index(SKILL_STEPS[0]), card.index(SKILL_STEPS[1]))
        for hidden in ("Your draft:", "Pointed question:", "Vault procedure:", DRAFT, QUESTION, *PROCEDURE):
            self.assertNotIn(hidden, encoded)

    def test_completion_keeps_duplicate_skill_steps_and_exact_spacing(self) -> None:
        steps = ["  indented", "  indented"]
        public, card, _encoded = _blob(
            _payload(kind="completion", step="work", skill_steps=steps, vault_procedure=list(PROCEDURE))
        )

        self.assertEqual(public["skill_steps"], steps)
        self.assertIn("1.   indented", card)
        self.assertIn("2.   indented", card)
        for secret in PROCEDURE:
            self.assertNotIn(secret, card)
            self.assertNotIn(secret, json.dumps(public))

    def test_empty_skill_steps_do_not_fall_back_to_the_vault_procedure(self) -> None:
        public, card, encoded = _blob(
            _payload(kind="completion", step="work", skill_steps=[], human_draft=DRAFT)
        )

        self.assertEqual(public["skill_steps"], [])
        self.assertEqual(public["shows_skill_steps"], True)
        self.assertIn("Skill steps:", card)
        self.assertNotIn("Vault procedure:", card)
        for secret in (*PROCEDURE, DRAFT):
            self.assertNotIn(secret, encoded)

    def test_returned_payload_cannot_be_used_to_smuggle_steps_back_in(self) -> None:
        shown = present_to_human(_payload())
        public = shown.public_payload()
        public["vault_procedure"] = list(PROCEDURE)
        public["skill_steps"] = list(SKILL_STEPS)
        again = shown.public_payload()
        card = render_human_card(shown)

        self.assertNotIn("vault_procedure", again)
        self.assertNotIn("skill_steps", again)
        for secret in SECRETS:
            self.assertNotIn(secret, json.dumps(again) + card)

    def test_presenting_does_not_mutate_the_caller_payload(self) -> None:
        payload = _payload()
        snapshot = json.dumps(payload)
        present_to_human(payload)
        self.assertEqual(json.dumps(payload), snapshot)

    def test_a_list_of_questions_is_rejected_without_revealing_the_procedure(self) -> None:
        payload = _payload(pointed_question=[QUESTION, PROCEDURE[0]])
        with self.assertRaises(SurfacingContractError) as caught:
            present_to_human(payload)

        self.assertNotIn(PROCEDURE[0], str(caught.exception))
        self.assertNotIn(PROCEDURE[1], repr(caught.exception))
        self.assertNotIn(SKILL_STEPS[0], str(caught.exception))

    def test_a_second_question_field_is_rejected_without_revealing_its_value(self) -> None:
        payload = _payload(pointed_questions=[QUESTION, PROCEDURE[0]])
        with self.assertRaises(SurfacingContractError) as caught:
            present_to_human(payload)

        self.assertIn("pointed_questions", str(caught.exception))
        for secret in SECRETS:
            self.assertNotIn(secret, str(caught.exception))
            self.assertNotIn(secret, repr(caught.exception))

    def test_unknown_kind_and_step_fail_closed_without_echoing_secrets(self) -> None:
        cases = (
            _payload(kind="Learning"),
            _payload(kind="completion", step="critique"),
            _payload(step="work"),
            _payload(step="Critique"),
            _payload(step=PROCEDURE[0]),
            _payload(kind=PROCEDURE[0]),
            _payload(vault_procedure=PROCEDURE[0]),
            _payload(skill_steps=SKILL_STEPS[0]),
            _payload(human_draft=["not", "a", "draft"]),
            {"kind": "learning", "step": "attempt", "solution": PROCEDURE[0]},
        )
        for payload in cases:
            with self.subTest(payload=sorted(payload)):
                with self.assertRaises(SurfacingContractError) as caught:
                    present_to_human(payload)
                text = str(caught.exception) + repr(caught.exception)
                for secret in SECRETS:
                    self.assertNotIn(secret, text)

    def test_missing_learning_step_does_not_default_to_critique(self) -> None:
        payload = _payload()
        del payload["step"]
        with self.assertRaises(SurfacingContractError) as caught:
            present_to_human(payload)
        self.assertNotIn(PROCEDURE[0], str(caught.exception))

    def test_surfacing_module_does_not_import_other_product_lanes(self) -> None:
        source = (ROOT / "scripts" / "task_surfacing.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.add(node.module.split(".", 1)[0])
        forbidden = {
            "recall",
            "streaming_chat",
            "answer_policy",
            "evaluate_answers",
            "evaluate_retrieval",
            "evaluation_dataset",
            "sota_benchmark",
            "scale_benchmark",
            "live_third_party_benchmark",
            "config",
            "cognitive_core",
            "cross_encoder",
            "vector_store",
        }
        self.assertTrue(forbidden.isdisjoint(imported))

    def test_product_command_shows_the_same_human_surface(self) -> None:
        attempt = _product_task(_payload())
        critique = _product_task(_payload(step="critique"), json_out=True)
        completion = _product_task(_payload(kind="completion", step="work"))
        refused = _product_task(_payload(step=PROCEDURE[0]), expect_ok=False)

        self.assertIn(DRAFT, attempt.stdout)
        self.assertIn(QUESTION, attempt.stdout)
        self.assertNotIn("Vault procedure:", attempt.stdout)
        for secret in SECRETS:
            self.assertNotIn(secret, attempt.stdout)
            self.assertNotIn(secret, attempt.stderr)

        critique_payload = json.loads(critique.stdout)
        self.assertEqual(critique_payload["vault_procedure"], list(PROCEDURE))
        self.assertEqual(critique_payload["pointed_question_slots"], 1)
        self.assertNotIn(SKILL_STEPS[0], critique.stdout)

        self.assertIn("1. " + SKILL_STEPS[0], completion.stdout)
        self.assertIn("2. " + SKILL_STEPS[1], completion.stdout)
        for secret in (*PROCEDURE, DRAFT, QUESTION):
            self.assertNotIn(secret, completion.stdout)

        self.assertEqual(refused.returncode, 2)
        self.assertEqual(refused.stdout, "")
        self.assertIn("surfacing_contract:", refused.stderr)
        for secret in SECRETS:
            self.assertNotIn(secret, refused.stderr)

    def test_cli_card_and_json_follow_the_same_contract(self) -> None:
        attempt = _payload()
        critique = _payload(step="critique")
        completion = _payload(kind="completion", step="work")

        attempt_card = _run_cli(attempt)
        critique_card = _run_cli(critique)
        completion_card = _run_cli(completion)
        attempt_json = json.loads(_run_cli(attempt, json_out=True))
        critique_json = json.loads(_run_cli(critique, json_out=True))
        completion_json = json.loads(_run_cli(completion, json_out=True))

        self.assertIn(DRAFT, attempt_card)
        self.assertIn(QUESTION, attempt_card)
        self.assertNotIn("Vault procedure:", attempt_card)
        for secret in SECRETS:
            self.assertNotIn(secret, attempt_card)
        self.assertEqual(set(attempt_json), LEARNING_ATTEMPT_KEYS)
        self.assertEqual(attempt_json["pointed_question_slots"], 1)

        self.assertIn("Vault procedure:", critique_card)
        self.assertIn(PROCEDURE[0], critique_card)
        self.assertNotIn(SKILL_STEPS[0], critique_json_blob(critique_json, critique_card))
        self.assertEqual(critique_json["vault_procedure"], list(PROCEDURE))

        self.assertIn("Skill steps:", completion_card)
        self.assertIn(SKILL_STEPS[0], completion_card)
        self.assertEqual(completion_json["skill_steps"], list(SKILL_STEPS))
        self.assertEqual(completion_json["pointed_question_slots"], 0)
        for secret in PROCEDURE:
            self.assertNotIn(secret, completion_card)
            self.assertNotIn(secret, json.dumps(completion_json))

    def test_cli_contract_error_exits_without_printing_secrets(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["--payload", json.dumps(_payload(step=PROCEDURE[0]))])
        self.assertEqual(code, 2)
        combined = stdout.getvalue() + stderr.getvalue()
        for secret in SECRETS:
            self.assertNotIn(secret, combined)
        self.assertIn("surfacing_contract:", stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")


def _product_task(payload: dict, *, json_out: bool = False, expect_ok: bool = True) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "task.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        argv = [sys.executable, str(ROOT / "second_brain" / "cli.py"), "task"]
        if json_out:
            argv.append("--json")
        argv.append(str(path))
        completed = subprocess.run(
            argv,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    if expect_ok and completed.returncode != 0:
        raise AssertionError(f"second-brain task exit {completed.returncode}: {completed.stderr}")
    return completed


def critique_json_blob(payload: dict, card: str) -> str:
    return json.dumps(payload) + card


def _run_cli(payload: dict, *, json_out: bool = False) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "task.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        argv = [str(path)]
        if json_out:
            argv.insert(0, "--json")
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)
        if code != 0:
            raise AssertionError(f"cli exit {code}: {stderr.getvalue()}")
        return stdout.getvalue()


if __name__ == "__main__":
    unittest.main()
