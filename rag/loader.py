from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import Config
import os

def load_and_chunk(pdf_path: str) -> list:
    """
    Load a PDF file and split it into chunks.
    Returns a list of Document objects.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    loader = PyPDFLoader(pdf_path)
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=Config.CHUNK_SIZE,
        chunk_overlap=Config.CHUNK_OVERLAP
    )

    chunks = splitter.split_documents(documents)
    print(f"[Loader] Loaded {len(documents)} pages → {len(chunks)} chunks from {os.path.basename(pdf_path)}")
    return chunks


def load_multiple_pdfs(pdf_paths: list) -> list:
    """
    Load multiple PDFs and return all chunks combined.
    """
    all_chunks = []
    for path in pdf_paths:
        try:
            chunks = load_and_chunk(path)
            all_chunks.extend(chunks)
        except Exception as e:
            print(f"[Loader] Error loading {path}: {e}")
    print(f"[Loader] Total chunks from all documents: {len(all_chunks)}")
    return all_chunks