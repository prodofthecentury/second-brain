# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Follow-up expansion guard: generated family, must-not-fire neighbours, SymPy on/off."""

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

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261225
INNER = "FOLLOWUP_GUARD_INNER"
N_TOPICS = 40

_VAULT = tempfile.TemporaryDirectory(prefix="sb-followup-guard-")
os.environ["BRAIN_VAULT_DIR"] = _VAULT.name
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.chat_threads import resolve_followup_query  # noqa: E402


def _tok(prefix: str, i: int) -> str:
    return f"{prefix}{i:03d}x"


def _history(topic: str, attr: str) -> list[dict[str, str]]:
    return [
        {"role": "user", "content": f"How does {topic} handle consensus?"},
        {"role": "assistant", "content": f"{topic} enforces deterministic {attr}."},
    ]


def generated_cases() -> tuple[list[tuple[str, list[dict[str, str]], str]], list[tuple[str, list[dict[str, str]], str]]]:
    must_expand: list[tuple[str, list[dict[str, str]], str]] = []
    must_not: list[tuple[str, list[dict[str, str]], str]] = []
    for i in range(N_TOPICS):
        topic, attr = _tok("shard", i), _tok("epoch", i)
        other, metal = _tok("weld", i), _tok("alum", i)
        hist = _history(topic, attr)
        must_expand.extend(
            [
                (f"What {attr} does it enforce?", hist, topic),
                ("that one", hist, topic),
                ("what about the second", hist, topic),
                ("what about it?", hist, topic),
                ("How about the other one?", hist, topic),
                ("explain more", hist, topic),
                ("and the voltage?", hist, topic),
                ("does it need flux?", hist, topic),
            ]
        )
        must_not.extend(
            [
                (f"How does {other} work on {metal}?", hist, topic),
                (f"Why does {metal} rust?", hist, topic),
                (f"When should I preheat {metal}?", hist, topic),
                (f"What about {other} on {metal}?", hist, topic),
                (f"Is it true that {metal} is stronger than steel?", hist, topic),
                (f"{other} temperatures?", hist, topic),
                (f"Tell me about {other} filler rods", hist, topic),
                (f"What is the melting point of {metal}?", hist, topic),
                (f"this week {other} hours", hist, topic),
                (f"Show me the argon flow rate for {metal}", hist, topic),
            ]
        )
    return must_expand, must_not


def dataset_hash() -> str:
    expand, nofire = generated_cases()
    blob = json.dumps(
        {
            "seed": SEED,
            "expand": [(q, h) for q, h, _ in expand],
            "not": [(q, h) for q, h, _ in nofire],
        },
        sort_keys=True,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class FollowupExpansionGuardTests(unittest.TestCase):
    def test_generated_must_expand_family(self) -> None:
        expand, _ = generated_cases()
        misses = []
        for query, hist, topic in expand:
            resolved, was_expanded = resolve_followup_query(query, hist)
            if not was_expanded or topic not in resolved:
                misses.append((query, resolved, was_expanded))
        self.assertEqual(misses, [], f"false negatives: {misses[:5]}")
        print(f"FOLLOWUP_EXPAND_CASES {len(expand)} FN {len(misses)}")

    def test_generated_must_not_fire_family(self) -> None:
        _, nofire = generated_cases()
        hits = []
        for query, hist, topic in nofire:
            resolved, was_expanded = resolve_followup_query(query, hist)
            if was_expanded or topic in resolved or resolved != query:
                hits.append((query, resolved, was_expanded))
        self.assertEqual(hits, [], f"false positives: {hits[:5]}")
        print(f"FOLLOWUP_NOFIRE_CASES {len(nofire)} FP {len(hits)}")

    def test_neighbour_pairs_anaphor_vs_self_contained(self) -> None:
        fails = []
        for i in range(N_TOPICS):
            topic, attr = _tok("shard", i), _tok("epoch", i)
            other, metal = _tok("weld", i), _tok("alum", i)
            hist = _history(topic, attr)
            pairs = [
                (f"What {attr} does it enforce?", f"What {attr} does {topic} enforce?"),
                ("that one", f"{other} settings"),
                ("what about the second", f"What about {other} on {metal}?"),
                ("does it need flux?", f"Does {other} need flux on {metal}?"),
            ]
            for fire_q, quiet_q in pairs:
                fired, fire_exp = resolve_followup_query(fire_q, hist)
                quiet, quiet_exp = resolve_followup_query(quiet_q, hist)
                if not fire_exp or topic not in fired:
                    fails.append(("fn", fire_q, fired))
                if quiet_exp or quiet != quiet_q:
                    fails.append(("fp", quiet_q, quiet))
        self.assertEqual(fails, [], f"neighbour failures: {fails[:5]}")
        print(f"FOLLOWUP_NEIGHBOUR_PAIRS {N_TOPICS * 4} FAIL {len(fails)}")

    def test_empty_history_and_self_contained_are_unchanged(self) -> None:
        q = "What is the melting point of copper?"
        self.assertEqual(resolve_followup_query(q, None), (q, False))
        self.assertEqual(resolve_followup_query(q, []), (q, False))
        hist = _history("shard000x", "epoch000x")
        self.assertEqual(resolve_followup_query(q, hist), (q, False))

    def test_chat_thread_history_uses_fake_temp_vault_only(self) -> None:
        from scripts.chat_threads import append_chat_turn, create_chat_thread, get_chat_thread

        brain = Path(_VAULT.name)
        self.assertTrue(brain.is_dir())
        thread = create_chat_thread(title="guard", brain_dir=str(brain))
        tid = thread["thread_id"]
        append_chat_turn(tid, "user", "How does shard000x handle consensus?", brain_dir=str(brain))
        append_chat_turn(tid, "assistant", "shard000x enforces epoch000x.", brain_dir=str(brain))
        turns = get_chat_thread(tid, brain_dir=str(brain))["turns"]
        hist = [{"role": t["role"], "content": t["content"]} for t in turns]
        resolved, expanded = resolve_followup_query("What epoch does it enforce?", hist)
        self.assertTrue(expanded)
        self.assertIn("shard000x", resolved)
        quiet, quiet_exp = resolve_followup_query("How does weld000x work on alum000x?", hist)
        self.assertFalse(quiet_exp)
        self.assertEqual(quiet, "How does weld000x work on alum000x?")

    def test_sympy_off_matches_sympy_on(self) -> None:
        if os.environ.get(INNER) == "1":
            self.skipTest("inner SymPy-off run")
        env = os.environ.copy()
        env[INNER] = "1"
        env["BRAIN_VAULT_DIR"] = _VAULT.name
        blocker = (
            "import sys\n"
            "class B:\n"
            "    def find_spec(self, n, *a):\n"
            "        if n.split('.')[0]=='sympy':\n"
            "            raise ImportError('sympy blocked')\n"
            "sys.meta_path.insert(0, B())\n"
            "import unittest\n"
            "suite = unittest.defaultTestLoader.loadTestsFromName("
            "'scripts.followup_expansion_guard_tests.FollowupExpansionGuardTests')\n"
            "result = unittest.TextTestRunner(verbosity=1).run(suite)\n"
            "raise SystemExit(0 if result.wasSuccessful() else 1)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", blocker],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_dataset_hash_is_stable(self) -> None:
        digest = dataset_hash()
        print(f"FOLLOWUP_DATASET_SHA256 {digest}")
        self.assertEqual(len(digest), 64)
        expand, nofire = generated_cases()
        self.assertEqual(len(expand), N_TOPICS * 8)
        self.assertEqual(len(nofire), N_TOPICS * 10)


if __name__ == "__main__":
    print(f"FOLLOWUP_DATASET_SHA256 {dataset_hash()}")
    unittest.main()
