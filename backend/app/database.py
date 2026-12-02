from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings


def _make_engine():
    url = settings.database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    analysis_id = Column(String(64), primary_key=True, index=True)
    submitted_input = Column(String(512), nullable=False)
    platform = Column(String(32), nullable=False, index=True)
    username = Column(String(128), nullable=False, default="")
    status = Column(String(32), nullable=False, default="QUEUED")  # QUEUED | RUNNING | COMPLETED | CANCELLED | FAILED
    current_stage = Column(String(64), nullable=False, default="INIT")
    progress_pct = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=False, default="")
    is_benchmark = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class DetectionResult(Base):
    __tablename__ = "detection_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(String(64), unique=True, index=True, nullable=False)
    platform = Column(String(32), nullable=False, index=True)
    username = Column(String(128), nullable=False)
    profile_url = Column(String(512), nullable=False, default="")
    classification = Column(String(32), nullable=False)  # GENUINE INDICATORS | SUSPICIOUS | INCONCLUSIVE
    fraud_probability = Column(Float, nullable=False)
    model_confidence = Column(Float, nullable=False)
    model_version = Column(String(32), nullable=False)
    image_phash = Column(String(64), nullable=False, default="")
    normalized_profile_json = Column(Text, nullable=False)
    module_scores_json = Column(Text, nullable=False)
    feature_importance_json = Column(Text, nullable=False)
    evidence_json = Column(Text, nullable=False)
    unavailable_fields_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    version = Column(String(32), primary_key=True)
    algorithm = Column(String(64), nullable=False)
    accuracy = Column(Float, nullable=False)
    precision_score = Column(Float, nullable=False)
    recall_score = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    training_samples = Column(Integer, nullable=False)
    feature_names_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(64), nullable=False, index=True)
    actor = Column(String(64), nullable=False, default="analyst")
    target = Column(String(256), nullable=False, default="")
    outcome = Column(String(32), nullable=False, default="SUCCESS")
    details = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(64), primary_key=True)
    value = Column(String(256), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


DEFAULT_SETTINGS = {
    "retention_days": "90",
    "rate_limit_per_minute": "30",
    "request_timeout_sec": "10",
    "max_retries": "2",
    "enable_image_hashing": "true",
    "enable_network_cluster_check": "true",
}


def init_db() -> None:
    settings.ensure_dirs()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for k, v in DEFAULT_SETTINGS.items():
            if not db.get(SystemSetting, k):
                db.add(SystemSetting(key=k, value=v))
        db.commit()
