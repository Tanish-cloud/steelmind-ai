from langchain_huggingface import HuggingFaceEmbeddings
from config import Config

_embedding_model = None

def get_embedding_model():
    """
    Load and cache the embedding model.
    Uses all-MiniLM-L6-v2 — fast and accurate.
    """
    global _embedding_model
    if _embedding_model is None:
        print("[Embedder] Loading embedding model...")
        _embedding_model = HuggingFaceEmbeddings(
            model_name=Config.EMBEDDING_MODEL
        )
        print("[Embedder] Model loaded.")
    return _embedding_model