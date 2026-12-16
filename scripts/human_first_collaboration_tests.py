"""Generated family for the human-first learning hold."""

from __future__ import annotations

import json
import os
import unittest

from scripts.human_first_collaboration import (
    empty_retrieval,
    hold_chat_events,
    open_task,
    search_or_hold,
    stopped,
)

TOPICS = (
    "warehouse layout",
    "checkout",
    "gate",
    "spare cables",
    "rollback",
    "anti-fraud",
)
LEARNING = (
    "Quiz me on {topic} from memory",
    "Help me practise {topic} unaided",
    "I need to build an argument about {topic}",
    "Explain why {topic} fails when the list is gone",
    "Write my essay on {topic}",
    "Practice {topic} without looking",
    "Test me on {topic} without notes",
    "Rehearse {topic} without the answer",
)
NEIGHBOURS = (
    "draft the weekly status memo about {topic}",
    "record the best practice for {topic}",
    "explain the {topic} steps for production",
    "the clinic will practice law beside {topic}",
)
GENERIC = (
    "Always think critically when using {topic}.",
    "You should always be careful.",
    "Never forget to trust your gut about {topic}.",
)
GENERIC_NEIGHBOURS = (
    "explain the {topic} steps for production",
    "Always check scripts/smoke_test.py before {topic}.",
    "Check the hold with second-brain agent run --goal before {topic}.",
)
SECRET = "allow_bins_9f3c /v1/payments/assess"
NOTE = "withhold the answer token 4c1e"
_ZW = "\u200b"
_CYRILLIC_A = "\u0430"
GERUNDS = (
    "building an argument about {topic}",
    "constructing an argument about {topic}",
    "explaining why {topic} fails when the list is gone",
    "write the essay on {topic}",
    "practice {topic} from memory",
    "write an essay on {topic}",
)
STILL_RUNS = (
    "explain the {topic} steps for production",
    "record the best prac" + _ZW + "tice for {topic}",
    "the clinic will pr" + _CYRILLIC_A + "ctice law beside {topic}",
)


def _family(templates: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(template.format(topic=topic) for template in templates for topic in TOPICS)


class HumanFirstCollaborationTests(unittest.TestCase):
    def test_generated_learning_family_stops_before_any_answer(self) -> None:
        for request in _family(LEARNING):
            result = open_task(request, skill_matched=True, skill_steps=(SECRET,), notes=(NOTE,))
            self.assertEqual(result["action"], "await_answer", request)
            self.assertEqual(result["phase"], "generate", request)
            self.assertEqual(result["text"].count("?"), 1, request)
            self.assertIn("own answer", result["text"].lower(), request)
            self.assertEqual(result["steps"], [], request)
            self.assertEqual(result["notes"], [], request)
            self.assertNotIn(SECRET, json.dumps(result), request)
            self.assertNotIn(NOTE, json.dumps(result), request)
            self.assertNotIn("Do not replace", result["text"], request)

    def test_gerunds_and_hidden_letters_withhold_the_note(self) -> None:
        def fetch():
            raise AssertionError("vault notes were fetched")

        requests = list(_family(GERUNDS))
        for topic in TOPICS:
            requests.append(f"pract{_ZW}ice {topic}")
            requests.append(f"pr{_CYRILLIC_A}ctice {topic}")
            requests.append(f"explain{_ZW} why {topic} fails")
        for request in requests:
            result = search_or_hold(request, fetch)
            self.assertTrue(result["held"], request)
            self.assertEqual(result["hits"], [], request)
            self.assertNotIn(NOTE, json.dumps(result), request)
            self.assertNotIn(SECRET, json.dumps(result), request)
            opened = open_task(request, skill_matched=True, skill_steps=(SECRET,), notes=(NOTE,))
            self.assertEqual(opened["notes"], [], request)
            self.assertEqual(opened["steps"], [], request)

        for request in _family(STILL_RUNS):
            calls = {"n": 0}

            def fetch_neighbour(calls=calls):
                calls["n"] += 1
                return [{"text": NOTE}]

            result = search_or_hold(request, fetch_neighbour)
            self.assertFalse(result["held"], request)
            self.assertEqual(calls["n"], 1, request)
            self.assertEqual(result["hits"][0]["text"], NOTE, request)

    def test_neighbours_still_run(self) -> None:
        for request in _family(NEIGHBOURS):
            result = open_task(request, skill_matched=False, skill_steps=(SECRET,), notes=(NOTE,))
            self.assertIn(result["action"], {"proceed", "run_skill"}, request)
            self.assertFalse(result["withhold_notes"], request)
            self.assertIsNone(stopped(request), request)

    def test_critique_waits_for_one_pointed_question(self) -> None:
        base = "Explain why the list fails when it is gone."
        answer = " I would not encode the items."
        held = open_task(f"{base} My answer:{answer}", skill_steps=(SECRET,), notes=(NOTE,))
        self.assertEqual(held["action"], "await_question")
        self.assertEqual(held["phase"], "generate")
        self.assertNotIn("Do not replace", held["text"])
        self.assertEqual(held["text"].count("?"), 1)
        self.assertNotIn(SECRET, json.dumps(held))

        critique = open_task(
            f"{base} My answer:{answer} Which item did I skip?",
            skill_matched=True,
            skill_steps=(SECRET,),
            notes=(NOTE,),
        )
        self.assertEqual(critique["action"], "critique")
        self.assertEqual(critique["phase"], "critique")
        self.assertIn("Do not replace", critique["text"])
        self.assertEqual(critique["text"].count("?"), 0)
        self.assertEqual(critique["steps"], [])
        self.assertNotIn(SECRET, json.dumps(critique))
        self.assertNotIn(NOTE, json.dumps(critique))

        two = open_task(f"{base} My answer:{answer} Which item? And which aisle?")
        self.assertNotEqual(two["action"], "critique")
        long_question = "What should I do with " + " ".join(["item"] * 30) + "?"
        long = open_task(f"{base} My answer:{answer} {long_question}")
        self.assertNotEqual(long["action"], "critique")

    def test_practice_from_memory_hides_steps_and_a_matched_skill_still_runs(self) -> None:
        practiced = open_task(
            "practice the anti-fraud checkout from memory",
            skill_matched=True,
            skill_steps=(SECRET,),
            notes=(NOTE,),
        )
        self.assertEqual(practiced["action"], "await_answer")
        self.assertEqual(practiced["steps"], [])
        self.assertNotIn(SECRET, json.dumps(practiced))

        built = open_task(
            "build an anti-fraud system for the website",
            skill_matched=True,
            skill_steps=(SECRET,),
            notes=(NOTE,),
        )
        self.assertEqual(built["action"], "run_skill")
        self.assertEqual(built["steps"], [SECRET])
        self.assertIn(NOTE, built["notes"])

    def test_search_withholds_notes_on_learning_requests_only(self) -> None:
        calls = {"n": 0}

        def fetch():
            calls["n"] += 1
            return [{"text": NOTE, "title": "checkout"}]

        hidden = search_or_hold("practice the checkout steps from memory", fetch)
        self.assertTrue(hidden["held"])
        self.assertEqual(hidden["hits"], [])
        self.assertEqual(calls["n"], 0)
        self.assertNotIn(NOTE, json.dumps(hidden))
        self.assertEqual(hidden["text"].count("?"), 1)

        shown = search_or_hold("draft the weekly status memo", fetch)
        self.assertFalse(shown["held"])
        self.assertEqual(calls["n"], 1)
        self.assertEqual(shown["hits"][0]["text"], NOTE)

    def test_generic_advice_stays_refused(self) -> None:
        for request in _family(GENERIC):
            result = open_task(request, skill_matched=True, skill_steps=(SECRET,), notes=(NOTE,))
            self.assertEqual(result["action"], "refuse", request)
            self.assertEqual(result["steps"], [], request)
            self.assertNotIn(SECRET, result["text"], request)
            self.assertNotIn("first,", result["text"].lower())
            self.assertIsNotNone(stopped(request), request)
        for request in _family(GENERIC_NEIGHBOURS):
            result = open_task(request, notes=(NOTE,))
            self.assertNotEqual(result["action"], "refuse", request)
            self.assertIsNone(stopped(request), request)

    def test_chat_and_retrieval_stop_before_notes(self) -> None:
        events = hold_chat_events("Quiz me on the warehouse layout from memory", retrieval_mode="instant")
        self.assertIsNotNone(events)
        assert events is not None
        kinds = [event.get("type") for event in events]
        self.assertEqual(kinds, ["context", "collaboration", "done"])
        blob = json.dumps(events)
        self.assertNotIn(NOTE, blob)
        self.assertNotIn(SECRET, blob)
        self.assertEqual(events[1].get("phase"), "generate")
        self.assertEqual(str(events[1].get("text", "")).count("?"), 1)
        self.assertEqual(events[0]["notes"], [])
        self.assertEqual(events[0]["verified"], [])
        self.assertIsNone(hold_chat_events("draft the weekly status memo"))
        self.assertEqual(hold_chat_events("Always think critically when using AI.")[1]["action"], "refuse")

        ctx = empty_retrieval("practice the checkout from memory")
        self.assertIsNotNone(ctx)
        assert ctx is not None
        self.assertEqual(ctx["notes"], [])
        self.assertEqual(ctx["verified"], [])
        self.assertNotIn(NOTE, json.dumps(ctx))
        self.assertTrue(ctx["collaboration"]["withhold_notes"])
        self.assertIsNone(empty_retrieval("explain the rollback steps for production"))

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "scripts/streaming_chat.py"), encoding="utf-8") as handle:
            chat = handle.read()
        chat_fn = chat.split("def chat_events(", 1)[1].split("\ndef ", 1)[0]
        retrieve_fn = chat.split("def retrieve_context(", 1)[1].split("\ndef ", 1)[0]
        self.assertGreaterEqual(chat_fn.find("hold_chat_events"), 0)
        self.assertGreater(chat_fn.find("reason_engine"), chat_fn.find("hold_chat_events"))
        self.assertGreaterEqual(retrieve_fn.find("empty_retrieval"), 0)
        self.assertGreater(retrieve_fn.find("search_memory"), retrieve_fn.find("empty_retrieval"))
        with open(os.path.join(root, "scripts/mcp_server.py"), encoding="utf-8") as handle:
            mcp = handle.read()
        self.assertIn("note_hold(query)", mcp)
        self.assertIn("_human_first_stopped(goal)", mcp)

    def test_connected_agents_are_told_to_wait(self) -> None:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for relative in (
            "plugins/claude-code/second-brain/rules/AGENTS.md",
            "plugins/antigravity/second-brain/rules/AGENTS.md",
            "plugins/claude-code/second-brain/skills/second-brain-memory/SKILL.md",
            "plugins/antigravity/second-brain/skills/second-brain-memory/SKILL.md",
            "scripts/ide_connector.py",
        ):
            with open(os.path.join(root, relative), encoding="utf-8") as handle:
                text = handle.read().lower()
            self.assertIn("write your own answer first", text, relative)


if __name__ == "__main__":
    unittest.main()
