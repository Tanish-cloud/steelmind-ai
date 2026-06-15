from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from config import Config
from typing import List
import math


class EnsembleRetriever:
    """
    Hybrid retriever combining BM25 (keyword) and FAISS (semantic) results.

    Results are interleaved proportionally to `weights` so that both
    retrievers genuinely contribute to the final TOP_K — previously,
    BM25 results filled all slots before FAISS was considered, making
    the weighting non-functional.

    BM25 weight: 0.4 | FAISS weight: 0.6
    """

    def __init__(self, bm25_retriever, faiss_retriever, weights=(0.4, 0.6)):
        self.bm25_retriever = bm25_retriever
        self.faiss_retriever = faiss_retriever
        self.weights = weights

    def invoke(self, query: str) -> List[Document]:
        bm25_docs  = self.bm25_retriever.invoke(query)
        faiss_docs = self.faiss_retriever.invoke(query)

        top_k = Config.TOP_K
        bm25_weight, faiss_weight = self.weights

        # Reserve slots proportionally — round UP so neither source
        # gets starved by integer truncation when top_k is small.
        faiss_slots = max(1, math.ceil(top_k * faiss_weight))
        bm25_slots  = max(1, top_k - faiss_slots)

        seen = set()
        results = []

        def _add(docs, limit):
            added = 0
            for doc in docs:
                if added >= limit:
                    break
                key = doc.page_content[:100]
                if key in seen:
                    continue
                seen.add(key)
                results.append(doc)
                added += 1
            return added

        # Take FAISS (semantic) results first — they matter more (weight 0.6)
        _add(faiss_docs, faiss_slots)
        _add(bm25_docs, bm25_slots)

        # If either source under-delivered, backfill remaining slots
        # from whichever source still has unused candidates.
        if len(results) < top_k:
            remaining = top_k - len(results)
            _add(faiss_docs, remaining)
        if len(results) < top_k:
            remaining = top_k - len(results)
            _add(bm25_docs, remaining)

        return results[:top_k]


def get_hybrid_retriever(chunks, vector_store):
    """
    Hybrid retriever combining:
    - BM25 (keyword matching)  — weight 0.4
    - FAISS (semantic matching) — weight 0.6
    """
    print("[Retriever] Building hybrid retriever...")
    bm25_retriever = BM25Retriever.from_documents(chunks)
    bm25_retriever.k = Config.TOP_K

    faiss_retriever = vector_store.as_retriever(
        search_kwargs={"k": Config.TOP_K}
    )

    hybrid_retriever = EnsembleRetriever(
        bm25_retriever=bm25_retriever,
        faiss_retriever=faiss_retriever,
        weights=(0.4, 0.6),
    )
    print("[Retriever] Hybrid retriever ready.")
    return hybrid_retriever