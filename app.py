"""
SteelMind AI — Main Flask Application
Industrial Safety Intelligence Platform
"""

import os
import uuid
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, flash, send_file, session
)
from werkzeug.utils import secure_filename
from sqlalchemy import func

from config import Config
from database.models import init_db, db, QueryLog, IncidentLog, SafetyLog, DocumentLog
from modules.incident_analyzer import analyze_incident
from modules.safety_detector import detect_safety_risk
from modules.report_generator import generate_pdf_report


# ─── App Factory ─────────────────────────────────────────────────────────────

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    init_db(app)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    )
    logger = logging.getLogger("steelmind")

    # ─── RAG state (lazy-loaded, held in memory) ──────────────────────────────
    _rag = {"chunks": None, "vector_store": None, "ready": False}

    def _load_rag_if_ready():
        if _rag["ready"]:
            return True
        try:
            from rag.store import load_vector_store
            vs = load_vector_store()
            if vs is None:
                return False
            _rag["vector_store"] = vs

            # Load chunks sidecar for BM25
            chunks_file = Path(Config.FAISS_INDEX_PATH) / "chunks.json"
            if chunks_file.exists():
                from langchain_core.documents import Document
                with open(chunks_file) as f:
                    raw = json.load(f)
                _rag["chunks"] = [
                    Document(page_content=c["content"], metadata=c.get("metadata", {}))
                    for c in raw
                ]
            _rag["ready"] = True
            logger.info("RAG pipeline loaded.")
            return True
        except Exception as exc:
            logger.error("Failed to load RAG pipeline: %s", exc)
            return False

    def allowed_file(filename):
        return (
            "." in filename
            and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]
        )

    # ─── Core Pages ───────────────────────────────────────────────────────────

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/chatbot")
    def chatbot():
        rag_ready = _load_rag_if_ready()
        return render_template("chatbot.html", rag_ready=rag_ready)

    @app.route("/upload")
    def upload():
        docs = DocumentLog.query.order_by(DocumentLog.timestamp.desc()).limit(20).all()
        return render_template("upload.html", documents=[d.to_dict() for d in docs])

    @app.route("/incident")
    def incident():
        recent = IncidentLog.query.order_by(IncidentLog.timestamp.desc()).limit(10).all()
        return render_template("incident.html", recent_incidents=[i.to_dict() for i in recent])

    @app.route("/safety")
    def safety():
        recent = SafetyLog.query.order_by(SafetyLog.timestamp.desc()).limit(10).all()
        return render_template("safety.html", recent_safety=[s.to_dict() for s in recent])

    @app.route("/dashboard")
    def dashboard():
        return render_template("dashboard.html")

    # ─── RAG Chatbot API ──────────────────────────────────────────────────────

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        data = request.get_json(silent=True) or {}
        query = (data.get("query") or "").strip()
        if not query:
            return jsonify({"error": "Query cannot be empty."}), 400

        if not _load_rag_if_ready():
            return jsonify({
                "error": "No knowledge base found. Please upload safety documents first."
            }), 503

        try:
            from rag.pipeline import run_rag_query
            result = run_rag_query(query, _rag["chunks"], _rag["vector_store"])

            log = QueryLog(
                question=query,
                answer=result.get("answer", ""),
                confidence=result.get("confidence", 0.0),
                sources=json.dumps(result.get("sources", [])),
            )
            db.session.add(log)
            db.session.commit()

            return jsonify({
                "answer":     result.get("answer", ""),
                "sources":    result.get("sources", []),
                "confidence": result.get("confidence", 0.0),
                "query_id":   log.id,
            })

        except Exception as exc:
            logger.exception("Chat query failed")
            return jsonify({"error": f"Query failed: {str(exc)}"}), 500

    @app.route("/api/chat/feedback", methods=["POST"])
    def api_chat_feedback():
        data = request.get_json(silent=True) or {}
        query_id = data.get("query_id")
        feedback = data.get("feedback")

        if not query_id or feedback not in ("positive", "negative"):
            return jsonify({"error": "Invalid feedback payload."}), 400

        log = QueryLog.query.get(query_id)
        if not log:
            return jsonify({"error": "Query not found."}), 404

        # Map to model's "helpful" / "not_helpful" values
        log.feedback = "helpful" if feedback == "positive" else "not_helpful"
        db.session.commit()
        return jsonify({"status": "ok"})

    # ─── Document Upload API ──────────────────────────────────────────────────

    @app.route("/api/upload", methods=["POST"])
    def api_upload():
        if "files" not in request.files:
            return jsonify({"error": "No files provided."}), 400

        files = request.files.getlist("files")
        if not files or all(f.filename == "" for f in files):
            return jsonify({"error": "No files selected."}), 400

        upload_dir = Path(app.config["UPLOAD_FOLDER"])
        upload_dir.mkdir(parents=True, exist_ok=True)

        saved_paths = []
        doc_logs    = []
        errors      = []

        for f in files:
            if f.filename == "":
                continue
            if not allowed_file(f.filename):
                errors.append(f"{f.filename}: unsupported file type.")
                continue

            filename    = secure_filename(f.filename)
            unique_name = f"{uuid.uuid4().hex}_{filename}"
            dest        = upload_dir / unique_name
            f.save(str(dest))
            saved_paths.append(str(dest))

            doc_log = DocumentLog(
                filename=filename,
                filepath=str(dest),
            )
            db.session.add(doc_log)
            doc_logs.append((doc_log, str(dest)))

        db.session.commit()

        if not saved_paths:
            return jsonify({"error": "No valid files were saved.", "details": errors}), 400

        try:
            from rag.loader import load_multiple_pdfs
            from rag.store import load_vector_store, add_documents_to_vector_store
            from langchain_core.documents import Document

            new_chunks = load_multiple_pdfs(saved_paths)

            index_path = Path(Config.FAISS_INDEX_PATH)
            index_path.mkdir(parents=True, exist_ok=True)
            chunks_file = index_path / "chunks.json"

            # ─── Load existing index + chunks (if any) ──────────────────────
            existing_vector_store = _rag.get("vector_store")
            existing_chunks       = _rag.get("chunks")

            if existing_vector_store is None:
                existing_vector_store = load_vector_store()

            if not existing_chunks:
                existing_chunks = []
                if chunks_file.exists():
                    with open(chunks_file) as f:
                        raw = json.load(f)
                    existing_chunks = [
                        Document(page_content=c["content"], metadata=c.get("metadata", {}))
                        for c in raw
                    ]

            # ─── Merge new chunks into the existing index (incremental) ─────
            vector_store = add_documents_to_vector_store(new_chunks, existing_vector_store)

            # ─── Combine chunk lists and persist sidecar for BM25 ───────────
            all_chunks  = existing_chunks + new_chunks
            chunks_data = [{"content": c.page_content, "metadata": c.metadata} for c in all_chunks]
            with open(chunks_file, "w") as fp:
                json.dump(chunks_data, fp)

            # Update in-memory RAG state with the FULL combined set
            _rag.update(chunks=all_chunks, vector_store=vector_store, ready=True)

            # Update DB rows with chunk counts (this batch only)
            per_doc = len(new_chunks) // max(len(doc_logs), 1)
            for doc_log, _ in doc_logs:
                doc_log.chunks = per_doc
            db.session.commit()

            return jsonify({
                "status":             "success",
                "files_indexed":      len(saved_paths),
                "total_chunks":       len(new_chunks),
                "total_indexed_chunks": len(all_chunks),
                "errors":             errors,
            })

        except Exception as exc:
            logger.exception("Indexing failed")
            return jsonify({"error": f"Indexing failed: {str(exc)}"}), 500

    @app.route("/api/documents", methods=["GET"])
    def api_documents():
        docs = DocumentLog.query.order_by(DocumentLog.timestamp.desc()).all()
        return jsonify([d.to_dict() for d in docs])

    @app.route("/api/documents/<int:doc_id>", methods=["DELETE"])
    def api_delete_document(doc_id):
        doc = DocumentLog.query.get_or_404(doc_id)
        if doc.filepath and Path(doc.filepath).exists():
            Path(doc.filepath).unlink()
        db.session.delete(doc)
        db.session.commit()
        return jsonify({"status": "deleted"})

    # ─── Incident Analyzer API ────────────────────────────────────────────────

    @app.route("/api/incident/analyze", methods=["POST"])
    def api_incident_analyze():
        data        = request.get_json(silent=True) or {}
        description = (data.get("description") or "").strip()

        if len(description) < 20:
            return jsonify({"error": "Provide a more detailed incident description (min 20 chars)."}), 400

        try:
            result = analyze_incident(description)

            log = IncidentLog(
                description         = description,
                executive_summary   = result.get("executive_summary", ""),
                root_cause          = result.get("root_cause", ""),
                risk_level          = result.get("risk_level", "Unknown"),
                corrective_actions  = json.dumps(result.get("corrective_actions", [])),
                preventive_measures = json.dumps(result.get("preventive_measures", [])),
            )
            db.session.add(log)
            db.session.commit()

            return jsonify({**result, "incident_id": log.id})

        except Exception as exc:
            logger.exception("Incident analysis failed")
            return jsonify({"error": f"Analysis failed: {str(exc)}"}), 500

    @app.route("/api/incident/history", methods=["GET"])
    def api_incident_history():
        page     = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)
        items    = (
            IncidentLog.query
            .order_by(IncidentLog.timestamp.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )
        return jsonify({
            "items": [i.to_dict() for i in items.items],
            "total": items.total,
            "pages": items.pages,
            "page":  page,
        })

    # ─── Safety Detector API ──────────────────────────────────────────────────

    @app.route("/api/safety/detect", methods=["POST"])
    def api_safety_detect():
        data      = request.get_json(silent=True) or {}
        situation = (data.get("situation") or "").strip()

        if len(situation) < 10:
            return jsonify({"error": "Describe the situation in more detail."}), 400

        try:
            result = detect_safety_risk(situation)

            log = SafetyLog(
                situation          = situation,
                risk_level         = result.get("risk_level", "Unknown"),
                violations         = json.dumps(result.get("violations", [])),
                hazards            = json.dumps(result.get("hazards", [])),
                recommended_ppe    = json.dumps(result.get("recommended_ppe", [])),
                corrective_actions = json.dumps(result.get("corrective_actions", [])),
            )
            db.session.add(log)
            db.session.commit()

            return jsonify({**result, "safety_id": log.id})

        except Exception as exc:
            logger.exception("Safety detection failed")
            return jsonify({"error": f"Detection failed: {str(exc)}"}), 500

    # ─── Report Generator API ─────────────────────────────────────────────────

    @app.route("/api/report/incident/<int:incident_id>", methods=["GET"])
    def api_report_incident(incident_id):
        log = IncidentLog.query.get_or_404(incident_id)
        try:
            pdf_path = generate_pdf_report(
                report_type="incident",
                data={
                    "description":          log.description,
                    "analyzed_at":          log.timestamp.isoformat(),
                    "risk_level":           log.risk_level,
                    "executive_summary":    log.executive_summary,
                    "root_cause":           log.root_cause,
                    "corrective_actions":   json.loads(log.corrective_actions  or "[]"),
                    "preventive_measures":  json.loads(log.preventive_measures or "[]"),
                },
            )
            return send_file(pdf_path, as_attachment=True,
                             download_name=f"incident_report_{incident_id}.pdf")
        except Exception as exc:
            logger.exception("Report generation failed")
            return jsonify({"error": str(exc)}), 500

    @app.route("/api/report/safety/<int:safety_id>", methods=["GET"])
    def api_report_safety(safety_id):
        log = SafetyLog.query.get_or_404(safety_id)
        try:
            pdf_path = generate_pdf_report(
                report_type="safety",
                data={
                    "situation":            log.situation,
                    "analyzed_at":          log.timestamp.isoformat(),
                    "risk_level":           log.risk_level,
                    "violations":           json.loads(log.violations          or "[]"),
                    "hazards":              json.loads(log.hazards             or "[]"),
                    "recommended_ppe":      json.loads(log.recommended_ppe     or "[]"),
                    "corrective_actions":   json.loads(log.corrective_actions  or "[]"),
                },
            )
            return send_file(pdf_path, as_attachment=True,
                             download_name=f"safety_report_{safety_id}.pdf")
        except Exception as exc:
            logger.exception("Report generation failed")
            return jsonify({"error": str(exc)}), 500

    # ─── Analytics API ────────────────────────────────────────────────────────

    @app.route("/api/analytics/summary", methods=["GET"])
    def api_analytics_summary():
        try:
            total_queries   = QueryLog.query.count()
            total_incidents = IncidentLog.query.count()
            total_safety    = SafetyLog.query.count()
            total_docs      = DocumentLog.query.count()

            helpful     = QueryLog.query.filter_by(feedback="helpful").count()
            not_helpful = QueryLog.query.filter_by(feedback="not_helpful").count()
            fb_total    = helpful + not_helpful
            satisfaction = round((helpful / fb_total * 100) if fb_total else 0, 1)

            incident_risk = (
                db.session.query(IncidentLog.risk_level, func.count(IncidentLog.id))
                .group_by(IncidentLog.risk_level).all()
            )
            safety_risk = (
                db.session.query(SafetyLog.risk_level, func.count(SafetyLog.id))
                .group_by(SafetyLog.risk_level).all()
            )

            seven_days_ago = datetime.utcnow() - timedelta(days=7)
            daily_queries = (
                db.session.query(
                    func.date(QueryLog.timestamp).label("day"),
                    func.count(QueryLog.id).label("count"),
                )
                .filter(QueryLog.timestamp >= seven_days_ago)
                .group_by(func.date(QueryLog.timestamp))
                .all()
            )

            return jsonify({
                "totals": {
                    "queries":       total_queries,
                    "incidents":     total_incidents,
                    "safety_checks": total_safety,
                    "documents":     total_docs,
                },
                "satisfaction_pct":            satisfaction,
                "incident_risk_distribution":  {r: c for r, c in incident_risk},
                "safety_risk_distribution":    {r: c for r, c in safety_risk},
                "daily_queries": [
                    {"date": str(d), "count": c} for d, c in daily_queries
                ],
            })

        except Exception as exc:
            logger.exception("Analytics summary failed")
            return jsonify({"error": str(exc)}), 500

    @app.route("/api/analytics/recent", methods=["GET"])
    def api_analytics_recent():
        limit     = request.args.get("limit", 10, type=int)
        queries   = QueryLog.query.order_by(QueryLog.timestamp.desc()).limit(limit).all()
        incidents = IncidentLog.query.order_by(IncidentLog.timestamp.desc()).limit(limit).all()
        return jsonify({
            "recent_queries":   [q.to_dict() for q in queries],
            "recent_incidents": [i.to_dict() for i in incidents],
        })

    # ─── Error Handlers ───────────────────────────────────────────────────────

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        return render_template("index.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        return jsonify({"error": "File too large. Maximum upload size is 50 MB."}), 413

    @app.errorhandler(500)
    def server_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return render_template("index.html"), 500

    @app.before_request
    def ensure_session_id():
        if "sid" not in session:
            session["sid"] = uuid.uuid4().hex

    return app


# ─── Entry Point ─────────────────────────────────────────────────────────────

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )