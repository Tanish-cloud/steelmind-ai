# ─── SteelMind AI — Hugging Face Spaces Dockerfile ──────────────────────────
# HF Spaces requirements:
#   - App must listen on port 7860
#   - Container must NOT run as root (use a non-root user)
#   - No persistent storage on free tier (data resets on restart)

FROM python:3.11-slim

# ── System dependencies ───────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# ── Non-root user required by HF Spaces ──────────────────────────────────────
RUN useradd -m -u 1000 steelmind
WORKDIR /home/steelmind/app

# ── Install Python dependencies ───────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir gunicorn

# ── Copy application source ───────────────────────────────────────────────────
COPY --chown=steelmind:steelmind . .

# ── Create runtime directories ────────────────────────────────────────────────
RUN mkdir -p uploads data/faiss_index logs/reports instance && \
    chown -R steelmind:steelmind uploads data logs instance

# ── Switch to non-root user ───────────────────────────────────────────────────
USER steelmind

# ── HF Spaces listens on 7860 ─────────────────────────────────────────────────
EXPOSE 7860

# ── Start with gunicorn ───────────────────────────────────────────────────────
CMD ["gunicorn", \
     "--workers", "1", \
     "--bind", "0.0.0.0:7860", \
     "--timeout", "300", \
     "--keep-alive", "5", \
     "--log-level", "info", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "app:app"]