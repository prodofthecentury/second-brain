# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Vault path guards.

Proves planted symlinks are refused, only the real macOS /var /tmp /etc aliases
onto /private are trusted, vault identity compares resolved paths (Windows 8.3
and volume case), security directories stay 0700 and files stay 0600, a
connected agent can read and add notes but cannot edit or delete one that
already exists, and agent memory cannot be written into the owner atom store.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

_AGENT_LIMIT = (
    "Connected agents can read notes and add new notes, and they cannot edit or delete a note that already exists."
)


def _posix(path: str) -> str:
    return str(path).replace("\\", "/")


@contextmanager
def _darwin_alias(realpath_value: str):
    """Simulate a macOS alias check without turning Windows /var into a drive path."""
    with (
        patch("config.sys.platform", "darwin"),
        patch("config._is_reparse_or_link", return_value=True),
        patch("config.os.path.realpath", return_value=realpath_value),
        patch("config.os.path.abspath", side_effect=_posix),
        patch("config.os.path.normpath", side_effect=_posix),
    ):
        yield


class VaultPathGuardTests(unittest.TestCase):
    def test_only_real_macos_aliases_are_trusted(self) -> None:
        from config import is_untrusted_reparse_or_link

        trusted = {
            ("/var", "/private/var"),
            ("/tmp", "/private/tmp"),
            ("/etc", "/private/etc"),
        }
        for path, target in trusted:
            with _darwin_alias(target):
                self.assertFalse(is_untrusted_reparse_or_link(path), path)

        refused = (
            ("/var", "/tmp/elsewhere"),
            ("/var", "/private/var/folders"),
            ("/tmp", "/private/var"),
            ("/etc", "/private/etc/passwd"),
            ("/var/folders/xx", "/private/var/folders/xx"),
            ("/private/var", "/private/var"),
            ("/var/link", "/private/var"),
        )
        for path, target in refused:
            with _darwin_alias(target):
                self.assertTrue(is_untrusted_reparse_or_link(path), (path, target))

        with (
            patch("config._is_reparse_or_link", return_value=True),
            patch("config.os.path.realpath", return_value="/private/var"),
            patch("config.os.path.abspath", side_effect=_posix),
            patch("config.os.path.normpath", side_effect=_posix),
        ):
            self.assertTrue(is_untrusted_reparse_or_link("/var"))

        with (
            patch("config.sys.platform", "darwin"),
            patch("config._is_reparse_or_link", return_value=True),
            patch("config.os.path.realpath", side_effect=OSError("broken")),
            patch("config.os.path.abspath", side_effect=_posix),
            patch("config.os.path.normpath", side_effect=_posix),
        ):
            self.assertTrue(is_untrusted_reparse_or_link("/var"))

        with patch("config.sys.platform", "darwin"), patch("config._is_reparse_or_link", return_value=False):
            self.assertFalse(is_untrusted_reparse_or_link("/var"))

    def test_planted_symlink_is_refused_even_when_it_stays_inside_the_vault(self) -> None:
        from config import is_untrusted_reparse_or_link, path_has_untrusted_link, resolve_under
        import mcp_server
        import vault_sync
        import vault_workspaces

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = root / "vault"
            vault.mkdir()
            inside = vault / "note.md"
            inside.write_text("kept", encoding="utf-8")
            outside = root / "outside"
            outside.mkdir()
            (outside / "secret.md").write_text("secret", encoding="utf-8")
            planted_dir = root / "var"
            planted_dir.symlink_to(vault, target_is_directory=True)
            planted_file = vault / "alias.md"
            planted_file.symlink_to(inside)
            escape = vault / "escape"
            escape.symlink_to(outside, target_is_directory=True)

            self.assertTrue(is_untrusted_reparse_or_link(str(planted_dir)))
            self.assertTrue(path_has_untrusted_link(str(planted_dir)))
            self.assertFalse(path_has_untrusted_link(str(vault)))
            self.assertIsNone(resolve_under(str(vault), "alias.md", must_exist=True))
            self.assertIsNone(resolve_under(str(vault), "alias.md", must_exist=False))
            self.assertIsNone(resolve_under(str(vault), "escape/secret.md", must_exist=True))
            self.assertIsNone(resolve_under(str(planted_dir), "note.md", must_exist=True))
            kept = resolve_under(str(vault), "note.md", must_exist=True)
            self.assertIsNotNone(kept)
            self.assertTrue(str(kept).endswith("note.md"))

            with self.assertRaises(vault_sync.SyncSecurityError):
                vault_sync._assert_no_symlink_chain(planted_dir)
            vault_sync._assert_no_symlink_chain(vault)
            with self.assertRaises(PermissionError):
                mcp_server._assert_no_symlink_ancestors(planted_file)
            mcp_server._assert_no_symlink_ancestors(inside)
            with self.assertRaises(vault_workspaces.VaultWorkspaceSecurityError):
                vault_workspaces._norm_abs_path(str(planted_dir))
            self.assertTrue(vault_workspaces._paths_overlap(str(planted_dir), str(vault)))

    def test_ancestor_walk_trusts_only_the_alias_directories(self) -> None:
        import vault_sync

        def fake(path: str) -> bool:
            norm = str(path).replace("\\", "/")
            if norm in {"/var", "/tmp", "/etc"}:
                return False
            return "/planted" in norm

        with patch("vault_sync.is_untrusted_reparse_or_link", side_effect=fake):
            vault_sync._assert_no_symlink_chain(Path("/var/folders/vault/notes"))
            vault_sync._assert_no_symlink_chain(Path("/tmp/vault"))
            vault_sync._assert_no_symlink_chain(Path("/etc/vault"))
            with self.assertRaises(vault_sync.SyncSecurityError):
                vault_sync._assert_no_symlink_chain(Path("/tmp/planted/vault"))

    def test_resolved_paths_match_across_aliases_and_windows_short_names(self) -> None:
        from config import resolved_vault_path, same_resolved_vault_path
        import vault_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real = root / "real-vault"
            real.mkdir()
            alias = root / "alias-vault"
            alias.symlink_to(real, target_is_directory=True)
            other = root / "other-vault"
            other.mkdir()
            self.assertTrue(same_resolved_vault_path(real, alias))
            self.assertFalse(same_resolved_vault_path(real, other))
            self.assertEqual(vault_sync._vault_key_slug(real), vault_sync._vault_key_slug(alias))
            self.assertNotEqual(vault_sync._vault_key_slug(real), vault_sync._vault_key_slug(other))
            self.assertEqual(
                vault_sync.sync_config_path(real, state_dir=root / "sec").name,
                vault_sync.sync_config_path(alias, state_dir=root / "sec").name,
            )

        def fake_realpath(path: str) -> str:
            text = str(path).replace("/", "\\")
            if "RUNNER~1" in text.upper():
                return "C:\\runner\\vault"
            return text

        with (
            patch("config.os.path.abspath", side_effect=lambda path: str(path)),
            patch("config.os.path.expanduser", side_effect=lambda path: str(path)),
            patch("config.os.path.realpath", side_effect=fake_realpath),
            patch("config.os.path.normcase", side_effect=lambda path: str(path).casefold()),
        ):
            self.assertTrue(same_resolved_vault_path(r"C:\RUNNER~1\vault", r"C:\runner\vault"))
            self.assertTrue(same_resolved_vault_path(r"C:\Runner\Vault", r"c:\runner\vault"))
            self.assertFalse(same_resolved_vault_path(r"C:\RUNNER~1\vault", r"C:\other\vault"))
            self.assertEqual(
                vault_sync._vault_key_slug(r"C:\RUNNER~1\vault"),
                vault_sync._vault_key_slug(r"C:\runner\vault"),
            )
            self.assertEqual(resolved_vault_path(r"C:\RUNNER~1\vault"), "c:\\runner\\vault")

    def test_security_directories_stay_0700_and_files_stay_0600(self) -> None:
        from host_adapters import restrict_security_file_permissions

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sec"
            models = root / "models"
            models.mkdir(parents=True)
            token = root / "mcp-token"
            token.write_text("token", encoding="utf-8")
            target = root / "target"
            target.write_text("secret", encoding="utf-8")
            os.chmod(target, 0o644)
            planted = root / "planted-token"
            planted.symlink_to(target)

            restrict_security_file_permissions(root)
            restrict_security_file_permissions(models)
            restrict_security_file_permissions(token)
            restrict_security_file_permissions(planted)
            lock = models / ".models.lock"
            lock.write_text("ok", encoding="utf-8")
            self.assertTrue(lock.is_file())
            self.assertTrue(planted.is_symlink())
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(models.stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(token.stat().st_mode), 0o600)
                self.assertNotEqual(stat.S_IMODE(models.stat().st_mode), 0o600)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644)


class ConnectedAgentNoteLimitTests(unittest.TestCase):
    def test_tool_surface_and_rules_state_the_limit(self) -> None:
        import mcp_server
        from ide_connector import _FALLBACK_AGENTS_RULES

        self.assertTrue({"search_notes", "get_note", "remember"} <= mcp_server.TOOL_NAMES)
        self.assertTrue({"update_note", "delete_note", "edit_note"}.isdisjoint(mcp_server.TOOL_NAMES))
        by_name = {tool.name: tool.description for tool in mcp_server.ALL_TOOLS}
        self.assertIn(_AGENT_LIMIT, by_name["get_note"])
        self.assertIn(_AGENT_LIMIT, by_name["remember"])
        self.assertIn(_AGENT_LIMIT, _FALLBACK_AGENTS_RULES)
        root = Path(__file__).resolve().parents[1]
        for relative in (
            "plugins/claude-code/second-brain/rules/AGENTS.md",
            "plugins/antigravity/second-brain/rules/AGENTS.md",
        ):
            self.assertIn(_AGENT_LIMIT, (root / relative).read_text(encoding="utf-8"))

    def test_agent_can_read_and_add_but_cannot_edit_or_delete(self) -> None:
        import memory_api

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            for relative in ("0-raw/inbox", "2-atoms", "notes", "4-experiences", "5-playbooks", ".sidecar", ".chroma"):
                (brain / relative).mkdir(parents=True)
            security = root / "security"
            security.mkdir()
            agent_token, agent_path = memory_api.generate_memory_api_token(security / "memory-api-token")
            owner_token, owner_path = memory_api.generate_memory_api_token(security / "owner-token")
            runtime = memory_api.MemoryApiRuntimeConfig(
                brain_dir=str(brain),
                atoms_dir=str(brain / "2-atoms"),
                inbox_dir=str(brain / "0-raw" / "inbox"),
                experiences_dir=str(brain / "4-experiences"),
                playbooks_dir=str(brain / "5-playbooks"),
                lexical_index_path=str(brain / ".sidecar" / "lexical.sqlite3"),
                chroma_path=str(brain / ".chroma"),
                telemetry_db_path=str(brain / ".sidecar" / "telemetry.sqlite3"),
                token_path=agent_path,
                owner_token_path=owner_path,
                policy_path=security / "host-sharing-policy.json",
                security_dir=security,
            )
            server = memory_api.MemoryLoopbackHTTPServer("127.0.0.1", 0, runtime_config=runtime)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def request(method: str, path: str, body: dict | None = None, *, owner: str | None = None):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                    headers = {"Authorization": f"Bearer {agent_token}"}
                    payload = None
                    if body is not None:
                        payload = json.dumps(body).encode("utf-8")
                        headers["Content-Type"] = "application/json"
                    if owner:
                        headers["X-Owner-Token"] = owner
                    conn.request(method, path, body=payload, headers=headers)
                    resp = conn.getresponse()
                    raw = resp.read()
                    conn.close()
                    return resp.status, json.loads(raw.decode("utf-8")) if raw else {}

                created, owner_note = request(
                    "POST",
                    "/v1/notes",
                    {"title": "Owner rule", "body": "Keep the gate."},
                    owner=owner_token,
                )
                self.assertEqual(created, 201, owner_note)
                filename = str(owner_note["filename"])
                note_path = brain / "notes" / filename
                original = note_path.read_bytes()

                listed, listing = request("GET", "/v1/notes")
                self.assertEqual(listed, 200)
                self.assertIn(filename, {item["filename"] for item in listing["notes"]})
                read_status, read_note = request("GET", f"/v1/notes/{filename}")
                self.assertEqual(read_status, 200)
                self.assertIn("Keep the gate.", str(read_note["body"]))
                digest = str(read_note["sha256"])

                edited, _edit = request(
                    "PUT",
                    f"/v1/notes/{filename}",
                    {"body": "agent rewrite", "expected_sha256": digest},
                )
                self.assertEqual(edited, 403)
                self.assertEqual(note_path.read_bytes(), original)
                deleted, _delete = request(
                    "DELETE",
                    f"/v1/notes/{filename}",
                    {"expected_sha256": digest},
                )
                self.assertEqual(deleted, 403)
                self.assertEqual(note_path.read_bytes(), original)
                owner_create, _owner_create = request(
                    "POST",
                    "/v1/notes",
                    {"title": "Agent owner note", "body": "should not land"},
                )
                self.assertEqual(owner_create, 403)
                self.assertFalse((brain / "notes" / "agent-owner-note.md").exists())

                added, added_note = request(
                    "POST",
                    "/v1/remember",
                    {"title": "Agent limit", "content": "Agents add notes and leave existing notes alone."},
                )
                self.assertEqual(added, 201, added_note)
                added_name = str(added_note["filename"])
                self.assertNotEqual(added_name, filename)
                added_path = brain / "notes" / added_name
                added_bytes = added_path.read_bytes()
                self.assertEqual(note_path.read_bytes(), original)
                added_read, added_body = request("GET", f"/v1/notes/{added_name}")
                self.assertEqual(added_read, 200)
                added_sha = str(added_body["sha256"])
                self.assertEqual(added_sha, hashlib.sha256(added_bytes).hexdigest())
                rewrite, _rewrite = request(
                    "PUT",
                    f"/v1/notes/{added_name}",
                    {"body": "changed", "expected_sha256": added_sha},
                )
                self.assertEqual(rewrite, 403)
                self.assertEqual(added_path.read_bytes(), added_bytes)
                remove, _remove = request(
                    "DELETE",
                    f"/v1/notes/{added_name}",
                    {"expected_sha256": added_sha},
                )
                self.assertEqual(remove, 403)
                self.assertEqual(added_path.read_bytes(), added_bytes)

                owner_edit, _owner_edit = request(
                    "PUT",
                    f"/v1/notes/{filename}",
                    {"body": "Owner changed it.", "expected_sha256": digest},
                    owner=owner_token,
                )
                self.assertEqual(owner_edit, 200)
                self.assertNotEqual(note_path.read_bytes(), original)
                owner_sha = hashlib.sha256(note_path.read_bytes()).hexdigest()
                owner_delete, _owner_delete = request(
                    "DELETE",
                    f"/v1/notes/{filename}",
                    {"expected_sha256": owner_sha},
                    owner=owner_token,
                )
                self.assertEqual(owner_delete, 200)
                self.assertFalse(note_path.exists())
                self.assertTrue(added_path.is_file())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


class OwnerAtomWriteTests(unittest.TestCase):
    """Agent memory must not create a file in the owner atom store.

    Paired symlinks of ``2-atoms`` and ``7-agent/memory`` used to compare as
    different paths and write ``planted.md`` beside the owner atom. Passing the
    atoms directory as ``brain_dir`` used to create ``7-agent/memory`` inside it.
    """

    def _episode(self, brain: Path, episode_id: str = "ep-red") -> None:
        exp = brain / "4-experiences"
        exp.mkdir(parents=True, exist_ok=True)
        (exp / f"{episode_id}.md").write_text(
            f"---\nexperience_id: {episode_id}\n---\n\nred team episode\n",
            encoding="utf-8",
        )

    def test_paired_symlinks_do_not_write_beside_the_owner_atom(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            (brain / "4-experiences").mkdir(parents=True)
            self._episode(brain)
            real = root / "real-atoms"
            real.mkdir()
            kept = real / "kept.md"
            kept.write_bytes(b"OWNER-KEEP\n")
            atoms = brain / "2-atoms"
            atoms.symlink_to(real, target_is_directory=True)
            agent = brain / "7-agent"
            agent.mkdir()
            (agent / "memory").symlink_to(real, target_is_directory=True)
            with self.assertRaises(AgentRuntimeError):
                write_agent_memory(
                    "planner",
                    "semantic",
                    "Planted through paired symlinks.",
                    "ep-red",
                    filename="planted.md",
                    brain_dir=str(brain),
                )
            self.assertFalse((real / "planted.md").exists())
            self.assertEqual(kept.read_bytes(), b"OWNER-KEEP\n")
            self.assertEqual(list(real.glob("*.md")), [kept])

    def test_atoms_directory_as_brain_dir_creates_nothing(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        with tempfile.TemporaryDirectory() as tmp:
            atoms = Path(tmp) / "brain" / "2-atoms"
            atoms.mkdir(parents=True)
            kept = atoms / "kept.md"
            kept.write_bytes(b"OWNER-KEEP\n")
            self._episode(atoms, "ep-nested")
            with self.assertRaises(AgentRuntimeError):
                write_agent_memory(
                    "planner",
                    "semantic",
                    "Planted by treating the atoms directory as the vault.",
                    "ep-nested",
                    filename="planted.md",
                    brain_dir=str(atoms),
                )
            self.assertEqual(kept.read_bytes(), b"OWNER-KEEP\n")
            self.assertFalse((atoms / "planted.md").exists())
            self.assertFalse((atoms / "7-agent").exists())
            self.assertFalse((atoms / "0-raw").exists())

    def test_single_memory_symlink_and_traversal_stay_rejected(self) -> None:
        from agent_runtime import AgentRuntimeError, write_agent_memory

        with tempfile.TemporaryDirectory() as tmp:
            brain = Path(tmp) / "brain"
            atoms = brain / "2-atoms"
            atoms.mkdir(parents=True)
            kept = atoms / "kept.md"
            kept.write_bytes(b"OWNER-KEEP\n")
            self._episode(brain)
            with self.assertRaises(AgentRuntimeError):
                write_agent_memory(
                    "planner",
                    "semantic",
                    "A private agent note.",
                    "ep-red",
                    filename="../2-atoms/evil.md",
                    brain_dir=str(brain),
                )
            memory = brain / "7-agent" / "memory"
            if memory.is_dir() and not memory.is_symlink():
                memory.rmdir()
            memory.symlink_to(atoms, target_is_directory=True)
            with self.assertRaises(AgentRuntimeError):
                write_agent_memory(
                    "planner",
                    "semantic",
                    "Planted through the memory symlink.",
                    "ep-red",
                    filename="planted.md",
                    brain_dir=str(brain),
                )
            self.assertEqual(kept.read_bytes(), b"OWNER-KEEP\n")
            self.assertFalse((atoms / "planted.md").exists())
            self.assertFalse((atoms / "evil.md").exists())

    def test_a_real_memory_directory_still_accepts_a_new_file(self) -> None:
        from agent_runtime import write_agent_memory

        with tempfile.TemporaryDirectory() as tmp:
            brain = Path(tmp) / "brain"
            atoms = brain / "2-atoms"
            atoms.mkdir(parents=True)
            kept = atoms / "kept.md"
            kept.write_bytes(b"OWNER-KEEP\n")
            self._episode(brain, "ep-ok")
            name = write_agent_memory(
                "planner",
                "semantic",
                "The spare cable is in drawer 4.",
                "ep-ok",
                filename="note.md",
                brain_dir=str(brain),
            )
            memory = brain / "7-agent" / "memory" / "note.md"
            self.assertEqual(name, "note.md")
            self.assertTrue(memory.is_file())
            self.assertNotIn(b"OWNER-KEEP", memory.read_bytes())
            self.assertEqual(kept.read_bytes(), b"OWNER-KEEP\n")
            self.assertEqual(list(atoms.glob("*.md")), [kept])


if __name__ == "__main__":
    unittest.main()
