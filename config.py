import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    # API Keys
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "steelmind_secret_key")

    # Database
    SQLALCHEMY_DATABASE_URI = "sqlite:///steelmind.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Paths
    UPLOAD_FOLDER = "uploads/"
    FAISS_INDEX_PATH = "data/faiss_index/"
    LOG_FOLDER = "logs/"

    # Upload
    ALLOWED_EXTENSIONS = {"pdf"}
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

    # Models
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"
    GROQ_MODEL = "llama-3.3-70b-versatile"

    # RAG Settings
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 50
    TOP_K = 8