from langchain_community.vectorstores import FAISS
from rag.embedder import get_embedding_model
from config import Config
import os


def build_vector_store(chunks):
    """
    Build a brand-new FAISS index from document chunks and save to disk.
    WARNING: This OVERWRITES any existing index. Use add_documents_to_vector_store()
    for incremental updates that preserve previously indexed documents.
    """
    print("[Store] Building FAISS vector store...")
    embeddings = get_embedding_model()
    vector_store = FAISS.from_documents(chunks, embeddings)
    vector_store.save_local(Config.FAISS_INDEX_PATH)
    print(f"[Store] Vector store saved to {Config.FAISS_INDEX_PATH}")
    return vector_store


def add_documents_to_vector_store(new_chunks, existing_vector_store=None):
    """
    Incrementally add new document chunks to the FAISS index.

    - If `existing_vector_store` is provided, the new chunks are embedded
      into a temporary index and merged into it via FAISS.merge_from(),
      preserving all previously indexed vectors.
    - If `existing_vector_store` is None, a brand-new index is created
      from `new_chunks` (equivalent to the first-ever upload).

    The resulting (merged or new) index is saved to Config.FAISS_INDEX_PATH
    and returned.
    """
    print(f"[Store] Embedding {len(new_chunks)} new chunk(s)...")
    embeddings = get_embedding_model()
    new_vector_store = FAISS.from_documents(new_chunks, embeddings)

    if existing_vector_store is not None:
        print("[Store] Merging new vectors into existing index...")
        existing_vector_store.merge_from(new_vector_store)
        merged = existing_vector_store
    else:
        print("[Store] No existing index found — creating new index.")
        merged = new_vector_store

    merged.save_local(Config.FAISS_INDEX_PATH)
    print(f"[Store] Vector store updated and saved to {Config.FAISS_INDEX_PATH}")
    return merged


def load_vector_store():
    """
    Load existing FAISS index from disk.
    Returns None if no index exists yet.
    """
    if not os.path.exists(Config.FAISS_INDEX_PATH):
        print("[Store] No existing vector store found.")
        return None
    print("[Store] Loading existing vector store...")
    embeddings = get_embedding_model()
    vector_store = FAISS.load_local(
        Config.FAISS_INDEX_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )
    print("[Store] Vector store loaded.")
    return vector_store