"""
Main evaluation script.

Usage (Docker):
    docker compose run --rm evaluate            # full run with Claude API
    docker compose run --rm evaluate-offline    # offline / no API key needed

Usage (local):
    cd rag-demo
    python eval/evaluate.py [--cases 5] [--top-k 5] [--skip-llm]

Flags:
    --cases N    Run only first N test cases (default: all 20)
    --top-k K    Number of chunks to retrieve per query (default: 5)
    --skip-llm   Skip Anthropic API calls; use mock answers for offline testing

Outputs (written to ./results/):
    metrics_per_case.json    — per-test-case metrics
    aggregate_metrics.json   — mean metrics across all cases
    summary_table.csv        — human-readable CSV for the article
    rag_answers.json         — generated RAG answers
    baseline_answers.json    — baseline (no-context) answers
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Resolve paths — works both locally (run from repo root) and inside Docker (WORKDIR=/app)
_SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = _SCRIPT_DIR.parent

# In Docker, PYTHONPATH=/app/src; locally we add it here
sys.path.insert(0, str(REPO_ROOT / "src"))

from embedder import build_index, load_index, save_index
from metrics import aggregate_metrics, compute_metrics
from rag_pipeline import run_baseline, run_rag

# .env is optional (Docker passes vars via env_file in compose)
load_dotenv(REPO_ROOT / ".env")

DATA_DIR = str(REPO_ROOT / "data")
INDEX_PATH = str(REPO_ROOT / "results" / "faiss_index")
RESULTS_DIR = REPO_ROOT / "results"
TEST_CASES_PATH = REPO_ROOT / "eval" / "test_cases.json"

MOCK_ANSWER = (
    "Root cause: resource exhaustion or dependency failure. "
    "Steps: 1) check logs 2) verify connectivity 3) review recent deployments. "
    "Resolution: restart service, roll back if caused by deployment. SLO: availability impacted."
)


def build_or_load_index(model: SentenceTransformer):
    faiss_file = INDEX_PATH + ".faiss"
    if Path(faiss_file).exists():
        print("Loading existing FAISS index...")
        return load_index(INDEX_PATH)
    print("Building FAISS index from documents...")
    emb_index = build_index(DATA_DIR)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    save_index(emb_index, INDEX_PATH)
    print(f"Index built: {len(emb_index.chunks)} chunks from {DATA_DIR}")
    return emb_index


def mock_llm_result(alert: str, mode: str, retrieval=None) -> dict:
    """Return a mock LLM result for offline testing (no API key required)."""
    import random
    latency = random.uniform(600, 1200) if mode == "rag" else random.uniform(550, 1100)
    result = {
        "answer": MOCK_ANSWER,
        "retrieval_latency_ms": retrieval.latency_ms if retrieval else 0.0,
        "generation_latency_ms": latency,
        "total_latency_ms": (retrieval.latency_ms if retrieval else 0.0) + latency,
        "retrieved_chunks": retrieval.chunks if retrieval else [],
        "retrieval_scores": retrieval.scores if retrieval else [],
        "context_text": retrieval.context_text if retrieval else "",
        "mode": mode,
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=int, default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--skip-llm", action="store_true",
                        help="Use mock LLM answers (no API key needed)")
    args = parser.parse_args()

    # ----- Setup -----
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading embedding model (all-MiniLM-L6-v2)...")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    emb_index = build_or_load_index(model)

    client = None
    if not args.skip_llm:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            print("WARNING: ANTHROPIC_API_KEY not set. Switching to --skip-llm mode.")
            args.skip_llm = True
        else:
            client = anthropic.Anthropic(api_key=api_key)

    with open(TEST_CASES_PATH) as f:
        test_cases = json.load(f)
    if args.cases:
        test_cases = test_cases[: args.cases]

    # ----- Evaluation loop -----
    all_metrics = []
    rag_answers = []
    baseline_answers = []

    print(f"\nEvaluating {len(test_cases)} test cases (top_k={args.top_k}, "
          f"skip_llm={args.skip_llm})...\n")

    from retriever import retrieve as _retrieve

    for tc in tqdm(test_cases, desc="Evaluating"):
        alert = tc["alert"]

        # Retrieve (always, even in mock mode — for retrieval metrics)
        retrieval = _retrieve(alert, emb_index, model, top_k=args.top_k)

        if args.skip_llm:
            rag_result = mock_llm_result(alert, "rag", retrieval)
            base_result = mock_llm_result(alert, "baseline")
        else:
            rag_result = run_rag(alert, emb_index, model, client, top_k=args.top_k)
            base_result = run_baseline(alert, client)

        m = compute_metrics(rag_result, base_result, tc)
        all_metrics.append(m)

        rag_answers.append({
            "id": tc["id"],
            "alert": alert,
            "answer": rag_result["answer"],
            "context_sources": list({c.doc_id for c in rag_result["retrieved_chunks"]}),
        })
        baseline_answers.append({
            "id": tc["id"],
            "alert": alert,
            "answer": base_result["answer"],
        })

    # ----- Save results -----
    metrics_path = RESULTS_DIR / "metrics_per_case.json"
    with open(metrics_path, "w") as f:
        json.dump(all_metrics, f, indent=2, ensure_ascii=False)

    agg = aggregate_metrics(all_metrics)
    agg_path = RESULTS_DIR / "aggregate_metrics.json"
    with open(agg_path, "w") as f:
        json.dump(agg, f, indent=2, ensure_ascii=False)

    # CSV summary table
    df = pd.DataFrame(all_metrics)
    csv_path = RESULTS_DIR / "summary_table.csv"
    df.to_csv(csv_path, index=False)

    # Save answers for qualitative analysis
    with open(RESULTS_DIR / "rag_answers.json", "w") as f:
        json.dump(rag_answers, f, indent=2, ensure_ascii=False)
    with open(RESULTS_DIR / "baseline_answers.json", "w") as f:
        json.dump(baseline_answers, f, indent=2, ensure_ascii=False)

    # ----- Print summary -----
    print("\n" + "=" * 60)
    print("EVALUATION RESULTS SUMMARY")
    print("=" * 60)
    print(f"Test cases evaluated:          {agg['num_test_cases']}")
    print(f"\n--- Retrieval ---")
    print(f"Mean Precision@{args.top_k}:             {agg['mean_precision_at_k']:.4f}")
    print(f"Mean Recall@{args.top_k}:                {agg['mean_recall_at_k']:.4f}")
    print(f"Mean MRR:                      {agg['mean_mrr']:.4f}")
    print(f"Mean cosine similarity:        {agg['mean_mean_cosine_score']:.4f}")
    print(f"\n--- Generation Quality (ROUGE-L) ---")
    print(f"RAG ROUGE-L:                   {agg['mean_rag_rouge_l']:.4f}")
    print(f"Baseline ROUGE-L:              {agg['mean_baseline_rouge_l']:.4f}")
    print(f"Improvement (RAG - Baseline):  {agg['mean_rouge_l_improvement']:+.4f}")
    print(f"\n--- Faithfulness ---")
    print(f"Mean context coverage:         {agg['mean_context_coverage']:.4f}")
    print(f"\n--- Latency (ms) ---")
    print(f"RAG total latency:             {agg['mean_rag_total_latency_ms']:.1f} ms")
    print(f"  - retrieval:                 {agg['mean_rag_retrieval_latency_ms']:.1f} ms")
    print(f"  - generation:               {agg['mean_rag_generation_latency_ms']:.1f} ms")
    print(f"Baseline latency:              {agg['mean_baseline_latency_ms']:.1f} ms")
    print(f"Overhead (RAG vs Baseline):    "
          f"{agg['mean_rag_total_latency_ms'] - agg['mean_baseline_latency_ms']:+.1f} ms")
    print("=" * 60)
    print(f"\nResults saved to: {RESULTS_DIR}")
    print(f"  {metrics_path.name}")
    print(f"  {agg_path.name}")
    print(f"  {csv_path.name}")


if __name__ == "__main__":
    main()
