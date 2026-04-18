"""
Document embedder using sentence-transformers.
Loads .md files from a directory, splits into chunks, and builds a FAISS index.
"""

from __future__ import annotations

import os
import pickle
from dataclasses import dataclass, field
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

CHUNK_SIZE = 400       # characters per chunk
CHUNK_OVERLAP = 80     # overlap between consecutive chunks
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass
class Chunk:
    doc_id: str          # filename without extension
    chunk_id: int
    text: str
    source_path: str


@dataclass
class EmbeddingIndex:
    chunks: list[Chunk] = field(default_factory=list)
    index: faiss.IndexFlatIP | None = None   # inner-product (cosine after normalisation)
    model_name: str = MODEL_NAME


def _split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping character-level chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start += size - overlap
    return [c.strip() for c in chunks if c.strip()]


def load_documents(data_dir: str) -> list[tuple[str, str, str]]:
    """Return list of (doc_id, text, path) for every .md file under data_dir."""
    docs = []
    for path in sorted(Path(data_dir).rglob("*.md")):
        doc_id = path.stem
        text = path.read_text(encoding="utf-8")
        docs.append((doc_id, text, str(path)))
    return docs


def build_index(data_dir: str, model_name: str = MODEL_NAME) -> EmbeddingIndex:
    """Load documents, chunk them, embed, and build FAISS index."""
    model = SentenceTransformer(model_name)
    docs = load_documents(data_dir)

    all_chunks: list[Chunk] = []
    for doc_id, text, path in docs:
        for i, chunk_text in enumerate(_split_text(text)):
            all_chunks.append(Chunk(doc_id=doc_id, chunk_id=i, text=chunk_text, source_path=path))

    texts = [c.text for c in all_chunks]
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype="float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    return EmbeddingIndex(chunks=all_chunks, index=index, model_name=model_name)


def save_index(emb_index: EmbeddingIndex, path: str) -> None:
    faiss.write_index(emb_index.index, path + ".faiss")
    with open(path + ".meta.pkl", "wb") as f:
        pickle.dump({"chunks": emb_index.chunks, "model_name": emb_index.model_name}, f)


def load_index(path: str) -> EmbeddingIndex:
    index = faiss.read_index(path + ".faiss")
    with open(path + ".meta.pkl", "rb") as f:
        meta = pickle.load(f)
    return EmbeddingIndex(chunks=meta["chunks"], index=index, model_name=meta["model_name"])
