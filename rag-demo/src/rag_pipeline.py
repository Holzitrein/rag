"""
RAG Pipeline: orchestrates retrieval + LLM generation via Anthropic Claude.
Also provides a baseline (no-context) generation for comparison.
"""

from __future__ import annotations

import os
import time

import anthropic
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from embedder import EmbeddingIndex
from retriever import RetrievalResult, retrieve

load_dotenv()

MODEL_ID = "claude-haiku-4-5-20251001"   # fast & cheap for evaluation runs
MAX_TOKENS = 512


SYSTEM_PROMPT_RAG = """You are an expert SRE (Site Reliability Engineer) assistant.
You analyze monitoring alerts and generate structured incident analysis reports.
Use ONLY the provided context documents to answer. If the context is insufficient, say so.
Be concise and actionable."""

SYSTEM_PROMPT_BASELINE = """You are an expert SRE (Site Reliability Engineer) assistant.
You analyze monitoring alerts and generate structured incident analysis reports.
Be concise and actionable."""

USER_PROMPT_RAG = """Alert received:
{alert}

Relevant context from the knowledge base:
{context}

Based on the context above, provide:
1. Most likely root cause
2. Immediate diagnostic steps (top 3)
3. Recommended resolution actions (top 3)
4. SLO impact assessment
"""

USER_PROMPT_BASELINE = """Alert received:
{alert}

Provide:
1. Most likely root cause
2. Immediate diagnostic steps (top 3)
3. Recommended resolution actions (top 3)
4. SLO impact assessment
"""


def _call_llm(system: str, user: str, client: anthropic.Anthropic) -> tuple[str, float]:
    """Call Claude and return (response_text, latency_ms)."""
    t0 = time.perf_counter()
    message = client.messages.create(
        model=MODEL_ID,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    latency_ms = (time.perf_counter() - t0) * 1000
    return message.content[0].text, latency_ms


def run_rag(
    alert: str,
    emb_index: EmbeddingIndex,
    model: SentenceTransformer,
    client: anthropic.Anthropic,
    top_k: int = 5,
) -> dict:
    """Full RAG pipeline: retrieve context → generate answer."""
    retrieval: RetrievalResult = retrieve(alert, emb_index, model, top_k=top_k)

    user_prompt = USER_PROMPT_RAG.format(alert=alert, context=retrieval.context_text)
    answer, gen_latency_ms = _call_llm(SYSTEM_PROMPT_RAG, user_prompt, client)

    return {
        "answer": answer,
        "retrieval_latency_ms": retrieval.latency_ms,
        "generation_latency_ms": gen_latency_ms,
        "total_latency_ms": retrieval.latency_ms + gen_latency_ms,
        "retrieved_chunks": retrieval.chunks,
        "retrieval_scores": retrieval.scores,
        "context_text": retrieval.context_text,
        "mode": "rag",
    }


def run_baseline(alert: str, client: anthropic.Anthropic) -> dict:
    """Baseline: LLM without any retrieved context."""
    user_prompt = USER_PROMPT_BASELINE.format(alert=alert)
    answer, gen_latency_ms = _call_llm(SYSTEM_PROMPT_BASELINE, user_prompt, client)

    return {
        "answer": answer,
        "retrieval_latency_ms": 0.0,
        "generation_latency_ms": gen_latency_ms,
        "total_latency_ms": gen_latency_ms,
        "retrieved_chunks": [],
        "retrieval_scores": [],
        "context_text": "",
        "mode": "baseline",
    }
