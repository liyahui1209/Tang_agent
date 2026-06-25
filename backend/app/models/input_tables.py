from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Boolean, Date, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class RawRecord(Base):
    __tablename__ = "raw_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_session_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    sample_seq: Mapped[int | None] = mapped_column(Integer)
    org_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    org_name: Mapped[str | None] = mapped_column(String(100))
    patient_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    combo_code: Mapped[str | None] = mapped_column(String(200))
    outpatient_disease_codes: Mapped[str | None] = mapped_column(String(500))

    contract_start: Mapped[date | None] = mapped_column(Date)
    contract_end: Mapped[date | None] = mapped_column(Date)

    event_type: Mapped[str | None] = mapped_column(String(50))
    event_date: Mapped[date | None] = mapped_column(Date, index=True)
    upload_date: Mapped[date | None] = mapped_column(Date, index=True)
    patient_record_seq: Mapped[int | None] = mapped_column(Integer)

    required_count: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_count: Mapped[int] = mapped_column(Integer, default=0)
    required_total_count: Mapped[int | None] = mapped_column(Integer)
    upload_completeness: Mapped[float | None] = mapped_column(Float)

    hba1c: Mapped[float | None] = mapped_column(Float)
    hba1c_valid: Mapped[bool | None] = mapped_column(Boolean)
    hba1c_claim_count: Mapped[int] = mapped_column(Integer, default=0)

    creatinine: Mapped[float | None] = mapped_column(Float)
    creatinine_valid: Mapped[bool | None] = mapped_column(Boolean)
    creatinine_claim_count: Mapped[int] = mapped_column(Integer, default=0)

    ldl_c: Mapped[float | None] = mapped_column(Float)
    ldl_c_valid: Mapped[bool | None] = mapped_column(Boolean)
    ldl_c_claim_count: Mapped[int] = mapped_column(Integer, default=0)

    age: Mapped[int | None] = mapped_column(Integer)


class AssessmentRule(Base):
    __tablename__ = "assessment_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    indicator_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    indicator_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str | None] = mapped_column(String(50))
    paper_ref: Mapped[str | None] = mapped_column(String(50))
    weight: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float | None] = mapped_column(Float)
    scoring_method: Mapped[str | None] = mapped_column(String(50))
    threshold_config: Mapped[dict | None] = mapped_column(JSON)
    apply_asymmetry: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation_template: Mapped[str | None] = mapped_column(Text)
    policy_ref: Mapped[str | None] = mapped_column(Text)