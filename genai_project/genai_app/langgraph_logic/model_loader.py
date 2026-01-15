import os
import threading
import torch
from sentence_transformers import CrossEncoder
from langchain_community.embeddings import HuggingFaceEmbeddings

# 🔒 Thread-safe singleton lock
_lock = threading.Lock()

_embedding_model = None
_rerank_model = None


def get_device():
    """Return CUDA if GPU available, else CPU."""
    return "cuda" if torch.cuda.is_available() else "cpu"


def clear_models():
    """Clear cached models (used during Django autoreload)."""
    global _embedding_model, _rerank_model
    _embedding_model = None
    _rerank_model = None
    print("🧹 Cleared embedding and rerank models due to Django reload.")


def get_models():
    """Load models once and reuse globally."""
    global _embedding_model, _rerank_model

    # ✅ Auto-clear and reload models if Django's autoreloader restarts
    if os.environ.get("RUN_MAIN") == "true" and (_embedding_model is None or _rerank_model is None):
        clear_models()

    if _embedding_model is None or _rerank_model is None:
        with _lock:
            if _embedding_model is None:
                device = get_device()
                print(f"🚀 Loading embedding & rerank models on device: {device}")
                print("🚀 Loading embedding model (BAAI/bge-large-en-v1.5)...")
                try:
                    _embedding_model = HuggingFaceEmbeddings(
                        model_name="BAAI/bge-large-en-v1.5",
                        model_kwargs={"device": device},
                    )
                    print("🚀 Loading rerank model (cross-encoder/ms-marco-MiniLM-L-12-v2)...")
                    _rerank_model = CrossEncoder(
                        "cross-encoder/ms-marco-MiniLM-L-12-v2",
                        device=device
                    )
                    print("✅ Models loaded successfully.")
                except Exception as e:
                    print(f"⚠️ Model loading failed: {e}")
                    print("🔁 Falling back to small model on CPU.")
                    _embedding_model = HuggingFaceEmbeddings(
                        model_name="BAAI/bge-small-en-v1.5",
                        model_kwargs={"device": "cpu"},
                    )
                    _rerank_model = None

    return _embedding_model, _rerank_model


# ✅ Optional safety: automatically clear models when file reloads due to code changes
if os.environ.get("RUN_MAIN") == "true":
    clear_models()