from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class UploadSession(Base):
    __tablename__ = "upload_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_name: Mapped[str | None] = mapped_column(String(200))
    source_file: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    status: Mapped[str] = mapped_column(String(20), default="pending")
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    total_records: Mapped[int] = mapped_column(Integer, default=0)
    total_orgs: Mapped[int] = mapped_column(Integer, default=0)
    total_patients: Mapped[int] = mapped_column(Integer, default=0)


class QCResult(Base):
    __tablename__ = "qc_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    org_id: Mapped[str | None] = mapped_column(String(50), index=True)
    patient_id: Mapped[str | None] = mapped_column(String(50))
    record_id: Mapped[str | None] = mapped_column(String(50))
    field_name: Mapped[str | None] = mapped_column(String(100))
    issue_type: Mapped[str | None] = mapped_column(String(50), index=True)
    issue_detail: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str | None] = mapped_column(String(20), index=True)
    detail: Mapped[dict | None] = mapped_column(JSON)


class IndicatorResult(Base):
    __tablename__ = "indicator_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    indicator_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    raw_value: Mapped[float | None] = mapped_column(Float)
    city_median: Mapped[float | None] = mapped_column(Float)
    corrected_value: Mapped[float | None] = mapped_column(Float)
    score: Mapped[float | None] = mapped_column(Float)
    deduction_reason: Mapped[str | None] = mapped_column(Text)
    calculation_detail: Mapped[dict | None] = mapped_column(JSON)


class OrgAssessmentResult(Base):
    __tablename__ = "org_assessment_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    satisfaction_score: Mapped[float] = mapped_column(Float, default=0)
    upload_completeness_score: Mapped[float] = mapped_column(Float, default=0)
    core_quality_score: Mapped[float] = mapped_column(Float, default=0)
    hba1c_control_score: Mapped[float] = mapped_column(Float, default=0)
    timeliness_score: Mapped[float] = mapped_column(Float, default=0)
    additional_score: Mapped[float] = mapped_column(Float, default=0)
    diff_ratio: Mapped[float | None] = mapped_column(Float)
    base_score: Mapped[float] = mapped_column(Float, default=100)
    final_score: Mapped[float] = mapped_column(Float, default=0)
    rank: Mapped[int | None] = mapped_column(Integer)
    settlement_suggestion: Mapped[str | None] = mapped_column(String(50))
    risk_level: Mapped[str | None] = mapped_column(String(20), index=True)
    summary: Mapped[str | None] = mapped_column(Text)