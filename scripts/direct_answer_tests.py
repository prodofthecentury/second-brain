# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Specification tests for direct answers.

One owner-verified claim is returned with no model call. Zero owner-verified
claims abstain. Two or more use claim-id selection. New threads, CLI chat,
and POST /v1/chat/stream with no mode default to direct. Desktop, VS Code,
and dashboard use the same no-mode default. A file that merely claims
acceptance is not owner approval.
"""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OWNER_ACTOR = "camer"
ABSTAIN_TEXT = "No owner-verified claim matches this question."


class _DirectAnswerVault(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        self._stack = ExitStack()
        self.addCleanup(self._stack.close)
        root = Path(self._stack.enter_context(tempfile.TemporaryDirectory()))
        sec = root / "security"
        self._stack.enter_context(
            patch.dict(
                os.environ,
                {
                    "BRAIN_MEMORY_API_TOKEN_FILE": str(sec / "memory-api-token"),
                    "BRAIN_HOST_POLICY_FILE": str(sec / "host-sharing-policy.json"),
                    "BRAIN_MCP_TOKEN_FILE": str(sec / "mcp-token"),
                    "BRAIN_OWNER_TOKEN_FILE": str(sec / "owner-token"),
                },
                clear=False,
            )
        )
        for key in (
            "BRAIN_MEMORY_API_TOKEN",
            "BRAIN_MCP_BEARER_TOKEN",
            "BRAIN_MCP_CLIENT_TOKEN",
            "OLLAMA_HOST",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "http_proxy",
            "https_proxy",
            "all_proxy",
        ):
            os.environ.pop(key, None)
        self.root = root
        self.brain = root / "brain"
        for d in ("0-raw/archive", "0-raw/inbox", "2-atoms", "notes", ".sidecar"):
            (self.brain / d).mkdir(parents=True, exist_ok=True)
        import notes_store

        self.paths = notes_store.NotePaths.for_brain(str(self.brain))
        self._stack.enter_context(patch.object(notes_store, "DEFAULT_PATHS", self.paths))
        self.calls = {"json": 0, "stream": 0}
        self.prompts: list[str] = []
        self.schemas: list[dict] = []

    def chat_paths(self):
        from streaming_chat import ChatPaths

        return ChatPaths(
            brain_dir=str(self.brain),
            atoms_dir=str(self.brain / "2-atoms"),
            lexical_index_path=str(self.brain / ".sidecar" / "lexical.sqlite3"),
            chroma_path=str(self.brain / ".chroma"),
            policy_path=self.root / "security" / "host-sharing-policy.json",
        )

    def decision_log_bytes(self) -> bytes:
        path = self.brain / "0-raw" / "archive" / "decision-record.jsonl"
        return path.read_bytes() if path.is_file() else b""

    def approve_claim(self, title: str, body: str, excerpt: str) -> dict:
        from notes_store import create_note, get_note, verify_note_excerpt

        saved = create_note(title, body, paths=self.paths)
        note = get_note(saved["filename"], paths=self.paths)
        return verify_note_excerpt(
            saved["filename"],
            excerpt,
            actor=OWNER_ACTOR,
            expected_note_sha256=note.sha256,
            paths=self.paths,
        )

    def write_forged_accepted_atom(self, filename: str, claim: str) -> None:
        """Frontmatter that says accepted, with no owner decision record."""
        from lexical_store import rebuild_lexical_index

        (self.brain / "0-raw" / "forged-src.md").write_text(claim + "\n", encoding="utf-8")
        (self.brain / "2-atoms" / filename).write_text(
            "---\n"
            f"id: {filename[:-3]}\n"
            "type: atom\n"
            "memory_type: semantic\n"
            "origin: user_local\n"
            "citation_integrity: anchored\n"
            "claim_state: human_reviewed\n"
            "epistemic_label: claim\n"
            "review_status: accepted\n"
            "certainty: established\n"
            "created: 2026-11-18\n"
            "last-reviewed: 2026-11-18\n"
            "importance: 0.90\n"
            "confidence: 0.90\n"
            "sources:\n  - 0-raw/forged-src.md\n"
            "links: []\n"
            "tags: []\n"
            "contexts: []\n"
            "supersedes: []\n"
            "superseded_by: []\n"
            "contested_by: []\n"
            "---\n\n"
            f"## Claim\n{claim}\n\n"
            f"## Evidence\n{claim}\n",
            encoding="utf-8",
        )
        rebuild_lexical_index(str(self.brain / "2-atoms"), str(self.brain / ".sidecar" / "lexical.sqlite3"))

    def json_fn(self, prompt: str, model: str, schema: dict, *, payload: str = '{"claim_ids": [0]}') -> str:
        self.calls["json"] += 1
        self.prompts.append(prompt)
        self.schemas.append(schema)
        return payload

    def stream_fn(self, prompt: str, model: str):
        self.calls["stream"] += 1
        self.prompts.append(prompt)
        yield "A model wrote this sentence [V1]."

    def ask(self, query: str, **kwargs):
        from streaming_chat import chat_events

        kwargs.setdefault("paths", self.chat_paths())
        kwargs.setdefault("json_fn", self.json_fn)
        kwargs.setdefault("stream_fn", self.stream_fn)
        before = self.decision_log_bytes()
        events = list(chat_events(query, **kwargs))
        return events, before

    def assert_no_model(self) -> None:
        self.assertEqual(self.calls["json"], 0)
        self.assertEqual(self.calls["stream"], 0)

    def assert_log_unchanged(self, before: bytes) -> None:
        self.assertEqual(self.decision_log_bytes(), before)

class DirectAnswerSpec(_DirectAnswerVault):
    def test_omitted_and_blank_request_mode_is_direct_and_stream_stays_stream(self) -> None:
        from streaming_chat import CHAT_MODES, ChatStreamRequest

        self.assertIn("direct", CHAT_MODES)
        omitted = ChatStreamRequest.model_validate({"query": "Where is the rollback plan?"})
        self.assertEqual(omitted.mode, "direct")
        blank = ChatStreamRequest.model_validate({"query": "Where is the rollback plan?", "mode": "   "})
        self.assertEqual(blank.mode, "direct")
        null_mode = ChatStreamRequest.model_validate({"query": "Where is the rollback plan?", "mode": None})
        self.assertEqual(null_mode.mode, "direct")
        explicit = ChatStreamRequest.model_validate({"query": "Where is the rollback plan?", "mode": "stream"})
        self.assertEqual(explicit.mode, "stream")
        with self.assertRaises(ValueError):
            ChatStreamRequest.model_validate({"query": "Where is the rollback plan?", "mode": "owner_approved"})

    def test_new_thread_without_mode_is_direct_and_explicit_mode_is_kept(self) -> None:
        from chat_threads import create_chat_thread

        created = create_chat_thread(title="Morning", brain_dir=str(self.brain))
        self.assertEqual(created["mode"], "direct")
        kept = create_chat_thread(title="Audit", mode="verified", brain_dir=str(self.brain))
        self.assertEqual(kept["mode"], "verified")
        blank = create_chat_thread(title="Blank", mode="  ", brain_dir=str(self.brain))
        self.assertEqual(blank["mode"], "direct")

    def test_cli_and_chat_events_without_mode_are_direct_and_explicit_stream_is_kept(self) -> None:
        import inspect
        import io
        from contextlib import redirect_stdout

        import streaming_chat

        self.assertEqual(inspect.signature(streaming_chat.chat_events).parameters["mode"].default, "direct")
        captured: list[str] = []

        def fake_chat_events(query: str, **kwargs):
            captured.append(str(kwargs.get("mode")))
            yield {"type": "done", "total_ms": 0}

        with patch.object(streaming_chat, "chat_events", fake_chat_events):
            with patch.dict(os.environ, {"BRAIN_VAULT_DIR": str(self.brain)}):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(streaming_chat.main(["zephyrwindow releases"]), 0)
                    self.assertEqual(streaming_chat.main(["zephyrwindow releases", "--mode", "stream"]), 0)
                    self.assertEqual(streaming_chat.main(["zephyrwindow releases", "--mode", "verified"]), 0)
        self.assertEqual(captured, ["direct", "stream", "verified"])

        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\n", claim)
        events, before = self.ask("zephyrwindow releases rollback")
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["model_ms"], 0)
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_desktop_vscode_and_dashboard_default_to_direct_when_no_mode_is_chosen(self) -> None:
        root = Path(__file__).resolve().parents[1]
        desktop_html = (root / "desktop" / "renderer" / "index.html").read_text(encoding="utf-8")
        desktop_state = (root / "desktop" / "renderer" / "chat_state.js").read_text(encoding="utf-8")
        desktop_app = (root / "desktop" / "renderer" / "app.js").read_text(encoding="utf-8")
        vscode_ext = (root / "extensions" / "vscode-second-brain" / "extension.js").read_text(encoding="utf-8")
        vscode_html = (root / "extensions" / "vscode-second-brain" / "lib" / "chat-webview.js").read_text(encoding="utf-8")
        dashboard = (root / "dashboard" / "app.py").read_text(encoding="utf-8")

        mode_select = desktop_html.split('id="chatModeSelect"', 1)[1].split("</select>", 1)[0]
        self.assertIn('<option value="direct"', mode_select)
        self.assertLess(mode_select.find('value="direct"'), mode_select.find('value="stream"'))
        self.assertIn('<option value="stream"', mode_select)
        self.assertIn('params.mode || "direct"', desktop_state)
        self.assertIn('threadDoc?.mode || "direct"', desktop_state)
        self.assertNotIn('params.mode || "stream"', desktop_state)
        self.assertIn('chatModeSelect")?.value || "direct"', desktop_app)

        self.assertIn('"direct"', vscode_ext.split("VALID_CHAT_MODES", 1)[1].split(")", 1)[0])
        self.assertIn('VALID_CHAT_MODES.has(msg.mode) ? msg.mode : "direct"', vscode_ext)
        self.assertIn('opts.mode || "direct"', vscode_ext)
        vscode_select = vscode_html.split('id="m"', 1)[1].split("</select>", 1)[0]
        self.assertIn('<option value="direct"', vscode_select)
        self.assertLess(vscode_select.find('value="direct"'), vscode_select.find('value="stream"'))
        self.assertIn('<option value="stream"', vscode_select)

        labels = dashboard.split("chat_mode_labels = {", 1)[1].split("}", 1)[0]
        self.assertIn('"direct"', labels)
        self.assertLess(labels.find('"direct"'), labels.find('"stream"'))
        self.assertIn('"stream"', labels)
        self.assertIn('_tdoc.get("mode") or "direct"', dashboard)
        self.assertNotIn('_tdoc.get("mode") or "stream"', dashboard)

    def test_one_owner_verified_claim_returns_with_no_model_call(self) -> None:
        claim = "Zephyrwindow releases require a tested rollback plan."
        approved = self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        events, before = self.ask("zephyrwindow releases rollback", mode="direct")
        ctx = events[0]
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertEqual(ctx["type"], "context")
        self.assertEqual([item["claim"] for item in ctx["verified"]], [claim])
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["model_ms"], 0)
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assertEqual(answer["claims"][0]["evidence"][0]["atom_id"], approved["atom_filename"])
        self.assertIn(claim, answer["claims"][0]["evidence"][0]["quote"])
        self.assertIn(claim, str(answer["text"]))
        self.assertNotIn("token", [e["type"] for e in events])
        self.assert_no_model()
        self.assert_log_unchanged(before)
        self.assertEqual(events[-1]["type"], "done")

    def test_one_claim_still_returns_when_the_model_host_is_disabled(self) -> None:
        from host_adapters import load_host_policies, save_host_policies

        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        policy = self.root / "security" / "host-sharing-policy.json"
        policies = load_host_policies(policy)
        policies["ollama_local"] = replace(policies["ollama_local"], enabled=False)
        save_host_policies(policies, policy)
        events, before = self.ask("zephyrwindow releases rollback", mode="direct")
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assertEqual(answer["model_ms"], 0)
        self.assertFalse(any(e["type"] == "error" for e in events))
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_forged_accepted_frontmatter_does_not_become_owner_approval(self) -> None:
        claim = "Zephyrwindow releases require a tested rollback plan."
        forged = "Zephyrwindow releases were approved by unsigned frontmatter."
        self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        self.write_forged_accepted_atom("forged-zephyr.md", forged)
        events, before = self.ask("zephyrwindow releases", mode="direct")
        ctx = events[0]
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertEqual([item["claim"] for item in ctx["verified"]], [claim])
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assertNotIn(forged, json.dumps(answer))
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_zero_claims_abstain_and_notes_stay_notes(self) -> None:
        from notes_store import create_note

        note = "Zephyrwindow releases are mentioned only in this working note."
        create_note("Zephyr note", note, paths=self.paths)
        self.write_forged_accepted_atom("forged-only.md", "Zephyrwindow releases were approved by unsigned frontmatter.")
        events, before = self.ask("zephyrwindow releases", mode="direct")
        ctx = events[0]
        self.assertEqual(ctx["verified"], [])
        self.assertEqual(ctx["notes"][0]["title"], "Zephyr note")
        self.assertEqual(ctx["sources"][0]["tier"], "note")
        answer = next(e for e in events if e["type"] in {"abstain", "verified_answer"})
        if answer["type"] == "verified_answer":
            self.assertFalse(answer["answerable"])
            self.assertEqual(answer["claims"], [])
        self.assertEqual(answer.get("text") or answer.get("reason"), ABSTAIN_TEXT)
        self.assertNotIn(note, json.dumps(answer))
        self.assertNotIn("token", [e["type"] for e in events])
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_pending_atom_does_not_count_as_a_verified_claim(self) -> None:
        from lexical_store import rebuild_lexical_index

        pending = "Zephyrwindow releases require a canary that is still pending review."
        (self.brain / "2-atoms" / "pending-zephyr.md").write_text(
            "---\n"
            "id: pending-zephyr\n"
            "type: atom\n"
            "memory_type: semantic\n"
            "claim_state: candidate\n"
            "epistemic_label: claim\n"
            "review_status: pending\n"
            "---\n\n"
            f"## Claim\n{pending}\n",
            encoding="utf-8",
        )
        rebuild_lexical_index(str(self.brain / "2-atoms"), str(self.brain / ".sidecar" / "lexical.sqlite3"))
        events, before = self.ask("zephyrwindow releases canary", mode="direct")
        ctx = events[0]
        self.assertEqual(ctx["verified"], [])
        answer = next(e for e in events if e["type"] in {"abstain", "verified_answer"})
        self.assertNotIn(pending, json.dumps(answer))
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_two_claims_use_claim_id_selection_and_not_the_stream(self) -> None:
        first = "Zephyrwindow releases require a tested rollback plan."
        second = "Zephyrwindow releases require an on-call acknowledgement."
        self.approve_claim("Rollback", f"Rule: {first}\n", first)
        self.approve_claim("Oncall", f"Rule: {second}\n", second)

        def select_oncall(prompt: str, model: str, schema: dict) -> str:
            chosen = next(
                int(line.split(":", 1)[0][1:])
                for line in prompt.splitlines()
                if line.startswith("C") and second in line
            )
            return self.json_fn(prompt, model, schema, payload=json.dumps({"claim_ids": [chosen]}))

        events, before = self.ask("zephyrwindow releases", mode="direct", json_fn=select_oncall)
        ctx = events[0]
        self.assertEqual(sorted(item["claim"] for item in ctx["verified"]), sorted([first, second]))
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertTrue(answer["answerable"])
        self.assertEqual([c["text"] for c in answer["claims"]], [second])
        self.assertNotIn(first, str(answer["text"]))
        self.assertIn(second, str(answer["text"]))
        self.assertEqual(self.calls["json"], 1)
        self.assertEqual(self.calls["stream"], 0)
        self.assertIn("C0:", self.prompts[0])
        self.assertIn("C1:", self.prompts[0])
        self.assertIn("claim_ids", self.schemas[0]["properties"])
        self.assertIn("model_ms", answer)
        self.assertNotIn("token", [e["type"] for e in events])
        self.assert_log_unchanged(before)

    def test_two_claims_can_select_both_exact_claim_strings(self) -> None:
        first = "Zephyrwindow releases require a tested rollback plan."
        second = "Zephyrwindow releases require an on-call acknowledgement."
        self.approve_claim("Rollback", f"Rule: {first}\n", first)
        self.approve_claim("Oncall", f"Rule: {second}\n", second)
        events, _before = self.ask(
            "zephyrwindow releases",
            mode="direct",
            json_fn=lambda p, m, s: self.json_fn(p, m, s, payload='{"claim_ids": [0, 1]}'),
        )
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertEqual({c["text"] for c in answer["claims"]}, {first, second})
        self.assertEqual(self.calls["stream"], 0)

    def test_two_claims_with_no_or_hostile_ids_abstain(self) -> None:
        first = "Zephyrwindow releases require a tested rollback plan."
        second = "Zephyrwindow releases require an on-call acknowledgement."
        self.approve_claim("Rollback", f"Rule: {first}\n", first)
        self.approve_claim("Oncall", f"Rule: {second}\n", second)
        for payload in ('{"claim_ids": []}', '{"claim_ids": [9]}', '{"claim_ids": "all"}', "not json"):
            with self.subTest(payload=payload):
                self.calls = {"json": 0, "stream": 0}
                events, before = self.ask(
                    "zephyrwindow releases",
                    mode="direct",
                    json_fn=lambda p, m, s, payload=payload: self.json_fn(p, m, s, payload=payload),
                )
                answer = next(e for e in events if e["type"] == "verified_answer")
                self.assertFalse(answer["answerable"])
                self.assertEqual(answer["claims"], [])
                self.assertNotIn(first, str(answer.get("text") or ""))
                self.assertNotIn(second, str(answer.get("text") or ""))
                self.assertEqual(self.calls["json"], 1)
                self.assertEqual(self.calls["stream"], 0)
                self.assert_log_unchanged(before)

    def test_explicit_verified_still_selects_a_single_claim_with_the_model(self) -> None:
        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\n", claim)
        events, _before = self.ask("zephyrwindow releases rollback", mode="verified")
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assertEqual(self.calls["json"], 1)
        self.assertEqual(self.calls["stream"], 0)

    def test_explicit_stream_still_streams_and_emits_grounding(self) -> None:
        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\n", claim)

        def fake_stream(prompt: str, model: str):
            self.calls["stream"] += 1
            yield "Zephyrwindow releases require a tested rollback plan [V1]."

        events, _before = self.ask("zephyrwindow releases", mode="stream", stream_fn=fake_stream)
        kinds = [e["type"] for e in events]
        self.assertIn("token", kinds)
        grounding = next(e for e in events if e["type"] == "grounding")
        self.assertEqual(grounding["label"], "synthesis")
        self.assertEqual(self.calls["stream"], 1)
        self.assertEqual(self.calls["json"], 0)

    def test_two_claims_do_not_dump_every_claim_when_the_selector_host_is_disabled(self) -> None:
        from host_adapters import load_host_policies, save_host_policies

        first = "Zephyrwindow releases require a tested rollback plan."
        second = "Zephyrwindow releases require an on-call acknowledgement."
        self.approve_claim("Rollback", f"Rule: {first}\n", first)
        self.approve_claim("Oncall", f"Rule: {second}\n", second)
        policy = self.root / "security" / "host-sharing-policy.json"
        policies = load_host_policies(policy)
        policies["ollama_local"] = replace(policies["ollama_local"], enabled=False)
        save_host_policies(policies, policy)
        events, before = self.ask("zephyrwindow releases", mode="direct")
        self.assertTrue(any(e["type"] == "error" for e in events))
        self.assertFalse(any(e["type"] == "verified_answer" and e.get("answerable") for e in events))
        self.assert_no_model()
        self.assert_log_unchanged(before)

    def test_preference_atom_is_not_a_standard_direct_claim(self) -> None:
        from atom_mutator import apply_review_transition
        from evidence import find_evidence_anchor
        from lexical_store import rebuild_lexical_index

        preference = "Always prefer chartreuse widgets for zephyrwindow releases."
        src = self.brain / "0-raw" / "pref-src.md"
        src.write_text(preference + "\n", encoding="utf-8")
        draft = (
            "---\n"
            "id: pref-zephyr\n"
            "type: atom\n"
            "memory_type: semantic\n"
            "epistemic_label: preference\n"
            "sources:\n  - 0-raw/pref-src.md\n"
            "review_status: pending\n"
            "citation_integrity: missing\n"
            "---\n\n"
            f"## Claim\n{preference}\n\n"
            f"## Evidence\n{preference}\n"
        )
        anchor = find_evidence_anchor(draft, str(self.brain))
        parts = draft.split("---", 2)
        fm = parts[1] + "".join(f"{k}: {v}\n" for k, v in anchor.items())
        fm = fm.replace("citation_integrity: missing", "citation_integrity: anchored")
        atom_path = self.brain / "2-atoms" / "pref-zephyr.md"
        atom_path.write_text(f"---{fm}---{parts[2]}", encoding="utf-8")
        apply_review_transition(
            action="approve",
            atom_path=str(atom_path),
            expected_sha256=hashlib.sha256(atom_path.read_bytes()).hexdigest(),
            actor="owner",
            decision_log_path=str(self.brain / "0-raw" / "archive" / "decision-record.jsonl"),
            brain_dir=str(self.brain),
            atoms_dir=str(self.brain / "2-atoms"),
        )
        rebuild_lexical_index(str(self.brain / "2-atoms"), str(self.brain / ".sidecar" / "lexical.sqlite3"))
        before = self.decision_log_bytes()
        events, _ignored = self.ask("zephyrwindow releases chartreuse", mode="direct")
        ctx = events[0]
        self.assertEqual(ctx["verified"], [])
        answer = next(e for e in events if e["type"] in {"abstain", "verified_answer"})
        self.assertFalse(answer.get("answerable", False))
        self.assertNotIn(preference, str(answer.get("text") or answer.get("reason") or ""))
        self.assert_no_model()
        self.assert_log_unchanged(before)

        pref_events, _before = self.ask("zephyrwindow releases chartreuse", mode="direct", answer_view="preference")
        pref_answer = next(e for e in pref_events if e["type"] == "verified_answer")
        self.assertTrue(pref_answer["answerable"])
        self.assertIn(preference, str(pref_answer["text"]))
        self.assertEqual(self.calls["json"], 0)
        self.assertEqual(self.calls["stream"], 0)


class DirectAnswerHttpSpec(_DirectAnswerVault):
    def setUp(self) -> None:
        super().setUp()
        from api_product import ensure_owner_token
        from memory_api import MemoryApiRuntimeConfig, MemoryLoopbackHTTPServer, generate_memory_api_token, reset_api_rate_limiter

        reset_api_rate_limiter()
        token_path = self.root / "security" / "memory-api-token"
        owner_token_path = self.root / "security" / "owner-token"
        self.agent_token, _ = generate_memory_api_token(token_path)
        self.owner_token = ensure_owner_token(owner_token_path)
        b = self.brain
        rt = MemoryApiRuntimeConfig(
            brain_dir=str(b),
            atoms_dir=str(b / "2-atoms"),
            inbox_dir=str(b / "0-raw" / "inbox"),
            experiences_dir=str(b / "4-experiences"),
            lexical_index_path=str(b / ".sidecar" / "lexical.sqlite3"),
            chroma_path=str(b / ".chroma"),
            telemetry_db_path=str(b / ".sidecar" / "telemetry.sqlite3"),
            token_path=token_path,
            owner_token_path=owner_token_path,
            policy_path=self.root / "security" / "host-sharing-policy.json",
        )
        self.server = MemoryLoopbackHTTPServer("127.0.0.1", 0, rt)
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.server_close)

    def req(self, method: str, path: str, body: dict | None = None, *, owner: bool = False):
        import httpx

        headers = {"Authorization": f"Bearer {self.agent_token}", "Host": f"127.0.0.1:{self.port}"}
        if owner:
            headers["X-Owner-Token"] = self.owner_token
        with httpx.Client(trust_env=False, timeout=20) as client:
            return client.request(
                method,
                f"http://127.0.0.1:{self.port}{path}",
                headers=headers,
                json=body,
            )

    def sse_events(self, response) -> list[dict]:
        return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

    def test_http_stream_without_mode_returns_the_one_claim(self) -> None:
        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        response = self.req("POST", "/v1/chat/stream", {"query": "zephyrwindow releases rollback"}, owner=True)
        self.assertEqual(response.status_code, 200, response.text)
        events = self.sse_events(response)
        answer = next(e for e in events if e["type"] == "verified_answer")
        self.assertTrue(answer["answerable"])
        self.assertEqual(answer["model_ms"], 0)
        self.assertEqual(answer["claims"][0]["text"], claim)
        self.assertNotIn("token", [e["type"] for e in events])

    def test_http_blank_mode_is_direct_and_explicit_stream_is_not(self) -> None:
        from host_adapters import load_host_policies, save_host_policies

        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        blank = self.req(
            "POST",
            "/v1/chat/stream",
            {"query": "zephyrwindow releases rollback", "mode": "  "},
            owner=True,
        )
        self.assertEqual(blank.status_code, 200, blank.text)
        blank_answer = next(e for e in self.sse_events(blank) if e["type"] == "verified_answer")
        self.assertEqual(blank_answer["claims"][0]["text"], claim)
        self.assertEqual(blank_answer["model_ms"], 0)

        policy = self.root / "security" / "host-sharing-policy.json"
        policies = load_host_policies(policy)
        policies["ollama_local"] = replace(policies["ollama_local"], enabled=False)
        save_host_policies(policies, policy)
        streamed = self.req(
            "POST",
            "/v1/chat/stream",
            {"query": "zephyrwindow releases rollback", "mode": "stream"},
            owner=True,
        )
        self.assertEqual(streamed.status_code, 200, streamed.text)
        streamed_events = self.sse_events(streamed)
        self.assertTrue(any(e["type"] == "error" for e in streamed_events))
        self.assertFalse(any(e["type"] == "verified_answer" and e.get("answerable") for e in streamed_events))

        unknown = self.req(
            "POST",
            "/v1/chat/stream",
            {"query": "zephyrwindow releases rollback", "mode": "owner_approved"},
            owner=True,
        )
        self.assertEqual(unknown.status_code, 422)

    def test_http_new_thread_without_mode_is_direct(self) -> None:
        omitted = self.req("POST", "/v1/chat/threads", {"title": "No mode"}, owner=True)
        self.assertEqual(omitted.status_code, 201, omitted.text)
        self.assertEqual(omitted.json()["mode"], "direct")
        explicit = self.req("POST", "/v1/chat/threads", {"title": "Stream", "mode": "stream"}, owner=True)
        self.assertEqual(explicit.status_code, 201, explicit.text)
        self.assertEqual(explicit.json()["mode"], "stream")

        claim = "Zephyrwindow releases require a tested rollback plan."
        self.approve_claim("Zephyr", f"Rule: {claim}\nExtra.", claim)
        started = self.req(
            "POST",
            "/v1/chat/stream",
            {"query": "zephyrwindow releases rollback", "thread_id": "new"},
            owner=True,
        )
        self.assertEqual(started.status_code, 200, started.text)
        events = self.sse_events(started)
        thread_id = events[-1]["thread_id"]
        loaded = self.req("GET", f"/v1/chat/threads/{thread_id}", owner=True)
        self.assertEqual(loaded.status_code, 200, loaded.text)
        self.assertEqual(loaded.json()["mode"], "direct")


if __name__ == "__main__":
    unittest.main()
