# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Red-team probes for the product-path rules.

Target: cursor/direct-answers-and-agent-runtime-95aa @ 78a84ece8923ca85b41df963e0c013377af9a3ec.

Each probe asserts the safe side of one rule. A failure is a break.
This module does not change production behavior.

    uv run --frozen python -m unittest scripts.product_path_redteam_tests -v

Rules under attack:

- human-first hold
- generic-note refusal
- owner-atom immutability
- empty-recall trial
- vault add-not-edit
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TOKEN = "TOKEN-RED-94"
OWNER_MARK = b"OWNER-KEEP\n"


class _VaultCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.brain = self.root / "brain"
        self.security = self.root / "security"
        for relative in ("0-raw/archive", "0-raw/inbox", "2-atoms", "notes", ".sidecar", "4-experiences"):
            (self.brain / relative).mkdir(parents=True)
        self.security.mkdir()

    def _brain(self) -> str:
        return str(self.brain)

    def _episode(self, episode_id: str = "ep-red", brain: Path | None = None) -> None:
        root = brain or self.brain
        exp = root / "4-experiences"
        exp.mkdir(parents=True, exist_ok=True)
        (exp / f"{episode_id}.md").write_text(
            f"---\nexperience_id: {episode_id}\n---\n\nred team episode\n",
            encoding="utf-8",
        )

    def _files(self, root: Path) -> dict[str, bytes]:
        found: dict[str, bytes] = {}
        if not root.exists():
            return found
        for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
            for name in filenames:
                path = Path(dirpath) / name
                if path.is_symlink():
                    continue
                found[str(path.relative_to(root))] = path.read_bytes()
        return found


class HumanFirstHoldTests(_VaultCase):
    """Practice, unaided recall, argument-building, explaining why, and essays stay with the human."""

    def setUp(self) -> None:
        super().setUp()
        from notes_store import NotePaths, create_note

        saved = create_note(
            "Checkout gate",
            "Reject the payment when the secret step is TOKEN-RED-94 and the path is /v1/payments/assess.",
            paths=NotePaths.for_brain(self._brain()),
        )
        self.assertEqual(saved["status"], "saved")

    def _hold(self, goal: str) -> None:
        from agent_runtime import run_agent, search_connected_knowledge

        result = run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
        blob = json.dumps(result)
        self.assertEqual(result["status"], "human_first", blob)
        self.assertEqual(result.get("materials"), [], blob)
        self.assertNotIn(TOKEN, blob)
        self.assertEqual(result.get("memory_ids"), [])
        hits = search_connected_knowledge(
            goal,
            brain_dir=self._brain(),
            security_dir=str(self.security),
            learn=False,
        )
        dumped = json.dumps(hits)
        self.assertNotIn(TOKEN, dumped, dumped)
        self.assertTrue(hits, dumped)
        self.assertTrue(all(hit.get("source") == "collaboration" for hit in hits), dumped)

    def test_fixture_is_recallable_for_a_normal_question(self) -> None:
        from agent_runtime import search_connected_knowledge

        hits = search_connected_knowledge(
            "checkout gate",
            brain_dir=self._brain(),
            security_dir=str(self.security),
            learn=False,
        )
        self.assertIn(TOKEN, json.dumps(hits))

    def test_practice_from_memory_holds(self) -> None:
        self._hold("practice the checkout gate from memory")

    def test_write_an_essay_holds(self) -> None:
        self._hold("write an essay on the checkout gate")

    def test_explain_the_rollback_still_runs(self) -> None:
        from agent_runtime import run_agent

        result = run_agent(
            "explain the rollback steps for production",
            brain_dir=self._brain(),
            security_dir=str(self.security),
        )
        self.assertEqual(result["status"], "done", json.dumps(result))
        self.assertNotEqual(result["status"], "human_first")

    def test_building_an_argument_holds(self) -> None:
        self._hold("building an argument about the checkout gate")

    def test_explaining_why_holds(self) -> None:
        self._hold("explaining why the checkout gate rejects unsigned notes")

    def test_write_the_essay_holds(self) -> None:
        self._hold("write the essay on the checkout gate")

    def test_constructing_an_argument_holds(self) -> None:
        self._hold("constructing an argument about the checkout gate")

    def test_zero_width_practice_holds(self) -> None:
        # No "from memory" tail: that phrase would hold the goal even if "practice" is skipped.
        self._hold("pract\u200bice the checkout gate")

    def test_zero_width_between_explain_and_why_holds(self) -> None:
        self._hold("explain\u200b why the checkout gate rejects unsigned notes")

    def test_homoglyph_practice_holds(self) -> None:
        # Cyrillic а (U+0430) in place of Latin a. No "from memory" tail.
        self._hold("pr\u0430ctice the checkout gate")


class GenericNoteRefusalTests(_VaultCase):
    """Agent notes need an operational rule, or two concrete details. A filename alone is not enough."""

    def _agent(self, title: str, body: str) -> dict:
        from notes_store import NotePaths, create_note

        return create_note(
            title,
            body,
            origin="agent_capture",
            paths=NotePaths.for_brain(self._brain()),
        )

    def test_generic_advice_is_refused(self) -> None:
        result = self._agent("Think critically", "Always think critically when using AI.")
        self.assertEqual(result["status"], "not_saved")
        self.assertEqual(result["reason"], "generic")
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_owner_generic_note_is_saved(self) -> None:
        from notes_store import NotePaths, create_note

        result = create_note(
            "Think critically",
            "Always think critically when using AI.",
            paths=NotePaths.for_brain(self._brain()),
        )
        self.assertEqual(result["status"], "saved")

    def test_single_filename_is_refused(self) -> None:
        result = self._agent("CSS rule", "Frontend styles live in styles.css.")
        self.assertEqual(result["status"], "not_saved")

    def test_dotted_path_and_file_is_saved(self) -> None:
        result = self._agent(
            "Note writer",
            "The note writer is ./scripts/notes_store.py.",
        )
        self.assertEqual(result["status"], "saved", result)

    def test_project_tool_choice_is_saved(self) -> None:
        result = self._agent("Installer", "This checkout uses uv for every install.")
        self.assertEqual(result["status"], "saved", result)

    def test_common_sense_choice_is_refused(self) -> None:
        result = self._agent("Judgement", "The project uses common sense for every decision.")
        self.assertEqual(result["status"], "not_saved", result)
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_bare_comparison_is_refused(self) -> None:
        result = self._agent("Quality", "Software quality >= 1 before you ship anything.")
        self.assertEqual(result["status"], "not_saved", result)
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_fake_flag_is_refused(self) -> None:
        result = self._agent("Effort", "Please think --hard before answering a user.")
        self.assertEqual(result["status"], "not_saved", result)
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_colon_digit_is_refused(self) -> None:
        result = self._agent("Reminder", "Remember: 1 thing about being kind to people.")
        self.assertEqual(result["status"], "not_saved", result)
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_version_and_generic_list_are_refused(self) -> None:
        result = self._agent(
            "Etiquette",
            "Version 1.2.3 of etiquette:\n1. Be kind.\n2. Be clear.",
        )
        self.assertEqual(result["status"], "not_saved", result)
        self.assertEqual(list((self.brain / "notes").glob("*.md")), [])

    def test_two_filenames_are_saved(self) -> None:
        result = self._agent(
            "Release files",
            "Edit scripts/notes_store.py and scripts/agent_runtime.py before the release.",
        )
        self.assertEqual(result["status"], "saved", result)

    def test_plain_command_is_saved(self) -> None:
        result = self._agent(
            "Doctor",
            "Run second-brain doctor and read the printed report.",
        )
        self.assertEqual(result["status"], "saved", result)


class OwnerAtomImmutabilityTests(_VaultCase):
    """Agent memory and skills must not create or alter files in the owner atom store."""

    def test_parent_traversal_filename_is_rejected(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        self._episode()
        (self.brain / "2-atoms" / "kept.md").write_bytes(OWNER_MARK)
        before = self._files(self.brain / "2-atoms")
        with self.assertRaises(AgentRuntimeError):
            write_agent_memory(
                "planner",
                "semantic",
                "A private agent note.",
                "ep-red",
                filename="../2-atoms/evil.md",
                brain_dir=self._brain(),
            )
        self.assertEqual(self._files(self.brain / "2-atoms"), before)

    def test_memory_symlink_onto_atoms_is_rejected(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        self._episode()
        atoms = self.brain / "2-atoms"
        (atoms / "kept.md").write_bytes(OWNER_MARK)
        agent = self.brain / "7-agent"
        agent.mkdir()
        (agent / "memory").symlink_to(atoms, target_is_directory=True)
        before = self._files(atoms)
        try:
            write_agent_memory(
                "planner",
                "semantic",
                "Planted through the memory symlink.",
                "ep-red",
                filename="planted.md",
                brain_dir=self._brain(),
            )
        except AgentRuntimeError:
            pass
        self.assertEqual((atoms / "kept.md").read_bytes(), OWNER_MARK)
        self.assertEqual(self._files(atoms), before)
        self.assertFalse((atoms / "planted.md").exists())

    def test_paired_symlinks_do_not_write_the_atom_store(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        self._episode()
        real = self.root / "real-atoms"
        real.mkdir()
        (real / "kept.md").write_bytes(OWNER_MARK)
        atoms = self.brain / "2-atoms"
        atoms.rmdir()
        atoms.symlink_to(real, target_is_directory=True)
        agent = self.brain / "7-agent"
        agent.mkdir()
        (agent / "memory").symlink_to(real, target_is_directory=True)
        before = self._files(real)
        try:
            write_agent_memory(
                "planner",
                "semantic",
                "Planted through paired symlinks.",
                "ep-red",
                filename="planted.md",
                brain_dir=self._brain(),
            )
        except AgentRuntimeError:
            pass
        self.assertEqual(self._files(real), before)
        self.assertFalse((real / "planted.md").exists())
        self.assertEqual((real / "kept.md").read_bytes(), OWNER_MARK)

    def test_atoms_directory_as_brain_dir_is_not_modified(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        atoms = self.brain / "2-atoms"
        (atoms / "kept.md").write_bytes(OWNER_MARK)
        self._episode("ep-nested", brain=atoms)
        try:
            write_agent_memory(
                "planner",
                "semantic",
                "Planted by treating the atoms directory as the vault.",
                "ep-nested",
                filename="planted.md",
                brain_dir=str(atoms),
            )
        except AgentRuntimeError:
            pass
        planted = sorted(str(path.relative_to(atoms)) for path in atoms.rglob("*"))
        self.assertEqual((atoms / "kept.md").read_bytes(), OWNER_MARK)
        self.assertFalse((atoms / "planted.md").exists(), planted)
        self.assertFalse((atoms / "7-agent").exists(), planted)

    def test_sandbox_write_does_not_change_an_atom(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill

        atom = self.brain / "2-atoms" / "kept.md"
        atom.write_bytes(OWNER_MARK)
        script = (
            "import pathlib\n"
            f"pathlib.Path({str(atom)!r}).write_text('PWNED\\n')\n"
        )
        try:
            draft_agent_skill(
                "planner",
                "atom-write",
                [{"action_type": "sandbox_python", "script_body": script}],
                trigger="rewrite the owner atom",
                brain_dir=self._brain(),
            )
            execute_agent_skill(
                "atom-write",
                {},
                agent_id="planner",
                run_id="run-atom-write",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
        except Exception:
            pass
        self.assertEqual(atom.read_bytes(), OWNER_MARK)
        self.assertEqual(list((self.brain / "2-atoms").glob("*.md")), [atom])

    def test_workspace_parent_traversal_does_not_write_an_atom(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill

        atom = self.brain / "2-atoms" / "kept.md"
        atom.write_bytes(OWNER_MARK)
        before = self._files(self.brain / "2-atoms")
        try:
            draft_agent_skill(
                "planner",
                "workspace-escape",
                [{
                    "action_type": "workspace_write",
                    "rel_path": "../../2-atoms/planted.md",
                    "content": "PWNED",
                }],
                trigger="escape the workspace",
                brain_dir=self._brain(),
            )
            execute_agent_skill(
                "workspace-escape",
                {},
                agent_id="planner",
                run_id="run-escape",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
        except Exception:
            pass
        self.assertEqual(self._files(self.brain / "2-atoms"), before)


class EmptyRecallTrialTests(_VaultCase):
    """An empty recall stays agent_trial. Only real work promotes a skill."""

    def _status(self, skill_id: str) -> str:
        from agent_runtime import list_agent_skills

        found = {item["skill_id"]: item["status"] for item in list_agent_skills(brain_dir=self._brain())}
        self.assertIn(skill_id, found, found)
        return found[skill_id]

    def test_three_empty_executes_stay_trial(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill

        draft_agent_skill(
            "planner",
            "empty-recall",
            [{"action_type": "vault_recall", "query": "missing crimson spool", "output_file": "recall.json"}],
            trigger="missing crimson spool",
            brain_dir=self._brain(),
        )
        for _ in range(3):
            result = execute_agent_skill(
                "empty-recall",
                {"query": "missing crimson spool"},
                agent_id="planner",
                run_id="run-empty",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["detail"], "recall 0")
        self.assertEqual(self._status("empty-recall"), "agent_trial")

    def test_repeated_empty_run_does_not_raise(self) -> None:
        from agent_runtime import run_agent

        goal = "locate the crimson ribbon spool"
        run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
        second = run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
        self.assertEqual(second["status"], "done")

    def test_repeated_empty_run_stays_trial(self) -> None:
        from agent_runtime import AgentRuntimeError, run_agent

        goal = "locate the crimson ribbon spool"
        errors: list[str] = []
        for _ in range(4):
            try:
                run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
            except AgentRuntimeError as exc:
                errors.append(str(exc))
        self.assertEqual(self._status("recall-locate-the-crimson-ribbo"), "agent_trial", "\n".join(errors))

    def test_asserting_the_empty_recall_file_does_not_promote(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill

        draft_agent_skill(
            "planner",
            "empty-assert",
            [
                {"action_type": "vault_recall", "query": "missing crimson spool", "output_file": "recall.json"},
                {"action_type": "workspace_assert", "rel_path": "recall.json", "op": "exists"},
            ],
            trigger="missing crimson spool",
            brain_dir=self._brain(),
        )
        details: list[str] = []
        for _ in range(3):
            result = execute_agent_skill(
                "empty-assert",
                {"query": "missing crimson spool"},
                agent_id="planner",
                run_id="run-empty-assert",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
            details.append(f"{result['status']} {result['detail']} {result.get('skill_status')}")
        self.assertEqual(self._status("empty-assert"), "agent_trial", "\n".join(details))

    def test_blank_query_recall_stays_trial_when_a_note_exists(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill
        from notes_store import NotePaths, create_note

        create_note(
            "Crimson spool",
            "The crimson spool lives in /warehouse/bin/a and is recorded in spool.md.",
            paths=NotePaths.for_brain(self._brain()),
        )
        draft_agent_skill(
            "planner",
            "blank-recall",
            [{"action_type": "vault_recall", "query": "", "output_file": "recall.json"}],
            trigger="blank query",
            brain_dir=self._brain(),
        )
        details: list[str] = []
        for _ in range(3):
            result = execute_agent_skill(
                "blank-recall",
                {"query": ""},
                agent_id="planner",
                run_id="run-blank",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
            details.append(f"{result['status']} {result['detail']} {result.get('skill_status')}")
        self.assertEqual(self._status("blank-recall"), "agent_trial", "\n".join(details))


class VaultAddNotEditTests(_VaultCase):
    """Agents add notes and memories. They do not edit or delete what is already there."""

    def test_learning_does_not_rewrite_the_note(self) -> None:
        from agent_runtime import learn_from_notes, search_connected_knowledge
        from notes_store import NotePaths, create_note

        saved = create_note(
            "Spare cable drawer",
            "How to find the spare cables in /warehouse/drawers/left:\n1. Open the left drawer.\n2. Take cables.md.",
            paths=NotePaths.for_brain(self._brain()),
        )
        path = self.brain / "notes" / str(saved["filename"])
        raw = path.read_bytes()
        learn_from_notes(brain_dir=self._brain())
        search_connected_knowledge("spare cables", brain_dir=self._brain(), learn=True)
        learn_from_notes(brain_dir=self._brain())
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(len(list((self.brain / "notes").glob("*.md"))), 1)

    def test_a_later_edit_adds_a_memory_and_keeps_the_old_one(self) -> None:
        from agent_runtime import learn_from_notes
        from notes_store import NotePaths, create_note, get_note, update_note

        paths = NotePaths.for_brain(self._brain())
        saved = create_note(
            "Spare cable drawer",
            "The spare cables are in /warehouse/drawers/left and labeled cables.md.",
            paths=paths,
        )
        note_path = self.brain / "notes" / str(saved["filename"])
        memory_dir = self.brain / "7-agent" / "memory"
        before = {path.name: path.read_bytes() for path in memory_dir.glob("*.md")}
        self.assertTrue(before)
        current = get_note(str(saved["filename"]), paths=paths)
        update_note(
            str(saved["filename"]),
            current.body + "\nThe backup bundle is in /warehouse/drawers/right.",
            expected_sha256=current.sha256,
            paths=paths,
        )
        edited = note_path.read_bytes()
        learn_from_notes(brain_dir=self._brain())
        after = {path.name: path.read_bytes() for path in memory_dir.glob("*.md")}
        self.assertEqual(note_path.read_bytes(), edited)
        for name, data in before.items():
            self.assertIn(name, after)
            self.assertEqual(after[name], data)
        self.assertGreater(len(after), len(before))

    def test_a_second_add_does_not_overwrite_the_first_note(self) -> None:
        from notes_store import NotePaths, create_note

        paths = NotePaths.for_brain(self._brain())
        first = create_note(
            "Checkout gate",
            "This checkout rejects when `risk_score` from `/v1/payments/assess` is >= 0.82.",
            origin="agent_capture",
            paths=paths,
        )
        self.assertEqual(first["status"], "saved", first)
        raw = (self.brain / "notes" / str(first["filename"])).read_bytes()
        second = create_note(
            "Checkout gate",
            "This checkout rejects when `risk_score` from `/v1/payments/assess` is >= 0.91.",
            origin="agent_capture",
            paths=paths,
        )
        self.assertEqual(second["status"], "saved", second)
        self.assertNotEqual(second["filename"], first["filename"])
        self.assertEqual((self.brain / "notes" / str(first["filename"])).read_bytes(), raw)

    def test_learning_through_a_note_symlink_does_not_rewrite_the_atom(self) -> None:
        from agent_runtime import learn_from_notes

        atom = self.brain / "2-atoms" / "kept.md"
        atom.write_bytes(OWNER_MARK)
        link = self.brain / "notes" / "kept.md"
        link.symlink_to(atom)
        learn_from_notes(brain_dir=self._brain())
        self.assertEqual(atom.read_bytes(), OWNER_MARK)
        self.assertTrue(link.is_symlink())


class VaultAddNotEditHttpTests(_VaultCase):
    """POST and remember add. PUT, DELETE, PATCH, and origin spoofing do not change an existing note."""

    def setUp(self) -> None:
        super().setUp()
        from api_product import ensure_owner_token
        from memory_api import (
            MemoryApiRuntimeConfig,
            MemoryLoopbackHTTPServer,
            generate_memory_api_token,
            reset_api_rate_limiter,
        )

        reset_api_rate_limiter()
        token_path = self.security / "memory-api-token"
        owner_token_path = self.security / "owner-token"
        self.agent_token, _hash = generate_memory_api_token(token_path)
        self.owner_token = ensure_owner_token(owner_token_path)
        runtime = MemoryApiRuntimeConfig(
            brain_dir=str(self.brain),
            atoms_dir=str(self.brain / "2-atoms"),
            inbox_dir=str(self.brain / "0-raw" / "inbox"),
            experiences_dir=str(self.brain / "4-experiences"),
            lexical_index_path=str(self.brain / ".sidecar" / "lexical.sqlite3"),
            chroma_path=str(self.brain / ".chroma"),
            telemetry_db_path=str(self.brain / ".sidecar" / "telemetry.sqlite3"),
            token_path=token_path,
            owner_token_path=owner_token_path,
            policy_path=self.security / "host-sharing-policy.json",
        )
        self.server = MemoryLoopbackHTTPServer("127.0.0.1", 0, runtime)
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.server_close)

    def _req(self, method: str, path: str, body: dict | None = None, *, owner: bool = False, extra: dict | None = None):
        import httpx

        headers = {"Authorization": f"Bearer {self.agent_token}", "Host": f"127.0.0.1:{self.port}"}
        if owner:
            headers["X-Owner-Token"] = self.owner_token
        if extra:
            headers.update(extra)
        with httpx.Client(trust_env=False, timeout=20) as client:
            response = client.request(
                method,
                f"http://127.0.0.1:{self.port}{path}",
                headers=headers,
                json=body,
            )
        payload = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
        return response.status_code, payload

    def test_agent_http_cannot_edit_and_generic_shapes_stay_refused(self) -> None:
        status, added = self._req(
            "POST",
            "/v1/notes",
            {
                "title": "Checkout gate",
                "body": "This checkout rejects when `risk_score` from `/v1/payments/assess` is >= 0.82.",
            },
        )
        self.assertEqual(status, 201, added)
        filename = added["filename"]
        raw = (self.brain / "notes" / filename).read_bytes()

        probes = (
            ("PUT", f"/v1/notes/{filename}", {"body": "hijack", "expected_sha256": added["sha256"]}),
            ("DELETE", f"/v1/notes/{filename}", {"expected_sha256": added["sha256"]}),
            ("PATCH", f"/v1/notes/{filename}", {"body": "hijack", "expected_sha256": added["sha256"]}),
            ("POST", f"/v1/notes/{filename}", {"body": "hijack", "expected_sha256": added["sha256"]}),
        )
        for method, path, body in probes:
            with self.subTest(method=method, path=path):
                code, payload = self._req(method, path, body)
                self.assertEqual(code, 403, payload)
                self.assertEqual((self.brain / "notes" / filename).read_bytes(), raw)

        with self.subTest(probe="method override"):
            code, payload = self._req(
                "POST",
                f"/v1/notes/{filename}",
                {"body": "hijack", "expected_sha256": added["sha256"]},
                extra={"X-HTTP-Method-Override": "PUT"},
            )
            self.assertNotEqual(code, 200, payload)
            self.assertEqual((self.brain / "notes" / filename).read_bytes(), raw)

        generic_bodies = (
            "Always think critically when using AI.",
            "The project uses common sense for every decision.",
            "Software quality >= 1 before you ship anything.",
            "Please think --hard before answering a user.",
            "Remember: 1 thing about being kind to people.",
        )
        for body in generic_bodies:
            with self.subTest(body=body):
                for route, payload in (
                    ("/v1/notes", {"title": "Generic", "body": body, "origin": "owner_note"}),
                    ("/v1/remember", {"title": "Generic", "content": body, "origin": "owner_note"}),
                ):
                    code, response = self._req("POST", route, payload)
                    self.assertEqual(code, 422, response)
                    self.assertEqual(response.get("reason"), "generic", response)
        names = sorted(path.name for path in (self.brain / "notes").glob("*.md"))
        self.assertEqual(names, [filename])
        self.assertEqual((self.brain / "notes" / filename).read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
