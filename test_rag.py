from rag.loader import load_and_chunk
from rag.store import build_vector_store
from rag.pipeline import run_rag_query

# Replace with any PDF you have
PDF_PATH = "uploads/OSHA3071.pdf"

print("Loading and chunking...")
chunks = load_and_chunk(PDF_PATH)

print("Building vector store...")
store = build_vector_store(chunks)

print("Running query...")
result = run_rag_query("What is a job hazard analysis?", chunks, store)

print("\n--- RESULT ---")
print("Answer:", result["answer"])
print("Confidence:", result["confidence"])
print("Sources:", result["sources"])