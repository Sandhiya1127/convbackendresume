import os
from pathlib import Path
from functools import lru_cache

DISABLE_EMBEDDINGS = os.getenv("DISABLE_EMBEDDINGS", "0").lower() in ("1","true","yes")
EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
EMBED_DEVICE = os.getenv("HF_EMBED_DEVICE", "cpu")  # "cpu" or "cuda"

@lru_cache(maxsize=1)
def get_embeddings():
    """One-time, process-scoped embeddings instance (LangChain HF wrapper)."""
    if DISABLE_EMBEDDINGS:
        return None
    # Import here to keep module import fast
    from langchain_huggingface import HuggingFaceEmbeddings
    # or: from langchain_community.embeddings import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(
        model_name=EMBED_MODEL,
        model_kwargs={"device": EMBED_DEVICE},
        encode_kwargs={"normalize_embeddings": True},
    )

@lru_cache(maxsize=1)
def get_chroma_client():
    """One-time Chroma persistent client."""
    import chromadb
    base_dir = Path(__file__).resolve().parents[1]  # points to genai_project/
    store_dir = base_dir / "chroma_store"
    store_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(store_dir))

def get_chroma_collection(name: str):
    client = get_chroma_client()
    return client.get_or_create_collection(name=name)
