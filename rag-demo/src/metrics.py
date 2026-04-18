"""
Metrics for evaluating RAG vs Baseline responses.

Metrics computed:
  - Retrieval: Precision@K, Recall@K, MRR, mean cosine score
  - Generation: ROUGE-L (answer similarity to reference)
  - Latency: retrieval_ms, generation_ms, total_ms
  - Faithfulness proxy: context coverage (fraction of reference keywords found in context)
"""

from __future__ import annotations

import re
from collections import Counter

from rouge_score import rouge_scorer

from retriever import mean_reciprocal_rank, precision_at_k, recall_at_k

_scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)


def rouge_l(hypothesis: str, reference: str) -> float:
    scores = _scorer.score(reference, hypothesis)
    return scores["rougeL"].fmeasure


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\b[a-z]{3,}\b", text.lower())


def context_coverage(reference: str, context: str) -> float:
    """Fraction of unique reference content words found in the context."""
    ref_words = set(_tokenize(reference))
    if not ref_words:
        return 0.0
    ctx_words = set(_tokenize(context))
    hits = ref_words & ctx_words
    return len(hits) / len(ref_words)


def compute_metrics(
    rag_result: dict,
    baseline_result: dict,
    test_case: dict,
) -> dict:
    """Compute all metrics for a single test case and return a flat dict."""
    relevant_docs = test_case["relevant_docs"]
    reference = test_case["reference_answer"]

    # --- Retrieval metrics (RAG only) ---
    retrieved_doc_ids = list({c.doc_id for c in rag_result["retrieved_chunks"]})
    p_at_k = precision_at_k(retrieved_doc_ids, relevant_docs)
    r_at_k = recall_at_k(retrieved_doc_ids, relevant_docs)
    mrr = mean_reciprocal_rank(retrieved_doc_ids, relevant_docs)
    mean_score = (
        sum(rag_result["retrieval_scores"]) / len(rag_result["retrieval_scores"])
        if rag_result["retrieval_scores"]
        else 0.0
    )

    # --- Generation metrics ---
    rag_rouge = rouge_l(rag_result["answer"], reference)
    base_rouge = rouge_l(baseline_result["answer"], reference)

    # --- Context coverage (faithfulness proxy) ---
    ctx_coverage = context_coverage(reference, rag_result["context_text"])

    return {
        "id": test_case["id"],
        "category": test_case["category"],
        # Retrieval
        "precision_at_k": round(p_at_k, 4),
        "recall_at_k": round(r_at_k, 4),
        "mrr": round(mrr, 4),
        "mean_cosine_score": round(mean_score, 4),
        # Generation quality
        "rag_rouge_l": round(rag_rouge, 4),
        "baseline_rouge_l": round(base_rouge, 4),
        "rouge_l_improvement": round(rag_rouge - base_rouge, 4),
        # Context faithfulness proxy
        "context_coverage": round(ctx_coverage, 4),
        # Latency (ms)
        "rag_retrieval_latency_ms": round(rag_result["retrieval_latency_ms"], 1),
        "rag_generation_latency_ms": round(rag_result["generation_latency_ms"], 1),
        "rag_total_latency_ms": round(rag_result["total_latency_ms"], 1),
        "baseline_latency_ms": round(baseline_result["total_latency_ms"], 1),
    }


def aggregate_metrics(all_metrics: list[dict]) -> dict:
    """Compute mean of all numeric fields across test cases."""
    if not all_metrics:
        return {}
    numeric_keys = [
        k for k, v in all_metrics[0].items()
        if isinstance(v, (int, float)) and k not in ("id",)
    ]
    agg = {}
    for key in numeric_keys:
        values = [m[key] for m in all_metrics]
        agg[f"mean_{key}"] = round(sum(values) / len(values), 4)
    agg["num_test_cases"] = len(all_metrics)
    return agg
