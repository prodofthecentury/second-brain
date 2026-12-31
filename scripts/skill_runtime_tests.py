# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Highest-spec tests for agent skill practice.

These tests call the public practice entry with a real notes index, a real
source audit, real workspace writes, and a real sandbox process. A matching
skill must return its procedure and the note bodies recall opened from disk.
Memory practice, empty recall, and over-cap calls must not reveal those steps.
"""

from __future__ import annotations

from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from notes_store import NotePaths, create_note, parse_note


def _dump(value: object) -> str:
    chunks: list[str] = []

    def walk(item: object) -> None:
        if isinstance(item, str):
            chunks.append(item)
        elif isinstance(item, dict):
            for key, nested in item.items():
                walk(key)
                walk(nested)
        elif isinstance(item, (list, tuple)):
            for nested in item:
                walk(nested)
        elif item is not None and not isinstance(item, (int, float, bool)):
            chunks.append(str(item))

    walk(value)
    return "\n".join(chunks)


class SkillRuntimePracticeTests(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        self._stack = ExitStack()
        self.addCleanup(self._stack.close)
        self.root = Path(self._stack.enter_context(tempfile.TemporaryDirectory()))
        self.brain = self.root / "brain"
        self.brain.mkdir()
        sec = self.root / "security"
        sec.mkdir()
        self._stack.enter_context(
            patch.dict(
                os.environ,
                {
                    "BRAIN_SECURITY_STATE_DIR": str(sec),
                    "BRAIN_HOST_POLICY_FILE": str(sec / "host-sharing-policy.json"),
                },
                clear=False,
            )
        )

    def _execution_text(self) -> str:
        log = self.brain / "7-agent" / "executions.jsonl"
        if not log.is_file():
            return ""
        return log.read_text(encoding="utf-8")

    def _owner_execution_log(self) -> Path:
        return self.brain / "0-raw" / "archive" / "skill-executions.jsonl"

    def _assert_hidden(self, payload: object, canary: str) -> None:
        self.assertNotIn(canary, _dump(payload))
        self.assertNotIn(canary, self._execution_text())

    def _note(self, title: str, body: str, *tags: str) -> dict[str, object]:
        return create_note(title, body, tags=tags, paths=NotePaths.for_brain(str(self.brain)))

    def test_matching_skill_runs_five_actions_and_returns_opened_note_bodies(self) -> None:
        from skill_runtime import install_agent_skill, practice, skill_success_count

        project = "project:plant"
        prefix = "isolation valve torque setting is recorded here. "
        original = prefix + ("padding " * 60) + "TAIL-STALE"
        saved = self._note("Valve torque", original, project)
        other = self._note(
            "Other plant valve",
            prefix + ("padding " * 60) + "OTHER-PROJECT-TAIL",
            "project:other",
        )
        note_path = Path(NotePaths.for_brain(str(self.brain)).notes_dir) / str(saved["filename"])
        note_path.write_text(
            note_path.read_text(encoding="utf-8").replace("TAIL-STALE", "TAIL-OPENED-FROM-DISK"),
            encoding="utf-8",
        )
        expected_body = parse_note(note_path.read_text(encoding="utf-8"), note_path.name)[1]
        expected_sha = hashlib.sha256(note_path.read_bytes()).hexdigest()
        self.assertIn("TAIL-OPENED-FROM-DISK", expected_body)
        self.assertNotIn("TAIL-STALE", expected_body)
        self.assertGreater(len(expected_body), 400)

        atom_name = f"audit-{hashlib.sha256(os.urandom(8)).hexdigest()[:10]}.md"
        atoms = self.brain / "2-atoms"
        atoms.mkdir()
        (atoms / atom_name).write_text("---\nreview_status: pending\n---\n\nmarker\n", encoding="utf-8")

        procedure = [
            "Recall the isolation valve torque note from the plant vault.",
            "Audit vault sources and keep the source report.",
            "Write the torque worksheet into the skill workspace.",
            "Assert the worksheet contains the torque canary.",
            "Transform the worksheet with sandbox Python.",
        ]
        sandbox = (
            "with open('worksheet.txt', 'r', encoding='utf-8') as handle:\n"
            "    text = handle.read()\n"
            "with open('result.txt', 'w', encoding='utf-8') as handle:\n"
            "    handle.write(text.upper())\n"
        )
        install_agent_skill(
            skill_id="valve-torque",
            title="Valve torque",
            trigger="rotate isolation valve",
            procedure=procedure,
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "isolation valve torque setting",
                    "n_results": 5,
                    "output_file": "recall.json",
                },
                {"action_type": "vault_audit", "audit_kind": "sources", "output_file": "sources.json"},
                {
                    "action_type": "workspace_write",
                    "rel_path": "worksheet.txt",
                    "content": "torque-canary-4c1e\n",
                },
                {
                    "action_type": "workspace_assert",
                    "rel_path": "worksheet.txt",
                    "op": "contains",
                    "expected": "torque-canary-4c1e",
                },
                {"action_type": "sandbox_python", "script_body": sandbox, "output_file": "result.txt"},
            ],
            brain_dir=str(self.brain),
            project=project,
            timeout_seconds=30,
        )

        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            depth=3,
            max_steps=8,
            max_seconds=600,
            project=project,
        )

        self.assertEqual(result["source"], "skill")
        self.assertTrue(result["success"])
        self.assertTrue(result["counted"])
        self.assertEqual(result["procedure"], procedure)
        self.assertEqual(result["depth"], 3)
        bodies = result["note_bodies"]
        self.assertEqual(len(bodies), 1)
        self.assertEqual(bodies[0]["filename"], saved["filename"])
        self.assertEqual(bodies[0]["body"], expected_body)
        self.assertEqual(bodies[0]["sha256"], expected_sha)
        self.assertIn("TAIL-OPENED-FROM-DISK", bodies[0]["body"])
        self.assertNotIn("TAIL-STALE", _dump(result))
        self.assertNotIn("OTHER-PROJECT-TAIL", _dump(result))
        self.assertNotEqual(other["filename"], bodies[0]["filename"])

        files = result["workspace_files"]
        self.assertEqual(files["worksheet.txt"], "torque-canary-4c1e\n")
        self.assertEqual(files["result.txt"], "TORQUE-CANARY-4C1E\n")
        self.assertIn("TAIL-OPENED-FROM-DISK", files["recall.json"])
        audit = json.loads(files["sources.json"])
        self.assertIn(atom_name, {row["atom_id"] for row in audit})
        self.assertEqual(
            [step["action_type"] for step in result["step_results"]],
            ["vault_recall", "vault_audit", "workspace_write", "workspace_assert", "sandbox_python"],
        )
        self.assertTrue(all(step["status"] == "ok" for step in result["step_results"]))
        self.assertEqual(skill_success_count("valve-torque", brain_dir=str(self.brain)), 1)
        execution = json.loads(self._execution_text())
        self.assertTrue(execution["counted"])
        self.assertEqual(execution["actions"], [
            "vault_recall",
            "vault_audit",
            "workspace_write",
            "workspace_assert",
            "sandbox_python",
        ])
        self.assertEqual(execution["opened_filenames"], [saved["filename"]])
        self.assertNotIn("procedure", execution)
        self.assertFalse(self._owner_execution_log().exists())

    def test_empty_recall_does_not_count_and_hides_the_procedure(self) -> None:
        from skill_runtime import install_agent_skill, practice, skill_success_count

        canary = "SECRET-PROCEDURE-empty-7f3a"
        install_agent_skill(
            skill_id="empty-recall",
            title="Empty recall",
            trigger="rotate isolation valve",
            procedure=[canary],
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "zzzz-absent-note-9f3a",
                    "n_results": 3,
                    "output_file": "recall.json",
                }
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(result["status"], "empty")
        self.assertFalse(result["success"])
        self.assertFalse(result["counted"])
        self.assertEqual(result["procedure"], [])
        self.assertEqual(result["note_bodies"], [])
        self.assertTrue(result["steps_withheld"])
        self.assertEqual(result["step_results"][0]["action_type"], "vault_recall")
        self.assertEqual(result["step_results"][0]["status"], "ok")
        self.assertEqual(result["step_results"][0]["result_count"], 0)
        self.assertEqual(skill_success_count("empty-recall", brain_dir=str(self.brain)), 0)
        self.assertIn("skill_status: agent_trial", (self.brain / "7-agent" / "skills" / "empty-recall.md").read_text())
        self._assert_hidden(result, canary)

    def test_practice_from_memory_does_not_reveal_steps(self) -> None:
        from skill_runtime import practice

        canary = "SECRET-PROCEDURE-memory-7f3a"
        memory_dir = self.brain / "7-agent" / "memory"
        memory_dir.mkdir(parents=True)
        (memory_dir / "valve-memory.md").write_text(
            "\n".join(
                [
                    "---",
                    "type: agent_memory",
                    "memory_type: procedural",
                    "episode_id: ep-valve",
                    "project: project:plant",
                    "---",
                    "",
                    "rotate isolation valve",
                    f"1. {canary}",
                    "2. Open the hidden bypass and count the turns.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(result["source"], "memory")
        self.assertEqual(result["status"], "practiced_from_memory")
        self.assertFalse(result["matched"])
        self.assertFalse(result["success"])
        self.assertEqual(result["procedure"], [])
        self.assertEqual(result["note_bodies"], [])
        self.assertTrue(result["steps_withheld"])
        self.assertEqual(result["memory_ids"], ["valve-memory.md"])
        self.assertNotIn("hidden bypass", _dump(result))
        self._assert_hidden(result, canary)
        self.assertEqual(self._execution_text(), "")

    def test_matching_skill_beats_memory_and_memory_text_stays_hidden(self) -> None:
        from skill_runtime import install_agent_skill, practice

        memory_canary = "SECRET-PROCEDURE-memory-beats-7f3a"
        memory_dir = self.brain / "7-agent" / "memory"
        memory_dir.mkdir(parents=True)
        (memory_dir / "valve-memory.md").write_text(
            "---\ntype: agent_memory\nmemory_type: procedural\nproject: project:plant\n---\n\n"
            f"rotate isolation valve\n1. {memory_canary}\n",
            encoding="utf-8",
        )
        body = "isolation valve torque setting stays on the posted card. OPENED-BODY-TOKEN"
        saved = self._note("Posted card", body, "project:plant")
        procedure = ["Recall the posted torque card."]
        install_agent_skill(
            skill_id="posted-card",
            title="Posted card",
            trigger="rotate isolation valve",
            procedure=procedure,
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "isolation valve torque setting",
                    "n_results": 3,
                    "output_file": "recall.json",
                }
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(result["source"], "skill")
        self.assertEqual(result["procedure"], procedure)
        self.assertEqual(result["note_bodies"][0]["filename"], saved["filename"])
        self.assertIn("OPENED-BODY-TOKEN", result["note_bodies"][0]["body"])
        self._assert_hidden(result, memory_canary)

    def test_depth_step_and_time_caps(self) -> None:
        from skill_runtime import SkillRuntimeCapError, install_agent_skill, practice, skill_success_count

        canary = "SECRET-PROCEDURE-depth-7f3a"
        self._note(
            "Depth note",
            "isolation valve torque setting for the depth check. DEPTH-OPENED-TOKEN",
            "project:plant",
        )
        install_agent_skill(
            skill_id="depth-recall",
            title="Depth recall",
            trigger="rotate isolation valve",
            procedure=[canary],
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "isolation valve torque setting",
                    "n_results": 2,
                    "output_file": "recall.json",
                }
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )
        allowed = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
            depth=3,
            max_steps=24,
            max_seconds=600,
        )
        self.assertTrue(allowed["success"])
        self.assertEqual(allowed["procedure"], [canary])
        self.assertIn("DEPTH-OPENED-TOKEN", allowed["note_bodies"][0]["body"])

        with self.assertRaises(SkillRuntimeCapError) as depth_ctx:
            practice(
                "Please rotate the isolation valve before the shift.",
                brain_dir=str(self.brain),
                project="project:plant",
                depth=4,
            )
        self.assertIn("cap 3", str(depth_ctx.exception))
        self.assertNotIn(canary, str(depth_ctx.exception))

        with self.assertRaises(SkillRuntimeCapError) as step_ctx:
            practice(
                "Please rotate the isolation valve before the shift.",
                brain_dir=str(self.brain),
                project="project:plant",
                max_steps=25,
            )
        self.assertIn("cap 24", str(step_ctx.exception))
        self.assertNotIn(canary, str(step_ctx.exception))

        with self.assertRaises(SkillRuntimeCapError) as time_ctx:
            practice(
                "Please rotate the isolation valve before the shift.",
                brain_dir=str(self.brain),
                project="project:plant",
                max_seconds=601,
            )
        self.assertIn("cap 600", str(time_ctx.exception))
        self.assertNotIn(canary, str(time_ctx.exception))

        cap_canary = "SECRET-PROCEDURE-cap-7f3a"
        writes = [
            {"action_type": "workspace_write", "rel_path": f"slot-{idx:02d}.txt", "content": f"slot-{idx:02d}\n"}
            for idx in range(24)
        ]
        install_agent_skill(
            skill_id="cap-writes",
            title="Cap writes",
            trigger="rotate isolation valve",
            procedure=[cap_canary] + [f"Write slot {idx:02d}." for idx in range(1, 24)],
            step_actions=writes,
            brain_dir=str(self.brain),
            project="project:plant",
        )
        before = self._execution_text()
        with self.assertRaises(SkillRuntimeCapError) as budget_ctx:
            practice(
                "Please rotate the isolation valve before the shift.",
                brain_dir=str(self.brain),
                project="project:plant",
                skill_id="cap-writes",
            )
        self.assertNotIn(cap_canary, str(budget_ctx.exception))
        self.assertEqual(self._execution_text(), before)

        ran = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
            max_steps=24,
            skill_id="cap-writes",
        )
        self.assertEqual(len(ran["step_results"]), 24)
        self.assertFalse(ran["counted"])
        self.assertEqual(ran["status"], "empty")
        self.assertEqual(ran["workspace_files"]["slot-23.txt"], "slot-23\n")
        self._assert_hidden(ran, cap_canary)
        self.assertEqual(skill_success_count("cap-writes", brain_dir=str(self.brain)), 0)

        with self.assertRaises(SkillRuntimeCapError):
            install_agent_skill(
                skill_id="too-many-steps",
                title="Too many",
                trigger="rotate isolation valve",
                procedure=[f"Step {idx}." for idx in range(25)],
                step_actions=[
                    {"action_type": "workspace_write", "rel_path": f"extra-{idx:02d}.txt", "content": "x\n"}
                    for idx in range(25)
                ],
                brain_dir=str(self.brain),
                project="project:plant",
            )
        self.assertFalse((self.brain / "7-agent" / "skills" / "too-many-steps.md").exists())

    def test_timeout_does_not_count_and_hides_the_procedure(self) -> None:
        from skill_runtime import install_agent_skill, practice, read_agent_skill_status

        canary = "SECRET-PROCEDURE-timeout-7f3a"
        install_agent_skill(
            skill_id="sleep-skill",
            title="Sleep",
            trigger="rotate isolation valve",
            procedure=[canary],
            step_actions=[{"action_type": "sandbox_python", "script_body": "import time\ntime.sleep(5)\n"}],
            brain_dir=str(self.brain),
            project="project:plant",
            timeout_seconds=30,
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
            max_seconds=1,
        )
        self.assertEqual(result["status"], "timed_out")
        self.assertFalse(result["success"])
        self.assertFalse(result["counted"])
        self.assertEqual(result["procedure"], [])
        self.assertEqual(read_agent_skill_status("sleep-skill", brain_dir=str(self.brain)), "agent_suspended")
        self._assert_hidden(result, canary)

    def test_failed_assert_rolls_back_and_suspends_without_revealing_steps(self) -> None:
        from skill_runtime import install_agent_skill, practice, read_agent_skill_status, skill_success_count

        canary = "SECRET-PROCEDURE-rollback-7f3a"
        install_agent_skill(
            skill_id="rollback-skill",
            title="Rollback",
            trigger="rotate isolation valve",
            procedure=[canary, "Check the worksheet."],
            step_actions=[
                {"action_type": "workspace_write", "rel_path": "worksheet.txt", "content": "alpha-keep\n"},
                {
                    "action_type": "workspace_assert",
                    "rel_path": "worksheet.txt",
                    "op": "contains",
                    "expected": "missing-token",
                },
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(result["status"], "failed_rolled_back")
        self.assertFalse(result["success"])
        self.assertNotIn("alpha-keep", _dump(result))
        self.assertEqual(read_agent_skill_status("rollback-skill", brain_dir=str(self.brain)), "agent_suspended")
        self.assertEqual(skill_success_count("rollback-skill", brain_dir=str(self.brain)), 0)
        self._assert_hidden(result, canary)

        again = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(again["source"], "none")
        self.assertEqual(again["procedure"], [])
        self._assert_hidden(again, canary)
        self.assertEqual(self._execution_text().count("\n"), 1)

    def test_three_opened_recalls_activate_and_empty_does_not_advance_the_streak(self) -> None:
        from skill_runtime import install_agent_skill, practice, read_agent_skill_status, skill_success_count

        self._note(
            "Streak note",
            "isolation valve torque setting for the streak. STREAK-OPENED-TOKEN",
            "project:plant",
        )
        install_agent_skill(
            skill_id="streak-recall",
            title="Streak",
            trigger="rotate isolation valve",
            procedure=["Recall the streak note."],
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "isolation valve torque setting",
                    "n_results": 2,
                    "output_file": "recall.json",
                }
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )
        install_agent_skill(
            skill_id="streak-empty",
            title="Streak empty",
            trigger="rotate isolation valve extra empty",
            procedure=["SECRET-PROCEDURE-streak-empty-7f3a"],
            step_actions=[
                {
                    "action_type": "vault_recall",
                    "query": "zzzz-streak-absent",
                    "n_results": 1,
                    "output_file": "empty.json",
                }
            ],
            brain_dir=str(self.brain),
            project="project:plant",
        )

        def run_hit() -> dict:
            return practice(
                "Please rotate the isolation valve before the shift.",
                brain_dir=str(self.brain),
                project="project:plant",
                skill_id="streak-recall",
            )

        first = run_hit()
        self.assertTrue(first["success"])
        self.assertIn("STREAK-OPENED-TOKEN", first["note_bodies"][0]["body"])
        self.assertEqual(skill_success_count("streak-recall", brain_dir=str(self.brain)), 1)
        self.assertEqual(read_agent_skill_status("streak-recall", brain_dir=str(self.brain)), "agent_trial")

        empty = practice(
            "Please rotate the isolation valve extra empty before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
            skill_id="streak-empty",
        )
        self.assertEqual(empty["status"], "empty")
        self.assertFalse(empty["counted"])
        self._assert_hidden(empty, "SECRET-PROCEDURE-streak-empty-7f3a")
        self.assertEqual(skill_success_count("streak-recall", brain_dir=str(self.brain)), 1)

        second = run_hit()
        third = run_hit()
        self.assertTrue(second["success"])
        self.assertTrue(third["success"])
        self.assertEqual(skill_success_count("streak-recall", brain_dir=str(self.brain)), 3)
        self.assertEqual(read_agent_skill_status("streak-recall", brain_dir=str(self.brain)), "agent_active")
        self.assertEqual(skill_success_count("streak-empty", brain_dir=str(self.brain)), 0)
        skill_text = (self.brain / "7-agent" / "skills" / "streak-recall.md").read_text(encoding="utf-8")
        self.assertIn("skill_status: agent_active", skill_text)

    def test_owner_store_and_promotion_stay_closed(self) -> None:
        from executable_skills import ExecutableSkillValidationError, promote_playbook_to_executable_skill
        from skill_runtime import practice

        canary = "SECRET-PROCEDURE-owner-store-7f3a"
        owner = self.brain / "6-skills"
        owner.mkdir()
        (owner / "owner-valve.md").write_text(
            f"---\ntype: executable_skill\nskill_status: active\n---\n\nrotate isolation valve\n1. {canary}\n",
            encoding="utf-8",
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            project="project:plant",
        )
        self.assertEqual(result["source"], "none")
        self._assert_hidden(result, canary)

        with self.assertRaises(ExecutableSkillValidationError) as ctx:
            promote_playbook_to_executable_skill(
                skill_id="agent-boundary",
                playbook_id="agent-boundary",
                expected_playbook_sha256="a" * 64,
                step_actions=[{"action_type": "vault_audit", "audit_kind": "sources", "output_file": "a.json"}],
                actor="agent_runtime:planner",
                brain_dir=str(self.brain),
            )
        self.assertIn("human owner", str(ctx.exception))

    def test_nonmatching_skill_does_not_run_or_reveal_steps(self) -> None:
        from skill_runtime import install_agent_skill, practice

        canary = "SECRET-PROCEDURE-nonmatch-7f3a"
        install_agent_skill(
            skill_id="sourdough",
            title="Sourdough",
            trigger="bake sourdough loaf",
            procedure=[canary],
            step_actions=[
                {"action_type": "workspace_write", "rel_path": "loaf.txt", "content": "crumb\n"},
            ],
            brain_dir=str(self.brain),
        )
        result = practice(
            "Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
            skill_id="sourdough",
        )
        from executable_skills import execute_agent_skill

        wrapped = execute_agent_skill(
            "sourdough",
            agent_id="agent_runtime:practice",
            run_id="run-wrap",
            goal="Please rotate the isolation valve before the shift.",
            brain_dir=str(self.brain),
        )
        self.assertEqual(wrapped["source"], "none")
        self._assert_hidden(wrapped, canary)
        self.assertEqual(result["source"], "none")
        self.assertEqual(result["procedure"], [])
        self.assertNotIn("crumb", _dump(result))
        self._assert_hidden(result, canary)
        self.assertEqual(self._execution_text(), "")

    def test_subprocess_skill_is_rejected_before_execution(self) -> None:
        from executable_skills import ExecutableSkillValidationError
        from skill_runtime import install_agent_skill

        canary = "SECRET-PROCEDURE-subprocess-7f3a"
        with self.assertRaises(ExecutableSkillValidationError) as ctx:
            install_agent_skill(
                skill_id="subprocess-skill",
                title="Subprocess",
                trigger="rotate isolation valve",
                procedure=[canary],
                step_actions=[{"action_type": "sandbox_python", "script_body": "import subprocess\nsubprocess.call(['echo'])\n"}],
                brain_dir=str(self.brain),
            )
        self.assertNotIn(canary, str(ctx.exception))
        self.assertFalse((self.brain / "7-agent" / "skills" / "subprocess-skill.md").exists())
        self.assertEqual(self._execution_text(), "")
        self.assertFalse(self._owner_execution_log().exists())


if __name__ == "__main__":
    unittest.main()
