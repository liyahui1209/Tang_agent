from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class ProcessedTableMetadata(Base):
    __tablename__ = "processed_table_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    table_key: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    file_name: Mapped[str] = mapped_column(String(200), nullable=False)
    sheet_name: Mapped[str] = mapped_column(String(100), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    columns_json: Mapped[list[dict]] = mapped_column(JSON, default=list)
    sample_json: Mapped[list[dict]] = mapped_column(JSON, default=list)
    business_desc: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class ProcessedRelationship(Base):
    __tablename__ = "processed_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_table_key: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    target_table_key: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    join_fields_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    relationship_type: Mapped[str] = mapped_column(String(10), default="N:M")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    business_desc: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class SchemaSnapshot(Base):
    __tablename__ = "schema_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    warnings_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ExtractionJob(Base):
    __tablename__ = "extraction_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    output_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    session_name: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    file_path: Mapped[str | None] = mapped_column(String(500))
    upload_session_id: Mapped[int | None] = mapped_column(Integer, index=True)
    rows: Mapped[int | None] = mapped_column(Integer)
    message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
