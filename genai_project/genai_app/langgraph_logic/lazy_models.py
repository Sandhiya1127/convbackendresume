# genai_app/langgraph_logic/lazy_models.py
import torch
import psutil
from functools import lru_cache
from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)

def get_device():
    if torch.cuda.is_available():
        logger.info("⚡ Using CUDA")
        return "cuda"
    elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        logger.info("🍏 Using MPS (Apple GPU)")
        return "mps"
    else:
        logger.info("🧠 Using CPU")
        return "cpu"

def is_low_memory(threshold_gb: float = 4.0):
    try:
        available_gb = psutil.virtual_memory().available / (1024**3)
        return available_gb < threshold_gb
    except Exception:
        return False

@lru_cache(maxsize=1)
def get_sentence_embedder():
    """Lazy-load and cache SentenceTransformer model."""
    device = get_device()
    primary_model = "all-MiniLM-L6-v2"
    fallback_model = "paraphrase-MiniLM-L3-v2"

    try:
        model_name = fallback_model if is_low_memory() else primary_model
        logger.info(f"🚀 Loading {model_name} on {device}")
        model = SentenceTransformer(model_name, device=device)
        return model
    except Exception as e:
        logger.error(f"❌ Model load failed: {e}")
        model = SentenceTransformer(fallback_model, device="cpu")
        logger.info("✅ Loaded fallback model on CPU")
        return model