import os
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from rag.retriever import get_hybrid_retriever
from rag.embedder import get_embedding_model
from config import Config
import numpy as np

SYSTEM_PROMPT = """
You are SteelMind AI, an expert industrial assistant for steel manufacturing plants.
You help operators, engineers, and safety officers find accurate information from plant documentation.

Rules:
- Answer ONLY from the provided context.
- If the answer is not in the context, say: "I could not find this information in the provided documents."
- Be precise, professional, and safety-conscious.
- Keep answers clear and structured.

Context:
{context}

Question:
{question}

Answer:
"""

def get_confidence_score(query: str, retrieved_docs: list) -> float:
    """
    Calculate confidence score as average cosine similarity
    between query embedding and retrieved chunk embeddings.
    """
    try:
        embedding_model = get_embedding_model()
        query_vec = embedding_model.embed_query(query)
        similarities = []
        for doc in retrieved_docs:
            doc_vec = embedding_model.embed_query(doc.page_content)
            similarity = np.dot(query_vec, doc_vec) / (
                np.linalg.norm(query_vec) * np.linalg.norm(doc_vec)
            )
            similarities.append(similarity)
        score = float(np.mean(similarities)) * 100
        return round(score, 1)
    except Exception as e:
        print(f"[Pipeline] Confidence score error: {e}")
        return 0.0


def run_rag_query(query: str, chunks: list, vector_store) -> dict:
    """
    Full RAG pipeline:
    Query → Hybrid Retrieval → LLM → Structured Response
    """
    try:
        # Step 1: Retrieve relevant chunks
        retriever = get_hybrid_retriever(chunks, vector_store)
        retrieved_docs = retriever.invoke(query)

        if not retrieved_docs:
            return {
                "answer": "I could not find relevant information in the documents.",
                "sources": [],
                "confidence": 0.0
            }

        # Step 2: Build context
        context = "\n\n".join([doc.page_content for doc in retrieved_docs])

        # Step 3: Build prompt
        prompt = PromptTemplate(
            template=SYSTEM_PROMPT,
            input_variables=["context", "question"]
        )
        final_prompt = prompt.format(context=context, question=query)

        # Step 4: Call Groq LLM
        llm = ChatGroq(
            api_key=Config.GROQ_API_KEY,
            model_name=Config.GROQ_MODEL,
            temperature=0.1
        )
        response = llm.invoke(final_prompt)
        answer = response.content

        # Step 5: Collect sources
        sources = []
        seen = set()
        for doc in retrieved_docs:
            source = doc.metadata.get("source", "Unknown")
            page = doc.metadata.get("page", "N/A")
            key = f"{source}_{page}"
            if key not in seen:
                seen.add(key)
                sources.append({
                    "file": os.path.basename(source) if source != "Unknown" else "Unknown",
                    "page": page
                })

        # Step 6: Confidence score
        confidence = get_confidence_score(query, retrieved_docs)

        return {
            "answer": answer,
            "sources": sources,
            "confidence": confidence
        }

    except Exception as e:
        print(f"[Pipeline] Error: {e}")
        return {
            "answer": f"An error occurred: {str(e)}",
            "sources": [],
            "confidence": 0.0
        }