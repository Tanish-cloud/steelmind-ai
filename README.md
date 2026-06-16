---
title: SteelMind AI
emoji: 🛡️
colorFrom: orange
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
short_description: AI-powered Industrial Safety Intelligence Platform
---

# SteelMind AI

**AI-powered Industrial Safety Intelligence Platform for steel manufacturing plants.**

SteelMind AI combines a hybrid RAG (Retrieval-Augmented Generation) knowledge base, AI-driven incident analysis, real-time safety risk detection, and automated PDF reporting into a single dark-themed industrial dashboard.

---

## Features

- **Safety Chatbot** — Ask questions about uploaded safety documents, SOPs, and OSHA regulations. Powered by a hybrid BM25 + FAISS retriever and Groq's Llama 3.3 70B model, with source citations and relevance scoring.
- **Incident Analyzer** — Describe a workplace incident and receive an AI-generated root-cause analysis, risk level, corrective actions, and preventive measures.
- **Safety Detector** — Describe a live workplace situation to instantly flag violations, hazards, and recommended PPE.
- **Document Upload** — Drag-and-drop PDF upload with incremental indexing — new documents are merged into the existing knowledge base without losing previously indexed content.
- **PDF Reports** — Download branded PDF reports for any incident or safety analysis.
- **Analytics Dashboard** — Track query volume, risk distribution, and user satisfaction over time.

---

## Tech Stack

| Layer       | Technology |
|-------------|------------|
| Backend     | Python, Flask, SQLAlchemy (SQLite) |
| AI / LLM    | Groq API (`llama-3.3-70b-versatile`), LangChain |
| Embeddings  | `sentence-transformers/all-MiniLM-L6-v2` |
| Retrieval   | FAISS (semantic) + BM25 (keyword), hybrid weighted |
| PDF         | FPDF2 |
| Frontend    | HTML, CSS, JavaScript, Bootstrap 5, Chart.js |

---

## Project Structure

```
SteelMind-AI/
├── app.py                  # Main Flask application
├── config.py               # App configuration
├── requirements.txt
├── .env.example             # Environment variable template
├── rag/
│   ├── loader.py           # PDF loading & chunking
│   ├── embedder.py         # Embedding model singleton
│   ├── retriever.py        # Hybrid BM25 + FAISS retriever
│   ├── store.py            # FAISS index build / merge / load
│   └── pipeline.py         # Full RAG query pipeline
├── modules/
│   ├── incident_analyzer.py
│   ├── safety_detector.py
│   └── report_generator.py # PDF report builder
├── database/
│   └── models.py           # SQLAlchemy ORM models
├── static/
│   ├── css/style.css
│   └── js/script.js
├── templates/
│   ├── base.html, index.html, chatbot.html,
│   └── upload.html, incident.html, safety.html, dashboard.html
├── uploads/                 # Uploaded PDFs (gitignored)
├── data/faiss_index/        # FAISS index + chunks.json (gitignored)
└── logs/reports/            # Generated PDF reports (gitignored)
```

---

## HF Spaces Setup

Set the following in your Space's **Settings → Variables and Secrets**:

| Variable | Description |
|---|---|
| `api_key` | Your Groq API key (get one free at console.groq.com) |
| `FLASK_SECRET_KEY` | Any random string for Flask session signing |

> **Note:** This Space runs on the free tier — uploaded documents and the knowledge base reset when the Space restarts.

---

## Local Setup

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/Tanish-cloud/steelmind-ai.git
cd steelmind-ai
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your [Groq API key](https://console.groq.com) and a random `FLASK_SECRET_KEY`.

### 4. Run the app

```bash
python app.py
```

Visit `http://127.0.0.1:5000`.

### 5. Upload documents

Go to **Upload Docs** and add PDF safety manuals, SOPs, or regulations. The chatbot becomes active once at least one document is indexed.

---

## Notes

- The SQLite database, FAISS index, and uploaded files are created at runtime and are **not** included in version control (see `.gitignore`). On a fresh clone, the app starts with an empty knowledge base.
- Document uploads are **incremental** — uploading new PDFs merges them into the existing FAISS index without re-indexing previously uploaded documents.
- Relevance scores are cosine-similarity based; scores in the 35–60% range typically indicate a strong, relevant match for the `all-MiniLM-L6-v2` embedding model.

---

## License

This project is provided as-is for educational and internal evaluation purposes.