"""
Retriever: given a query, return the top-k most relevant chunks from the FAISS index.
Also computes context relevance score for metrics.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from sentence_transformers import SentenceTransformer

from embedder import Chunk, EmbeddingIndex


@dataclass
class RetrievalResult:
    chunks: list[Chunk]
    scores: list[float]           # cosine similarity scores
    latency_ms: float             # retrieval time in milliseconds
    context_text: str             # concatenated context for the LLM prompt


def retrieve(
    query: str,
    emb_index: EmbeddingIndex,
    model: SentenceTransformer,
    top_k: int = 5,
) -> RetrievalResult:
    """Embed query and return top_k relevant chunks with scores."""
    t0 = time.perf_counter()

    q_emb = model.encode([query], normalize_embeddings=True)
    q_emb = np.array(q_emb, dtype="float32")

    scores, indices = emb_index.index.search(q_emb, top_k)
    scores = scores[0].tolist()
    indices = indices[0].tolist()

    latency_ms = (time.perf_counter() - t0) * 1000

    chunks = [emb_index.chunks[i] for i in indices if i >= 0]
    valid_scores = [scores[j] for j, i in enumerate(indices) if i >= 0]

    # Build context string — include source doc name and chunk text
    context_parts = []
    seen_docs = set()
    for chunk, score in zip(chunks, valid_scores):
        header = f"[Source: {chunk.doc_id} | score: {score:.3f}]"
        context_parts.append(f"{header}\n{chunk.text}")
        seen_docs.add(chunk.doc_id)

    context_text = "\n\n---\n\n".join(context_parts)

    return RetrievalResult(
        chunks=chunks,
        scores=valid_scores,
        latency_ms=latency_ms,
        context_text=context_text,
    )


def precision_at_k(retrieved_doc_ids: list[str], relevant_doc_ids: list[str]) -> float:
    """P@K: fraction of retrieved docs that are in the relevant set."""
    if not retrieved_doc_ids:
        return 0.0
    hits = sum(1 for d in retrieved_doc_ids if d in relevant_doc_ids)
    return hits / len(retrieved_doc_ids)


def recall_at_k(retrieved_doc_ids: list[str], relevant_doc_ids: list[str]) -> float:
    """Recall@K: fraction of relevant docs that were retrieved."""
    if not relevant_doc_ids:
        return 1.0
    hits = sum(1 for d in relevant_doc_ids if d in retrieved_doc_ids)
    return hits / len(relevant_doc_ids)


def mean_reciprocal_rank(retrieved_doc_ids: list[str], relevant_doc_ids: list[str]) -> float:
    """MRR: reciprocal rank of the first relevant document in results."""
    for rank, doc_id in enumerate(retrieved_doc_ids, start=1):
        if doc_id in relevant_doc_ids:
            return 1.0 / rank
    return 0.0
