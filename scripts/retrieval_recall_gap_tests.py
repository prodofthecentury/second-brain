# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Highest-spec tests for the retrieval recall gaps.

These tests prove four invariants:

1. Dense admission still needs a shared word or stem. Cosine similarity never
   admits an atom by itself, including similarity 1.0.
2. A complete lexical miss may consult the dense index once, and only through
   that same gate.
3. Clause planning searches the original query plus at most three clauses.
4. Lexical FTS5 still answers when Ollama cannot embed.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from config import EMBED_MODEL  # noqa: E402
from index_manifest import build_index_manifest, write_index_manifest  # noqa: E402
from lexical_store import rebuild_lexical_index  # noqa: E402
from ollama_utils import EmbeddingUnavailableError  # noqa: E402
from query_planner import plan_subqueries  # noqa: E402
from recall import (  # noqa: E402
    RecallOptions,
    RecallResult,
    candidate_has_semantic_corroboration,
    consume_last_degradation_warning,
    cosine_distance_to_similarity,
    rerank_candidates,
    search_lexical_memory,
    search_memory,
)
from vector_store import get_vector_collection  # noqa: E402


def _atom(atom_id: str, claim: str, evidence: str, *, accepted: bool) -> str:
    status = "accepted" if accepted else "pending"
    claim_state = "human_reviewed" if accepted else "candidate"
    return (
        f"---\n"
        f"id: {atom_id}\n"
        f"type: atom\n"
        f"memory_type: semantic\n"
        f"claim_state: {claim_state}\n"
        f"review_status: {status}\n"
        f"origin: user_local\n"
        f"---\n"
        f"\n"
        f"## Claim\n"
        f"{claim}\n"
        f"\n"
        f"## Evidence\n"
        f"{evidence}\n"
    )


def _hit(filename: str, score: float = 1.0) -> RecallResult:
    return RecallResult(
        filename=filename,
        content=filename,
        source="lexical",
        score=score,
        similarity=0.5,
        review_status="accepted",
        memory_type="semantic",
        confidence=0.9,
        importance=0.9,
    )


class DenseAdmissionGateTests(unittest.TestCase):
    """Cosine is never an admission signal. A shared word or stem still is."""

    def setUp(self) -> None:
        self.logs = _atom(
            "logs-atom",
            "Lexical retrieval indexes structured logs without an embedding model.",
            "Structured JSON logs contain request IDs for tracing and avoid logging PII.",
            accepted=True,
        )
        self.stem_atom = _atom(
            "stem-atom",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
            accepted=True,
        )

    def test_similarity_scale_used_by_the_gate(self) -> None:
        self.assertEqual(cosine_distance_to_similarity(0.0), 1.0)
        self.assertEqual(cosine_distance_to_similarity(0.05), 0.975)
        self.assertEqual(cosine_distance_to_similarity(0.20), 0.9)
        self.assertEqual(cosine_distance_to_similarity(0.28), 0.86)
        self.assertEqual(cosine_distance_to_similarity(2.0), 0.0)

    def test_cosine_alone_never_admits_an_atom(self) -> None:
        query = "What is the owner's favorite battery chemistry?"
        for distance in (0.0, 0.05, 0.20):
            with self.subTest(distance=distance):
                self.assertGreaterEqual(cosine_distance_to_similarity(distance), 0.9)
                self.assertFalse(
                    candidate_has_semantic_corroboration(query, self.logs, distance=distance)
                )

    def test_one_shared_word_does_not_admit_a_two_term_query(self) -> None:
        # "logs" is the only shared token. Similarity 0.975 must not open the gate.
        query = "What does the owner prefer for logs?"
        self.assertFalse(
            candidate_has_semantic_corroboration(query, self.logs, distance=0.05)
        )

    def test_two_shared_words_admit_even_when_cosine_is_zero(self) -> None:
        query = "How should logs be formatted so requests are traceable and PII is protected?"
        self.assertEqual(cosine_distance_to_similarity(2.0), 0.0)
        self.assertTrue(
            candidate_has_semantic_corroboration(query, self.logs, distance=2.0)
        )

    def test_single_term_stem_admits_without_a_high_cosine(self) -> None:
        # "indexing" and "indexes" share the stem "index". Similarity 0.5 is below
        # both historical cosine cutoffs (0.86 and 0.90) and still admits.
        self.assertLess(cosine_distance_to_similarity(1.0), 0.86)
        self.assertTrue(
            candidate_has_semantic_corroboration("indexing", self.stem_atom, distance=1.0)
        )

    def test_a_stem_does_not_bypass_the_two_term_overlap_rule(self) -> None:
        self.assertFalse(
            candidate_has_semantic_corroboration(
                "indexing widgets",
                self.stem_atom,
                distance=0.0,
            )
        )

    def test_rerank_drops_cosine_only_and_one_word_hits(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            atoms_dir = Path(temp_dir) / "2-atoms"
            atoms_dir.mkdir()
            (atoms_dir / "accepted.md").write_text(self.logs, encoding="utf-8")
            digest = hashlib.sha256(self.logs.encode("utf-8")).hexdigest()
            payload = {
                "documents": [[self.logs]],
                "metadatas": [[{"filename": "accepted.md", "content_sha256": digest}]],
                "distances": [[0.05]],
            }
            with patch("recall.approved_revision_is_current", return_value=True):
                battery = rerank_candidates(
                    payload,
                    RecallOptions(n_results=1, enable_reranker=False, follow_links=False),
                    query="What is the owner's favorite battery chemistry?",
                    atoms_dir=str(atoms_dir),
                )
                one_word = rerank_candidates(
                    payload,
                    RecallOptions(n_results=1, enable_reranker=False, follow_links=False),
                    query="What does the owner prefer for logs?",
                    atoms_dir=str(atoms_dir),
                )
                paraphrase = rerank_candidates(
                    payload,
                    RecallOptions(n_results=1, enable_reranker=False, follow_links=False),
                    query="How should logs be formatted so requests are traceable and PII is protected?",
                    atoms_dir=str(atoms_dir),
                )
            self.assertEqual(battery, [])
            self.assertEqual(one_word, [])
            self.assertEqual([item.filename for item in paraphrase], ["accepted.md"])


class _Vault(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.atoms = self.root / "2-atoms"
        self.atoms.mkdir()
        self.index_path = self.root / "lexical.sqlite3"
        self.chroma = self.root / ".chroma"
        self.chroma.mkdir()
        self._approval = patch("recall.approved_revision_is_current", return_value=True)
        self._approval.start()
        self.addCleanup(self._approval.stop)

    def write(self, filename: str, claim: str, evidence: str, *, accepted: bool = True) -> str:
        text = _atom(Path(filename).stem, claim, evidence, accepted=accepted)
        (self.atoms / filename).write_text(text, encoding="utf-8")
        return text

    def build_lexical(self) -> None:
        rebuild_lexical_index(str(self.atoms), str(self.index_path))

    def build_dense(self, vectors: dict[str, list[float]]) -> None:
        names = sorted(vectors)
        manifest = build_index_manifest(
            atoms_dir=str(self.atoms),
            collection_name="atoms",
            embedding_model=EMBED_MODEL,
            embedding_dimensions=len(next(iter(vectors.values()))),
            indexed_count=len(names),
        )
        write_index_manifest(str(self.chroma), manifest)
        generation = str(manifest["generation_id"])
        collection = get_vector_collection(str(self.chroma), name="atoms", create=True, prefer_json=True)
        try:
            documents = []
            embeddings = []
            metadatas = []
            ids = []
            for filename in names:
                text = (self.atoms / filename).read_text(encoding="utf-8")
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                documents.append(text)
                embeddings.append(vectors[filename])
                metadatas.append(
                    {
                        "filename": filename,
                        "embedding_model": EMBED_MODEL,
                        "embedding_dimensions": len(vectors[filename]),
                        "content_sha256": digest,
                        "index_generation": generation,
                    }
                )
                ids.append(filename)
            collection.upsert(documents=documents, embeddings=embeddings, metadatas=metadatas, ids=ids)
        finally:
            collection.close()

    def search(self, query: str, mode: str = "auto"):
        return search_memory(
            query,
            RecallOptions(n_results=5, follow_links=False, enable_reranker=False, retrieval_mode=mode),
            atoms_dir=str(self.atoms),
            index_path=str(self.index_path),
            chroma_path=str(self.chroma),
        )


class CompleteMissAndLexicalPathTests(_Vault):
    def test_lexical_fts5_answers_when_ollama_cannot_embed(self) -> None:
        self.write(
            "logs.md",
            "Lexical retrieval indexes structured logs without an embedding model.",
            "Structured JSON logs contain request IDs for tracing.",
        )
        self.build_lexical()
        with sqlite3.connect(self.index_path) as connection:
            row = connection.execute(
                "SELECT sql FROM sqlite_master WHERE name = 'atoms_fts'"
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertIn("fts5", str(row[0]).lower())

        def _refuse_embed(*_args, **_kwargs):
            raise EmbeddingUnavailableError("ollama absent")

        with patch("ollama_utils.embed_text", side_effect=_refuse_embed) as embed:
            direct, neighbors = search_lexical_memory(
                "structured logs",
                RecallOptions(n_results=5, follow_links=False, enable_reranker=False, retrieval_mode="lexical"),
                atoms_dir=str(self.atoms),
                index_path=str(self.index_path),
            )
            auto_direct, _ = self.search("structured logs", mode="auto")
        self.assertEqual(embed.call_count, 0)
        self.assertEqual([item.filename for item in direct], ["logs.md"])
        self.assertEqual(direct[0].source, "lexical")
        self.assertEqual(neighbors, [])
        self.assertEqual([item.filename for item in auto_direct], ["logs.md"])
        self.assertNotIn("retrieval_fallback:dense", auto_direct[0].match_reasons)

    def test_lexical_hit_does_not_open_a_dense_call(self) -> None:
        self.write(
            "logs.md",
            "Lexical retrieval indexes structured logs without an embedding model.",
            "Structured JSON logs contain request IDs for tracing.",
        )
        self.write(
            "battery.md",
            "Lithium cobalt battery chemistry is unrelated to this vault.",
            "Favorite chemistry is not stored in this atom.",
        )
        self.build_lexical()
        self.build_dense({"logs.md": [0.0, 1.0, 0.0, 0.0], "battery.md": [1.0, 0.0, 0.0, 0.0]})

        def _embed(_query, model=None):
            self.assertEqual(model, EMBED_MODEL)
            return [1.0, 0.0, 0.0, 0.0]

        with patch("ollama_utils.embed_text", side_effect=_embed) as embed:
            direct, _ = self.search("structured logs", mode="auto")
        self.assertEqual(embed.call_count, 0)
        self.assertEqual([item.filename for item in direct], ["logs.md"])

    def test_complete_miss_uses_dense_once_through_the_overlap_gate(self) -> None:
        stem = self.write(
            "stem-atom.md",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
        )
        trap = self.write(
            "battery.md",
            "Lithium cobalt battery chemistry is unrelated to this vault.",
            "Favorite chemistry is not stored in this atom.",
        )
        self.assertNotIn("indexing", stem.casefold())
        self.assertNotIn("indexing", trap.casefold())
        self.build_lexical()
        # The trap is a perfect cosine match. The stem atom is orthogonal.
        self.build_dense({"stem-atom.md": [0.0, 1.0, 0.0, 0.0], "battery.md": [1.0, 0.0, 0.0, 0.0]})

        lexical_direct, _ = self.search("indexing", mode="lexical")
        self.assertEqual(lexical_direct, [])

        def _embed(_query, model=None):
            return [1.0, 0.0, 0.0, 0.0]

        consume_last_degradation_warning()
        with patch("ollama_utils.embed_text", side_effect=_embed) as embed:
            direct, neighbors = self.search("indexing", mode="auto")
        self.assertEqual(embed.call_count, 1)
        self.assertEqual([item.filename for item in direct], ["stem-atom.md"])
        self.assertIn("retrieval_fallback:dense", direct[0].match_reasons)
        self.assertEqual(neighbors, [])
        self.assertIsNone(consume_last_degradation_warning())

    def test_explicit_dense_mode_still_rejects_cosine_only(self) -> None:
        self.write(
            "stem-atom.md",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
        )
        self.write(
            "battery.md",
            "Lithium cobalt battery chemistry is unrelated to this vault.",
            "Favorite chemistry is not stored in this atom.",
        )
        self.build_lexical()
        self.build_dense({"stem-atom.md": [0.0, 1.0, 0.0, 0.0], "battery.md": [1.0, 0.0, 0.0, 0.0]})

        with patch("ollama_utils.embed_text", return_value=[1.0, 0.0, 0.0, 0.0]):
            direct, _ = self.search("indexing", mode="dense")
        self.assertEqual([item.filename for item in direct], ["stem-atom.md"])
        self.assertNotIn("retrieval_fallback:dense", direct[0].match_reasons)

    def test_complete_miss_with_ollama_down_returns_the_empty_lexical_result(self) -> None:
        self.write(
            "stem-atom.md",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
        )
        self.build_lexical()
        self.build_dense({"stem-atom.md": [0.0, 1.0, 0.0, 0.0]})

        def _refuse(*_args, **_kwargs):
            raise EmbeddingUnavailableError("ollama absent")

        consume_last_degradation_warning()
        with patch("ollama_utils.embed_text", side_effect=_refuse) as embed:
            direct, neighbors = self.search("indexing", mode="auto")
        self.assertEqual(embed.call_count, 1)
        self.assertEqual(direct, [])
        self.assertEqual(neighbors, [])
        warning = consume_last_degradation_warning()
        self.assertIsNotNone(warning)
        self.assertIn("FTS5", warning or "")

    def test_missing_dense_index_does_not_call_ollama(self) -> None:
        self.write(
            "stem-atom.md",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
        )
        self.build_lexical()
        os.rmdir(self.chroma)

        def _refuse(*_args, **_kwargs):
            raise AssertionError("embed must not run when the dense index is absent")

        with patch("ollama_utils.embed_text", side_effect=_refuse):
            direct, _ = self.search("indexing", mode="auto")
        self.assertEqual(direct, [])

    def test_lexical_mode_complete_miss_never_calls_dense(self) -> None:
        self.write(
            "stem-atom.md",
            "The refinery indexes approved atoms before serving them.",
            "Serving uses the approved revision set.",
        )
        self.build_lexical()
        self.build_dense({"stem-atom.md": [1.0, 0.0, 0.0, 0.0]})

        def _refuse(*_args, **_kwargs):
            raise AssertionError("lexical mode must not embed")

        with patch("ollama_utils.embed_text", side_effect=_refuse) as embed:
            direct, _ = self.search("indexing", mode="lexical")
        self.assertEqual(embed.call_count, 0)
        self.assertEqual(direct, [])


class ClausePlannerTests(_Vault):
    def test_plan_keeps_original_plus_at_most_three_clauses(self) -> None:
        original = (
            "alpha policy and beta rollback and gamma audit and delta review and epsilon drift"
        )
        planned = plan_subqueries(original)
        self.assertEqual(
            planned,
            (
                original,
                "alpha policy",
                "beta rollback",
                "gamma audit",
            ),
        )
        self.assertNotIn("delta review", planned)
        self.assertNotIn("epsilon drift", planned)
        self.assertLessEqual(len(planned), 4)

    def test_plan_splits_and_versus_vs_and_semicolon(self) -> None:
        self.assertEqual(
            plan_subqueries("alpha policy and beta rollback"),
            ("alpha policy and beta rollback", "alpha policy", "beta rollback"),
        )
        self.assertEqual(
            plan_subqueries("Alpha Policy AND Beta Rollback"),
            ("Alpha Policy AND Beta Rollback", "Alpha Policy", "Beta Rollback"),
        )
        self.assertEqual(
            plan_subqueries("alpha policy versus beta rollback"),
            ("alpha policy versus beta rollback", "alpha policy", "beta rollback"),
        )
        self.assertEqual(
            plan_subqueries("alpha policy vs beta rollback"),
            ("alpha policy vs beta rollback", "alpha policy", "beta rollback"),
        )
        self.assertEqual(
            plan_subqueries("alpha policy; beta rollback"),
            ("alpha policy; beta rollback", "alpha policy", "beta rollback"),
        )
        self.assertEqual(
            plan_subqueries("alpha policy;beta rollback"),
            ("alpha policy;beta rollback", "alpha policy", "beta rollback"),
        )

    def test_short_clause_is_dropped_and_later_clauses_do_not_backfill(self) -> None:
        query = "alpha policy and x and beta rollback and gamma audit and delta review"
        self.assertEqual(
            plan_subqueries(query),
            (query, "alpha policy", "beta rollback"),
        )
        self.assertEqual(plan_subqueries("alpha and beta and gamma"), ("alpha and beta and gamma",))
        self.assertEqual(plan_subqueries("android policy for structured logs"), ("android policy for structured logs",))
        self.assertEqual(plan_subqueries("alpha policy"), ("alpha policy",))
        self.assertEqual(plan_subqueries("   "), ())

    def test_single_clause_searches_once(self) -> None:
        recorded: list[str] = []

        def _wrap(query, options=None, **kwargs):
            recorded.append(query)
            return [], []

        with patch("recall._search_memory_once", side_effect=_wrap):
            search_memory("alpha policy for structured logs", RecallOptions(retrieval_mode="lexical"))
        self.assertEqual(recorded, ["alpha policy for structured logs"])

    def test_five_clauses_search_original_plus_first_three_only(self) -> None:
        query = "alpha policy and beta rollback and gamma audit and delta review and epsilon drift"
        recorded: list[str] = []

        def _wrap(query_text, options=None, **kwargs):
            recorded.append(query_text)
            return [], []

        planner_calls: list[str] = []
        real_plan = plan_subqueries

        def _plan(text: str):
            planner_calls.append(text)
            return real_plan(text)

        with patch("recall.plan_subqueries", side_effect=_plan), patch(
            "recall._search_memory_once", side_effect=_wrap
        ):
            search_memory(query, RecallOptions(retrieval_mode="lexical"))
        self.assertEqual(planner_calls, [query])
        self.assertEqual(
            recorded,
            [query, "alpha policy", "beta rollback", "gamma audit"],
        )

    def test_original_hit_ranks_ahead_of_clause_only_hits_and_cap_holds(self) -> None:
        query = "alpha policy and beta rollback"

        def _wrap(query_text, options=None, **kwargs):
            if query_text == query:
                return [_hit("full.md", score=0.2)], []
            if query_text == "alpha policy":
                return [_hit("alpha.md", score=0.9), _hit("full.md", score=0.9)], []
            if query_text == "beta rollback":
                return [_hit("beta.md", score=0.95)], [_hit("neighbor.md")]
            raise AssertionError(query_text)

        with patch("recall._search_memory_once", side_effect=_wrap):
            direct, neighbors = search_memory(
                query,
                RecallOptions(n_results=6, retrieval_mode="lexical", follow_links=False),
            )
            capped, _ = search_memory(
                query,
                RecallOptions(n_results=1, retrieval_mode="lexical", follow_links=False),
            )
        self.assertEqual([item.filename for item in direct], ["full.md", "alpha.md", "beta.md"])
        self.assertIn("clause:original", direct[0].match_reasons)
        self.assertIn("clause:1", direct[1].match_reasons)
        self.assertIn("clause:2", direct[2].match_reasons)
        self.assertEqual([item.filename for item in neighbors], ["neighbor.md"])
        self.assertEqual([item.filename for item in capped], ["full.md"])

    def test_clause_search_returns_both_approved_atoms_and_drops_the_trap(self) -> None:
        self.write(
            "full.md",
            "Alpha policy governs beta rollback for the generation store.",
            "Alpha policy and beta rollback are both owner approved.",
        )
        self.write(
            "alpha.md",
            "Alpha policy names the owner of the generation store.",
            "Alpha policy is the only rule in this atom.",
        )
        self.write(
            "beta.md",
            "Beta rollback restores the previous generation snapshot.",
            "Beta rollback is the only procedure in this atom.",
        )
        self.write(
            "trap.md",
            "Gamma quarantine holds unapproved battery notes.",
            "Gamma quarantine must stay out of trusted recall.",
            accepted=False,
        )
        self.build_lexical()
        direct, _ = self.search("alpha policy and beta rollback", mode="lexical")
        names = [item.filename for item in direct]
        self.assertIn("full.md", names)
        self.assertIn("alpha.md", names)
        self.assertIn("beta.md", names)
        self.assertNotIn("trap.md", names)
        self.assertLess(names.index("full.md"), names.index("alpha.md"))
        self.assertLess(names.index("full.md"), names.index("beta.md"))
        self.assertIn("clause:original", direct[0].match_reasons)

        trap_direct, _ = self.search("alpha policy and gamma quarantine", mode="lexical")
        self.assertCountEqual([item.filename for item in trap_direct], ["alpha.md", "full.md"])
        self.assertNotIn("trap.md", [item.filename for item in trap_direct])

    def test_clause_planning_stays_on_fts5_when_ollama_is_absent(self) -> None:
        self.write(
            "alpha.md",
            "Alpha policy names the owner of the generation store.",
            "Alpha policy is the only rule in this atom.",
        )
        self.write(
            "beta.md",
            "Beta rollback restores the previous generation snapshot.",
            "Beta rollback is the only procedure in this atom.",
        )
        self.build_lexical()

        def _refuse(*_args, **_kwargs):
            raise EmbeddingUnavailableError("ollama absent")

        with patch("ollama_utils.embed_text", side_effect=_refuse) as embed:
            direct, _ = self.search("alpha policy and beta rollback", mode="lexical")
        self.assertEqual(embed.call_count, 0)
        self.assertCountEqual([item.filename for item in direct], ["alpha.md", "beta.md"])


if __name__ == "__main__":
    unittest.main()
