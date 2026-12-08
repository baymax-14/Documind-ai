"""Tests for hybrid vector + BM25 retrieval and multi-tenant security."""

import uuid
import pytest
from app.services.retrieval import RetrievalService, EmbeddingService, BM25Index, CrossEncoderReranker


def test_embedding_service_dimensions():
    embedder = EmbeddingService()
    vec = embedder.embed_text("DocuMind artificial intelligence")
    assert len(vec) == 384
    # Vector norm is approximately 1.0
    import math
    norm = math.sqrt(sum(x * x for x in vec))
    assert abs(norm - 1.0) < 1e-4



def test_embedding_is_stable_across_processes():
    """Vectors stored in Qdrant must match query vectors after a restart.

    Python's built-in hash() is salted per process, so embedding the same text
    under two different PYTHONHASHSEED values must still give the same vector.
    """
    import os
    import subprocess
    import sys

    code = (
        "from app.services.retrieval import EmbeddingService;"
        "v = EmbeddingService().embed_text('quarterly revenue growth');"
        "print(','.join(f'{x:.6f}' for x in v))"
    )
    outputs = []
    for seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        res = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, env=env, check=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        )
        outputs.append(res.stdout.strip())
    assert outputs[0] == outputs[1]

def test_bm25_scoring():
    bm25 = BM25Index()
    doc1 = uuid.uuid4()
    doc2 = uuid.uuid4()

    bm25.add_document(doc1, "The quick brown fox jumps over the lazy dog.")
    bm25.add_document(doc2, "Fast neural networks accelerate transformer inference.")

    scores = bm25.score("neural networks", {doc1, doc2})
    assert doc2 in scores
    assert doc1 not in scores or scores[doc2] > scores.get(doc1, 0)


def test_retrieval_service_tenant_isolation():
    service = RetrievalService()
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    doc_a = uuid.uuid4()
    doc_b = uuid.uuid4()
    chunk_a = uuid.uuid4()
    chunk_b = uuid.uuid4()

    service.index_chunk(
        chunk_id=chunk_a,
        document_id=doc_a,
        owner_id=user_a,
        document_name="UserA_Private.pdf",
        chunk_index=0,
        text="Confidential financial report of User A with secret numbers.",
        page_start=1,
    )

    service.index_chunk(
        chunk_id=chunk_b,
        document_id=doc_b,
        owner_id=user_b,
        document_name="UserB_Public.pdf",
        chunk_index=0,
        text="Public company announcement about quarterly revenue.",
        page_start=1,
    )

    # User B queries for secret financial report: MUST NOT see User A's chunks!
    results_user_b = service.hybrid_search(
        query="Confidential financial report secret numbers",
        owner_id=user_b,
        top_k=5,
    )
    assert all(r.document_id != doc_a for r in results_user_b)
    assert all(r.chunk_id != chunk_a for r in results_user_b)

    # User A queries: CAN see User A's chunk
    results_user_a = service.hybrid_search(
        query="Confidential financial report",
        owner_id=user_a,
        top_k=5,
    )
    assert len(results_user_a) > 0
    assert results_user_a[0].chunk_id == chunk_a
    assert results_user_a[0].document_name == "UserA_Private.pdf"


def test_reembed_stale_vectors_updates_old_points():
    """Points stored by an older embedding scheme are re-embedded from their text."""
    from types import SimpleNamespace

    class FakeQdrant:
        def __init__(self, points):
            self.points = {p.id: p for p in points}

        def scroll(self, collection_name, scroll_filter, limit, with_payload, with_vectors):
            stale = [
                p for p in self.points.values()
                if (p.payload or {}).get("embedding_version") != EmbeddingService.VERSION
            ]
            return stale[:limit], None

        def upsert(self, collection_name, points):
            for p in points:
                self.points[p.id] = SimpleNamespace(id=p.id, payload=p.payload, vector=p.vector)

    old = SimpleNamespace(id="a", payload={"text": "quarterly revenue growth"}, vector=[0.0])
    current = SimpleNamespace(
        id="b", payload={"text": "privacy", "embedding_version": EmbeddingService.VERSION}, vector=[1.0]
    )
    fake = FakeQdrant([old, current])

    service = RetrievalService()
    service._qdrant_client = fake

    assert service.reembed_stale_vectors(batch_size=1) == 1
    refreshed = fake.points["a"]
    assert refreshed.payload["embedding_version"] == EmbeddingService.VERSION
    assert refreshed.vector == service.embedding_service.embed_text("quarterly revenue growth")
    # running again finds nothing left to do
    assert service.reembed_stale_vectors() == 0


def test_unrelated_question_finds_no_evidence():
    """Shared function words ("of", "in") must not make a passage evidence."""
    service = RetrievalService()
    owner = uuid.uuid4()
    service.index_chunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        owner_id=owner,
        document_name="Physics_Notes.txt",
        chunk_index=0,
        text="Quantum entanglement is a physical phenomenon that occurs when a group of particles interact.",
    )
    results = service.hybrid_search(
        query="What were the exact revenue figures of XYZ Corp in 1923?",
        owner_id=owner,
        top_k=5,
    )
    assert results == []

    related = service.hybrid_search(query="How do particles interact?", owner_id=owner, top_k=5)
    assert len(related) == 1


def test_fallback_reranker_matches_whole_words():
    reranker = CrossEncoderReranker()
    reranker._model = None  # exercise the no-model fallback
    unrelated, related = reranker.rerank(
        "revenue in 1923",
        ["Particles interact in a group.", "Revenue in 1923 rose sharply."],
    )
    # "in" is a stop word and "interact" must not count as a hit for it
    assert unrelated == 0.0
    assert related > 0.5


@pytest.mark.asyncio
async def test_rebuild_index_from_db_restores_search_after_restart(db_session, monkeypatch):
    from app.models.chunk import DocumentChunk
    from app.models.document import Document, DocumentStatus
    import app.services.retrieval as retrieval

    owner = uuid.uuid4()
    ready = Document(owner_id=owner, filename="ready.txt", mime_type="text/plain", size_bytes=1,
                     storage_key="k1", checksum="c", status=DocumentStatus.READY)
    deleted = Document(owner_id=owner, filename="gone.txt", mime_type="text/plain", size_bytes=1,
                       storage_key="k2", checksum="c", status=DocumentStatus.DELETED)
    db_session.add_all([ready, deleted])
    await db_session.flush()
    db_session.add_all([
        DocumentChunk(document_id=ready.id, chunk_index=0, text="Photosynthesis converts sunlight into sugar.", extra_metadata={}),
        DocumentChunk(document_id=deleted.id, chunk_index=0, text="Photosynthesis secret from a deleted file.", extra_metadata={}),
    ])
    await db_session.flush()

    # A fresh service is what a restarted process starts with: empty in-memory indexes
    monkeypatch.setattr(retrieval, "_retrieval_service", RetrievalService())
    assert retrieval.get_retrieval_service().hybrid_search("photosynthesis sunlight", owner_id=owner) == []

    assert await retrieval.rebuild_index_from_db(db_session) >= 1  # other tests share this database
    hits = retrieval.get_retrieval_service().hybrid_search("photosynthesis sunlight", owner_id=owner)
    assert [h.document_name for h in hits] == ["ready.txt"]
