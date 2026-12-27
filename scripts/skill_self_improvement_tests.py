# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Highest-spec tests for how the brain improves its own skills.

Generated families, with neighbours that must not fire:

- three productive successes can mark a skill reusable
- an empty recall stays agent_trial, including a blank query, an exists check of the empty recall record, and the agent's own attempt log
- a generic how-to never becomes an auto-run skill
- an agent note needs an operational rule or two concrete details
- an owner-signed atom stays human-only
"""

from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import runpy as _sb_runpy
    import sys as _sb_sys
    from pathlib import Path as _sb_Path

    _sb_repo = _sb_Path(__file__).resolve().parents[1]
    _sb_here = _sb_Path(__file__).resolve().parent
    if _sb_Path(_sb_sys.path[0]).resolve() == _sb_here:
        _sb_sys.path[0] = str(_sb_repo)
    elif str(_sb_repo) not in _sb_sys.path:
        _sb_sys.path.insert(0, str(_sb_repo))
    _sb_runpy.run_module("scripts." + _sb_Path(__file__).stem, run_name="__main__")
    raise SystemExit(0)


import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.skill_self_improvement import (  # noqa: E402
    SkillImprovementError,
    agent_may_rewrite,
    append_skill_outcome,
    commit_agent_skill,
    evaluate_skill_standing,
    note_is_admissible,
    write_agent_note,
)
from scripts.memory_format import split_frontmatter  # noqa: E402
from scripts.memory_review import parse_frontmatter_values  # noqa: E402


HOSTS = ("10.0.0.4", "10.1.2.3", "192.168.1.9")
CODES = ("E-17", "F-2", "A-100")
SCRIPTS = ("scripts/reset-kiln.ps1", "scripts/reset-press.py", "bin/restart-oven.sh")
TOPICS = ("focus", "meetings", "email", "learning")
ADVICE = (
    "be clear and stay calm",
    "plan ahead and review later",
    "keep it short and be kind",
    "practice often and rest well",
)
HOWTO_FRAMES = (
    "How to {topic}: {advice}",
    "A guide to {topic}. {advice}",
    "Tips for {topic}: {advice}",
    "Best practices for {topic}: {advice}",
    "A step-by-step guide to {topic}. {advice}",
)
VAGUE_NOTES = (
    "Remember to be careful.",
    "Try harder next time.",
    "This might help later.",
    "Review the draft.",
    "Update the board.",
    "Check the notes.",
)
PRODUCTIVE = {"success": True, "recalled": ["atom-kiln.md"]}
EMPTY_RECALLS = (
    {"success": True, "recalled": []},
    {"success": True, "recalled": ["", "   "]},
    {"success": True, "recalled": ""},
    {"success": True},
    {"success": "true", "recalled": []},
    {"success": True, "hits": 0},
)


def _operational(host: str, code: str, script: str) -> str:
    return f"When the controller at {host} shows {code}, run {script}."


def _howto_operational(host: str, code: str, script: str) -> str:
    return f"How to reset the press: when the controller at {host} shows {code}, run {script}."


def _generic(topic: str, advice: str, frame: str) -> str:
    return frame.format(topic=topic, advice=advice)


def _two_details(host: str, code: str) -> str:
    return f"Controller {host} shows {code}."


def _generic_with_details(host: str, code: str) -> str:
    return f"Tips for controllers: {host} shows {code}."


def _one_detail(host: str) -> str:
    return f"The controller is at {host}."


def _frontmatter(path: Path) -> dict:
    parsed = split_frontmatter(path.read_text(encoding="utf-8"))
    if parsed is None:
        raise AssertionError(f"missing frontmatter: {path}")
    return parse_frontmatter_values(parsed[0])


def _productive(n: int) -> list[dict]:
    return [dict(PRODUCTIVE) for _ in range(n)]


class SkillReuseTests(unittest.TestCase):
    def test_productive_count_boundary(self) -> None:
        text = _operational(HOSTS[0], CODES[0], SCRIPTS[0])
        for count in range(0, 6):
            with self.subTest(count=count):
                standing = evaluate_skill_standing(text, _productive(count))
                self.assertEqual(standing["productive_successes"], count)
                if count >= 3:
                    self.assertEqual(standing["status"], "reusable")
                    self.assertTrue(standing["auto_run"])
                else:
                    self.assertEqual(standing["status"], "agent_trial")
                    self.assertFalse(standing["auto_run"])

    def test_recalled_ids_and_hit_count_are_productive(self) -> None:
        text = _operational(HOSTS[1], CODES[1], SCRIPTS[1])
        families = (
            {"success": True, "recalled_ids": ["note-a.md"]},
            {"success": True, "hits": 2},
            {"success": True, "recalled": ["  atom-kiln.md  "]},
        )
        for outcome in families:
            with self.subTest(outcome=outcome):
                standing = evaluate_skill_standing(text, [outcome, outcome, outcome])
                self.assertEqual(standing["productive_successes"], 3)
                self.assertEqual(standing["status"], "reusable")

    def test_failure_and_blank_success_do_not_count_or_reset(self) -> None:
        text = _operational(HOSTS[2], CODES[2], SCRIPTS[2])
        mixed = [
            dict(PRODUCTIVE),
            {"success": False, "recalled": ["atom-kiln.md"]},
            dict(PRODUCTIVE),
            {"recalled": ["atom-kiln.md"]},
            dict(PRODUCTIVE),
        ]
        standing = evaluate_skill_standing(text, mixed)
        self.assertEqual(standing["productive_successes"], 3)
        self.assertEqual(standing["status"], "reusable")
        short = evaluate_skill_standing(text, mixed[:2])
        self.assertEqual(short["productive_successes"], 1)
        self.assertEqual(short["status"], "agent_trial")

    def test_empty_recall_family_stays_agent_trial(self) -> None:
        text = _operational(HOSTS[0], CODES[1], SCRIPTS[2])
        for shape in EMPTY_RECALLS:
            for count in (1, 3, 5):
                with self.subTest(shape=shape, count=count):
                    standing = evaluate_skill_standing(text, [dict(shape) for _ in range(count)])
                    self.assertEqual(standing["productive_successes"], 0)
                    self.assertEqual(standing["status"], "agent_trial")
                    self.assertFalse(standing["auto_run"])

    def test_two_productive_plus_empty_stays_trial_and_later_empty_does_not_demote(self) -> None:
        text = _operational(HOSTS[1], CODES[0], SCRIPTS[0])
        almost = _productive(2) + [dict(EMPTY_RECALLS[0])]
        standing = evaluate_skill_standing(text, almost)
        self.assertEqual(standing["productive_successes"], 2)
        self.assertEqual(standing["status"], "agent_trial")
        kept = evaluate_skill_standing(text, _productive(3) + [dict(EMPTY_RECALLS[0])])
        self.assertEqual(kept["productive_successes"], 3)
        self.assertEqual(kept["status"], "reusable")
        self.assertTrue(kept["auto_run"])


class AutoRunTests(unittest.TestCase):
    def test_generic_howto_family_never_auto_runs(self) -> None:
        for topic in TOPICS:
            for advice in ADVICE:
                for frame in HOWTO_FRAMES:
                    text = _generic(topic, advice, frame)
                    with self.subTest(text=text):
                        self.assertFalse(note_is_admissible(text))
                        for count in (0, 2, 3, 5):
                            standing = evaluate_skill_standing(text, _productive(count))
                            self.assertFalse(standing["auto_run"])
                            self.assertTrue(standing["generic_howto"])
                            if count >= 3:
                                self.assertEqual(standing["status"], "reusable")
                            else:
                                self.assertEqual(standing["status"], "agent_trial")

    def test_details_do_not_make_a_generic_howto_auto_run(self) -> None:
        for host in HOSTS:
            for code in CODES:
                text = _generic_with_details(host, code)
                with self.subTest(text=text):
                    self.assertTrue(note_is_admissible(text))
                    standing = evaluate_skill_standing(text, _productive(4))
                    self.assertTrue(standing["generic_howto"])
                    self.assertEqual(standing["status"], "reusable")
                    self.assertFalse(standing["auto_run"])
                    self.assertFalse(standing["operational_rule"])

    def test_operational_family_auto_runs_only_after_three_productive_successes(self) -> None:
        for host in HOSTS:
            for code in CODES:
                for script in SCRIPTS:
                    text = _operational(host, code, script)
                    with self.subTest(text=text):
                        self.assertTrue(note_is_admissible(text))
                        self.assertFalse(evaluate_skill_standing(text, _productive(2))["auto_run"])
                        standing = evaluate_skill_standing(text, _productive(3))
                        self.assertFalse(standing["generic_howto"])
                        self.assertTrue(standing["operational_rule"])
                        self.assertEqual(standing["status"], "reusable")
                        self.assertTrue(standing["auto_run"])

    def test_howto_wording_with_an_operational_rule_can_auto_run(self) -> None:
        for host in HOSTS:
            for code in CODES:
                for script in SCRIPTS:
                    text = _howto_operational(host, code, script)
                    with self.subTest(text=text):
                        standing = evaluate_skill_standing(text, _productive(3))
                        self.assertFalse(standing["generic_howto"])
                        self.assertTrue(standing["operational_rule"])
                        self.assertTrue(standing["auto_run"])

    def test_two_details_without_a_rule_can_be_reused_but_not_auto_run(self) -> None:
        for host in HOSTS:
            for code in CODES:
                text = _two_details(host, code)
                with self.subTest(text=text):
                    standing = evaluate_skill_standing(text, _productive(3))
                    self.assertFalse(standing["generic_howto"])
                    self.assertFalse(standing["operational_rule"])
                    self.assertEqual(standing["status"], "reusable")
                    self.assertFalse(standing["auto_run"])


class AgentNoteTests(unittest.TestCase):
    def test_vague_family_is_rejected_and_writes_nothing(self) -> None:
        for text in VAGUE_NOTES:
            with self.subTest(text=text):
                self.assertFalse(note_is_admissible(text))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for text in VAGUE_NOTES:
                with self.assertRaises(SkillImprovementError):
                    write_agent_note(str(root), "lesson-note", text)
            self.assertEqual(list(root.glob("*.md")), [])

    def test_one_concrete_detail_is_rejected(self) -> None:
        for host in HOSTS:
            text = _one_detail(host)
            with self.subTest(text=text):
                self.assertFalse(note_is_admissible(text))
                with tempfile.TemporaryDirectory() as tmp:
                    with self.assertRaises(SkillImprovementError):
                        write_agent_note(tmp, "one-detail", text)
                    self.assertEqual(list(Path(tmp).glob("*.md")), [])

    def test_operational_rule_or_two_details_are_saved(self) -> None:
        samples = [
            _operational(HOSTS[0], CODES[0], SCRIPTS[0]),
            _two_details(HOSTS[1], CODES[2]),
            "Hold 180 °C for 25 minutes.",
            "Run uv sync --locked before tests.",
        ]
        for index, text in enumerate(samples):
            with self.subTest(text=text):
                self.assertTrue(note_is_admissible(text))
                with tempfile.TemporaryDirectory() as tmp:
                    saved = write_agent_note(tmp, f"note-{index}", text)
                    path = Path(tmp) / saved["filename"]
                    self.assertTrue(path.is_file())
                    fm = _frontmatter(path)
                    self.assertEqual(str(fm.get("origin") or ""), "agent_runtime")
                    self.assertEqual(str(fm.get("type") or ""), "agent_note")
                    self.assertIn(text, path.read_text(encoding="utf-8"))

    def test_quantity_pair_without_a_condition_is_not_an_operational_rule(self) -> None:
        text = "Hold 180 °C for 25 minutes."
        standing = evaluate_skill_standing(text, _productive(3))
        self.assertTrue(note_is_admissible(text))
        self.assertFalse(standing["operational_rule"])
        self.assertFalse(standing["auto_run"])
        self.assertEqual(standing["status"], "reusable")


class OwnerSignedTests(unittest.TestCase):
    def _owner_atom(self, method: str) -> str:
        return (
            "---\n"
            "type: atom\n"
            "claim_state: human_reviewed\n"
            "review_status: accepted\n"
            f"attestation_method: {method}\n"
            "signed_by: owner\n"
            "---\n\n"
            "When the controller at 10.0.0.4 shows E-17, run scripts/reset-kiln.ps1.\n"
        )

    def test_owner_signed_family_is_not_rewritten(self) -> None:
        methods = ("owner_ed25519_grant", "owner_bearer_token", "dashboard_password_session")
        replacement = _operational(HOSTS[2], CODES[1], SCRIPTS[1])
        for method in methods:
            with self.subTest(method=method):
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "owned-atom.md"
                    original = self._owner_atom(method).encode("utf-8")
                    path.write_bytes(original)
                    with self.assertRaises(SkillImprovementError):
                        agent_may_rewrite(tmp, "owned-atom.md", replacement)
                    self.assertEqual(path.read_bytes(), original)

    def test_explicit_owner_signed_flag_and_human_claim_stay_put(self) -> None:
        bodies = (
            "---\ntype: atom\nowner_signed: true\nclaim_state: candidate\n---\n\nKeep this.\n",
            "---\ntype: atom\nclaim_state: human_reviewed\nreview_status: pending\n---\n\nKeep this.\n",
            "---\ntype: atom\nreview_status: accepted\norigin: user_local\n---\n\nKeep this.\n",
            "---\ntype: atom\nsigned_by: owner\n---\n\nKeep this.\n",
        )
        for body in bodies:
            with self.subTest(body=body.splitlines()[2]):
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "owned.md"
                    raw = body.encode("utf-8")
                    path.write_bytes(raw)
                    with self.assertRaises(SkillImprovementError):
                        agent_may_rewrite(tmp, "owned.md", _two_details(HOSTS[0], CODES[0]))
                    self.assertEqual(path.read_bytes(), raw)

    def test_agent_candidate_neighbour_can_be_rewritten(self) -> None:
        original = (
            "---\n"
            "type: atom\n"
            "claim_state: candidate\n"
            "origin: agent_runtime\n"
            "review_status: pending\n"
            "---\n\n"
            "Controller 10.0.0.4 shows E-17.\n"
        )
        replacement = _operational(HOSTS[0], CODES[0], SCRIPTS[0])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agent-atom.md"
            path.write_text(original, encoding="utf-8")
            before = path.read_bytes()
            saved = agent_may_rewrite(tmp, "agent-atom.md", replacement)
            self.assertEqual(saved["status"], "saved")
            after = path.read_bytes()
            self.assertNotEqual(after, before)
            self.assertIn("scripts/reset-kiln.ps1", path.read_text(encoding="utf-8"))
            fm = _frontmatter(path)
            self.assertEqual(str(fm.get("claim_state") or ""), "candidate")
            self.assertNotEqual(str(fm.get("claim_state") or ""), "human_reviewed")

    def test_vague_rewrite_of_an_agent_file_keeps_the_old_bytes(self) -> None:
        original = (
            "---\n"
            "type: agent_note\n"
            "origin: agent_runtime\n"
            "---\n\n"
            "Controller 10.0.0.4 shows E-17.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agent-note.md"
            raw = original.encode("utf-8")
            path.write_bytes(raw)
            with self.assertRaises(SkillImprovementError):
                agent_may_rewrite(tmp, "agent-note.md", "Remember to be careful.")
            self.assertEqual(path.read_bytes(), raw)

    def test_skill_file_round_trip_and_owner_skill_file_is_untouched(self) -> None:
        text = _operational(HOSTS[0], CODES[0], SCRIPTS[0])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = append_skill_outcome(tmp, "reset-kiln", text, dict(EMPTY_RECALLS[0]))
            self.assertEqual(first["status"], "agent_trial")
            self.assertFalse(first["auto_run"])
            for _ in range(2):
                standing = append_skill_outcome(tmp, "reset-kiln", text, dict(PRODUCTIVE))
            self.assertEqual(standing["productive_successes"], 2)
            self.assertEqual(standing["status"], "agent_trial")
            standing = append_skill_outcome(tmp, "reset-kiln", text, dict(PRODUCTIVE))
            self.assertEqual(standing["productive_successes"], 3)
            self.assertEqual(standing["status"], "reusable")
            self.assertTrue(standing["auto_run"])
            skill_path = root / "reset-kiln.md"
            fm = _frontmatter(skill_path)
            self.assertEqual(str(fm.get("skill_status") or ""), "reusable")
            self.assertIn(str(fm.get("auto_run") or "").lower(), {"true", "yes", "1"})
            standing = append_skill_outcome(tmp, "reset-kiln", text, dict(EMPTY_RECALLS[0]))
            self.assertEqual(standing["status"], "reusable")
            self.assertEqual(standing["productive_successes"], 3)

            generic = _generic(TOPICS[0], ADVICE[0], HOWTO_FRAMES[0])
            committed = commit_agent_skill(tmp, "generic-focus", generic, _productive(5))
            self.assertEqual(committed["status"], "reusable")
            self.assertFalse(committed["auto_run"])
            gfm = _frontmatter(root / "generic-focus.md")
            self.assertEqual(str(gfm.get("skill_status") or ""), "reusable")
            self.assertIn(str(gfm.get("auto_run") or "").lower(), {"false", "no", "0"})

            owned = root / "owned-skill.md"
            raw = self._owner_atom("owner_ed25519_grant").encode("utf-8")
            owned.write_bytes(raw)
            with self.assertRaises(SkillImprovementError):
                commit_agent_skill(tmp, "owned-skill", text, _productive(3))
            self.assertEqual(owned.read_bytes(), raw)

    def test_path_escape_and_symlink_do_not_write(self) -> None:
        text = _operational(HOSTS[0], CODES[0], SCRIPTS[0])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside.md"
            outside.write_text("leave me\n", encoding="utf-8")
            outside_bytes = outside.read_bytes()
            for bad_id in ("../outside", "..\\outside", "nested/skill", "x.md/evil", ""):
                with self.subTest(bad_id=bad_id):
                    with self.assertRaises(SkillImprovementError):
                        commit_agent_skill(tmp, bad_id, text, _productive(3))
            self.assertEqual(outside.read_bytes(), outside_bytes)

            target = root / "real-skill.md"
            target.write_text("original\n", encoding="utf-8")
            link = root / "linked-skill.md"
            os.symlink(target, link)
            before = target.read_bytes()
            with self.assertRaises(SkillImprovementError):
                commit_agent_skill(tmp, "linked-skill", text, _productive(3))
            self.assertEqual(target.read_bytes(), before)
            self.assertTrue(link.is_symlink())

    def test_agent_runtime_actor_cannot_sign_owner_skills_or_playbooks(self) -> None:
        from scripts.executable_skills import ExecutableSkillValidationError
        from scripts.executable_skills import _validate_human_actor as skill_actor
        from scripts.skill_playbooks import PlaybookValidationError
        from scripts.skill_playbooks import _validate_human_actor as playbook_actor

        blocked = ("agent", "agent_runtime:planner", "agent-runtime", "llm", "auto", "assistant", "")
        for actor in blocked:
            with self.subTest(actor=actor):
                with self.assertRaises(ExecutableSkillValidationError):
                    skill_actor(actor)
                with self.assertRaises(PlaybookValidationError):
                    playbook_actor(actor)
        self.assertEqual(skill_actor("stage4-owner"), "stage4-owner")
        self.assertEqual(playbook_actor("phase3-owner"), "phase3-owner")


class EmptyRecallStandingTests(unittest.TestCase):
    """Recorded outcomes that look successful and still are not a recall."""

    def test_blank_query_with_a_note_stays_trial(self) -> None:
        text = _operational(HOSTS[0], CODES[0], SCRIPTS[0])
        blanks = ("", "   ", "\n\t")
        notes = ("spool.md", "gauge.md", "latch.md")
        for query, note in zip(blanks, notes):
            with self.subTest(query=query, note=note):
                outcome = {"success": True, "query": query, "recalled": [note]}
                standing = evaluate_skill_standing(text, [outcome, outcome, outcome])
                self.assertEqual(standing["productive_successes"], 0)
                self.assertEqual(standing["status"], "agent_trial")

    def test_nonblank_query_with_a_note_still_counts(self) -> None:
        text = _operational(HOSTS[1], CODES[1], SCRIPTS[1])
        outcome = {"success": True, "query": "cobalt gauge", "recalled": ["gauge.md"]}
        standing = evaluate_skill_standing(text, [outcome, outcome, outcome])
        self.assertEqual(standing["productive_successes"], 3)
        self.assertEqual(standing["status"], "reusable")

    def test_exists_check_of_an_empty_recall_stays_trial(self) -> None:
        text = _operational(HOSTS[2], CODES[2], SCRIPTS[2])
        outcome = {
            "success": True,
            "action": "workspace_assert",
            "op": "exists",
            "rel_path": "recall.json",
            "detail": "exists_ok",
        }
        standing = evaluate_skill_standing(text, [dict(outcome) for _ in range(3)])
        self.assertEqual(standing["productive_successes"], 0)
        self.assertEqual(standing["status"], "agent_trial")

    def test_attempt_log_hit_does_not_count_and_a_real_hit_beside_it_does(self) -> None:
        text = _operational(HOSTS[0], CODES[2], SCRIPTS[1])
        goals = (
            "locate the crimson ribbon spool",
            "find the cobalt gauge housing",
            "recover the amber latch key",
        )
        skills = (
            "recall-locate-the-crimson-ribbo",
            "recall-find-the-cobalt-gauge",
            "recall-recover-the-amber-latc",
        )
        for goal, skill_id in zip(goals, skills):
            claim = f"Worked on {goal}. Skill {skill_id} finished ok."
            with self.subTest(goal=goal):
                empty = {"success": True, "query": goal, "recalled": [claim]}
                standing = evaluate_skill_standing(text, [empty, empty, empty, empty])
                self.assertEqual(standing["status"], "agent_trial")
                mixed = {"success": True, "query": goal, "recalled": [claim, "spool.md"]}
                promoted = evaluate_skill_standing(text, [mixed, mixed, mixed])
                self.assertEqual(promoted["productive_successes"], 3)
                self.assertEqual(promoted["status"], "reusable")

    def test_memory_already_exists_does_not_move_the_counter(self) -> None:
        text = _operational(HOSTS[1], CODES[0], SCRIPTS[2])
        blocked = {
            "success": True,
            "query": "locate the crimson ribbon spool",
            "recalled": ["spool.md"],
            "memory_error": "Agent memory already exists: worked-on-locate-the-crimson-ribbon-spoo-39a63e93.md",
        }
        standing = evaluate_skill_standing(text, [dict(blocked) for _ in range(4)])
        self.assertEqual(standing["productive_successes"], 0)
        self.assertEqual(standing["status"], "agent_trial")
        clear = {"success": True, "query": "locate the crimson ribbon spool", "recalled": ["spool.md"]}
        promoted = evaluate_skill_standing(text, [clear, clear, clear])
        self.assertEqual(promoted["status"], "reusable")


class ProductEmptyRecallTests(unittest.TestCase):
    """The product runtime must keep these empty recalls at agent_trial."""

    def setUp(self) -> None:
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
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

    def _status(self, skill_id: str) -> str:
        from agent_runtime import list_agent_skills

        found = {item["skill_id"]: item["status"] for item in list_agent_skills(brain_dir=self._brain())}
        self.assertIn(skill_id, found, found)
        return found[skill_id]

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
        skill = (self.brain / "7-agent" / "skills" / "empty-assert.md").read_text(encoding="utf-8")
        self.assertIn("successes: 0\n", skill)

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
        skill = (self.brain / "7-agent" / "skills" / "blank-recall.md").read_text(encoding="utf-8")
        self.assertIn("successes: 0\n", skill)

    def test_repeated_empty_run_does_not_raise_and_stays_trial(self) -> None:
        from agent_runtime import AgentRuntimeError, run_agent

        goals = (
            "locate the crimson ribbon spool",
            "find the cobalt gauge housing",
        )
        skill_ids = (
            "recall-locate-the-crimson-ribbo",
            "recall-find-the-cobalt-gauge-ho",
        )
        for goal, skill_id in zip(goals, skill_ids):
            with self.subTest(goal=goal):
                first = run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
                self.assertEqual(first["status"], "done")
                second = run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
                self.assertEqual(second["status"], "done")
                errors: list[str] = []
                for _ in range(2):
                    try:
                        run_agent(goal, brain_dir=self._brain(), security_dir=str(self.security))
                    except AgentRuntimeError as exc:
                        errors.append(str(exc))
                self.assertEqual(self._status(skill_id), "agent_trial", "\n".join(errors))
                self.assertFalse(any("already exists" in item for item in errors), errors)
                skill = (self.brain / "7-agent" / "skills" / f"{skill_id}.md").read_text(encoding="utf-8")
                self.assertIn("successes: 0\n", skill)

    def test_a_real_recall_can_still_become_active(self) -> None:
        from agent_runtime import draft_agent_skill, execute_agent_skill
        from notes_store import NotePaths, create_note

        create_note(
            "Cobalt gauge",
            "The cobalt gauge housing is stored in /warehouse/bin/b and listed in gauge.md.",
            paths=NotePaths.for_brain(self._brain()),
        )
        draft_agent_skill(
            "planner",
            "real-recall",
            [{"action_type": "vault_recall", "query": "cobalt gauge housing", "output_file": "recall.json"}],
            trigger="cobalt gauge housing",
            brain_dir=self._brain(),
        )
        details: list[str] = []
        for _ in range(3):
            result = execute_agent_skill(
                "real-recall",
                {"query": "cobalt gauge housing"},
                agent_id="planner",
                run_id="run-real",
                brain_dir=self._brain(),
                security_dir=str(self.security),
            )
            details.append(f"{result['status']} {result['detail']} {result.get('skill_status')}")
        self.assertEqual(self._status("real-recall"), "agent_active", "\n".join(details))


if __name__ == "__main__":
    unittest.main()
