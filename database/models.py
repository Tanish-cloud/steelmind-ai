"""
database/models.py
SteelMind AI — Database Models
SQLAlchemy ORM models + DB initialization
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# ─────────────────────────────────────────
# Model 1: RAG Query Log
# ─────────────────────────────────────────
class QueryLog(db.Model):
    __tablename__ = "query_logs"

    id              = db.Column(db.Integer, primary_key=True)
    question        = db.Column(db.Text, nullable=False)
    answer          = db.Column(db.Text, nullable=False)
    confidence      = db.Column(db.Float, default=0.0)
    sources         = db.Column(db.Text, default="[]")   # JSON string
    timestamp       = db.Column(db.DateTime, default=datetime.utcnow)
    feedback        = db.Column(db.String(10), default=None)  # "helpful" | "not_helpful"

    def to_dict(self):
        return {
            "id":         self.id,
            "question":   self.question,
            "answer":     self.answer,
            "confidence": self.confidence,
            "sources":    self.sources,
            "timestamp":  self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "feedback":   self.feedback
        }


# ─────────────────────────────────────────
# Model 2: Incident Analysis Log
# ─────────────────────────────────────────
class IncidentLog(db.Model):
    __tablename__ = "incident_logs"

    id                  = db.Column(db.Integer, primary_key=True)
    description         = db.Column(db.Text, nullable=False)
    executive_summary   = db.Column(db.Text, default="")
    root_cause          = db.Column(db.Text, default="")
    risk_level          = db.Column(db.String(20), default="Unknown")  # Low | Medium | High | Critical
    corrective_actions  = db.Column(db.Text, default="")
    preventive_measures = db.Column(db.Text, default="")
    timestamp           = db.Column(db.DateTime, default=datetime.utcnow)
    feedback            = db.Column(db.String(10), default=None)

    def to_dict(self):
        return {
            "id":                   self.id,
            "description":          self.description,
            "executive_summary":    self.executive_summary,
            "root_cause":           self.root_cause,
            "risk_level":           self.risk_level,
            "corrective_actions":   self.corrective_actions,
            "preventive_measures":  self.preventive_measures,
            "timestamp":            self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "feedback":             self.feedback
        }


# ─────────────────────────────────────────
# Model 3: Safety Risk Detection Log
# ─────────────────────────────────────────
class SafetyLog(db.Model):
    __tablename__ = "safety_logs"

    id                  = db.Column(db.Integer, primary_key=True)
    situation           = db.Column(db.Text, nullable=False)
    risk_level          = db.Column(db.String(20), default="Unknown")
    violations          = db.Column(db.Text, default="")
    hazards             = db.Column(db.Text, default="")
    recommended_ppe     = db.Column(db.Text, default="")
    corrective_actions  = db.Column(db.Text, default="")
    timestamp           = db.Column(db.DateTime, default=datetime.utcnow)
    feedback            = db.Column(db.String(10), default=None)

    def to_dict(self):
        return {
            "id":                   self.id,
            "situation":            self.situation,
            "risk_level":           self.risk_level,
            "violations":           self.violations,
            "hazards":              self.hazards,
            "recommended_ppe":      self.recommended_ppe,
            "corrective_actions":   self.corrective_actions,
            "timestamp":            self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "feedback":             self.feedback
        }


# ─────────────────────────────────────────
# Model 4: Uploaded Documents Registry
# ─────────────────────────────────────────
class DocumentLog(db.Model):
    __tablename__ = "document_logs"

    id          = db.Column(db.Integer, primary_key=True)
    filename    = db.Column(db.String(255), nullable=False)
    filepath    = db.Column(db.String(512), nullable=False)
    pages       = db.Column(db.Integer, default=0)
    chunks      = db.Column(db.Integer, default=0)
    timestamp   = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":        self.id,
            "filename":  self.filename,
            "filepath":  self.filepath,
            "pages":     self.pages,
            "chunks":    self.chunks,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        }


# ─────────────────────────────────────────
# DB Initialization Helper
# ─────────────────────────────────────────
def init_db(app):
    """
    Initialize database with Flask app.
    Call this once in app.py during startup.
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("[Database] All tables created successfully.")