# db_embedding.py
from __future__ import annotations

import os
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
# genai_project/genai_app/langgraph_logic/db_embedding.py
from ..ml_embed import get_embeddings
import os

def _get_embedding_model(device: str = "cpu"):
    """
    Returns a singleton embeddings instance (initialized once per worker).
    `device` is ignored here; set HF_EMBED_DEVICE via env instead.
    """
    emb = get_embeddings()
    if emb is None:  # when DISABLE_EMBEDDINGS=1
        raise RuntimeError("Embeddings are disabled (set DISABLE_EMBEDDINGS=0 to enable).")
    return emb



# ---- Minimal chunking for long schema text (optional, simple & dependency-free) ----
def _chunk_text(text: str, chunk_size: int = 1500, chunk_overlap: int = 200) -> List[str]:
    if not text:
        return []
    text = text.strip()
    if not text:
        return []
    chunks: List[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunk = text[start:end]
        chunks.append(chunk)
        if end == n:
            break
        start = max(end - chunk_overlap, 0)
    return chunks


# ---- Paths ----
def _vs_path(user_id: str, db_id: str) -> Path:
    return Path(f"vectorstores/{user_id}/{db_id}").resolve()


# ---- Public API ----
def embed_schema_for_user(user_id: str, db_id: str, schema_text: str, device: str = "cpu") -> str:
    """
    Create/overwrite a FAISS index for (user_id, db_id) using the provided schema_text.
    Returns the absolute path of the saved vectorstore.
    """
    vs_dir = _vs_path(user_id, db_id)
    vs_dir.mkdir(parents=True, exist_ok=True)

    # Split into smaller docs so search is more useful
    chunks = _chunk_text(schema_text)
    if not chunks:
        # Create an empty index to avoid load errors later
        chunks = ["(empty schema)"]

    docs = [Document(page_content=c, metadata={"user_id": user_id, "db_id": db_id, "source": "schema"}) for c in chunks]

    embeddings = _get_embedding_model(device=device)
    vectorstore = FAISS.from_documents(docs, embeddings)
    vectorstore.save_local(str(vs_dir))
    return str(vs_dir)


def get_context(question: str, user_id: str, db_id: str, k: int = 3, device: str = "cpu") -> str:
    """
    Load the FAISS index and return top-k concatenated chunks for the question.
    """
    vs_dir = _vs_path(user_id, db_id)
    if not vs_dir.exists():
        # No index yet — return empty
        return ""

    embeddings = _get_embedding_model(device=device)

    # allow_dangerous_deserialization=True is required for FAISS save/load in LC 0.2.x
    vectorstore = FAISS.load_local(
        str(vs_dir),
        embeddings,
        allow_dangerous_deserialization=True,
    )

    docs = vectorstore.similarity_search(question or "", k=max(1, k))
    return "\n\n".join(doc.page_content for doc in docs if doc and doc.page_content)
