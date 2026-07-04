"""数据预处理模块路由：Schema 发现、关系推断、考核数据抽取。"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ProcessedTableMetadata, ProcessedRelationship, ExtractionJob, SchemaSnapshot
from app.services.schema_discovery_service import discover_tables
from app.services.relationship_inference_service import infer_relationships
from app.services.enrichment_service import enrich_schema
from app.services.assessment_extraction_service import run_extraction

router = APIRouter(prefix="/api/preprocessing", tags=["preprocessing"])


def _serialize_table(meta: ProcessedTableMetadata) -> dict:
    return {
        "table_key": meta.table_key,
        "file_name": meta.file_name,
        "sheet_name": meta.sheet_name,
        "row_count": meta.row_count,
        "columns": meta.columns_json,
        "sample_records": meta.sample_json,
        "business_desc": meta.business_desc,
        "updated_at": meta.updated_at.isoformat() if meta.updated_at else None,
    }


def _serialize_relationship(rel: ProcessedRelationship) -> dict:
    return {
        "source": rel.source_table_key,
        "target": rel.target_table_key,
        "join_fields": rel.join_fields_json,
        "relationship_type": rel.relationship_type,
        "confidence": rel.confidence,
        "business_desc": rel.business_desc,
    }


def _get_latest_warnings(db: Session) -> list[str]:
    """读取最近一次 schema 扫描的告警。"""
    snapshot = db.scalars(select(SchemaSnapshot).order_by(SchemaSnapshot.id.desc()).limit(1)).first()
    return snapshot.warnings_json if snapshot else []


def _save_schema_snapshot(db: Session, warnings: list[str], generated_at: datetime) -> None:
    """保存最近一次扫描的告警与时间戳。"""
    snapshot = SchemaSnapshot(warnings_json=warnings, generated_at=generated_at)
    db.add(snapshot)
    db.commit()


def _refresh_schema(db: Session) -> dict:
    """重新扫描 processed 目录并持久化元数据与关系。"""
    discovery = discover_tables(max_rows=200)
    tables = discovery["tables"]
    warnings = discovery["warnings"]
    relationships = infer_relationships(tables)
    tables, relationships = enrich_schema(tables, relationships)

    generated_at = datetime.now()

    # 清空旧数据
    db.execute(delete(ProcessedRelationship))
    db.execute(delete(ProcessedTableMetadata))
    db.commit()

    # 写入新表元数据
    for t in tables:
        meta = ProcessedTableMetadata(
            table_key=t["table_key"],
            file_name=t["file_name"],
            sheet_name=t["sheet_name"],
            row_count=t["row_count"],
            columns_json=t["columns"],
            sample_json=t["sample_records"],
            business_desc=t["business_desc"],
        )
        db.add(meta)

    # 写入关系
    for r in relationships:
        rel = ProcessedRelationship(
            source_table_key=r["source"],
            target_table_key=r["target"],
            join_fields_json=r["join_fields"],
            relationship_type=r["relationship_type"],
            confidence=r["confidence"],
            business_desc=r["business_desc"],
        )
        db.add(rel)

    _save_schema_snapshot(db, warnings, generated_at)

    return {
        "tables": tables,
        "relationships": relationships,
        "warnings": warnings,
        "generated_at": generated_at.isoformat(),
    }


@router.get("/schema")
def get_schema(db: Session = Depends(get_db)):
    """返回已缓存的表元数据与关系图；若为空则自动触发一次扫描。"""
    count = db.scalar(select(ProcessedTableMetadata.id).limit(1)) is not None
    if not count:
        return _refresh_schema(db)

    tables = db.scalars(select(ProcessedTableMetadata)).all()
    relationships = db.scalars(select(ProcessedRelationship)).all()
    warnings = _get_latest_warnings(db)
    return {
        "tables": [_serialize_table(t) for t in tables],
        "relationships": [_serialize_relationship(r) for r in relationships],
        "warnings": warnings,
        "generated_at": max(
            (t.updated_at for t in tables if t.updated_at),
            default=datetime.now(),
        ).isoformat(),
    }


@router.post("/schema/refresh")
def refresh_schema(db: Session = Depends(get_db)):
    """手动重新扫描 data/processed 并刷新元数据。"""
    return _refresh_schema(db)


@router.get("/tables/{table_key}")
def get_table_detail(table_key: str, db: Session = Depends(get_db)):
    """返回单表详情。"""
    meta = db.scalar(
        select(ProcessedTableMetadata).where(ProcessedTableMetadata.table_key == table_key)
    )
    if not meta:
        raise HTTPException(status_code=404, detail="table not found")
    return _serialize_table(meta)


# ===== 抽取相关端点（占位，具体实现在 assessment_extraction_service.py 中补充）=====

@router.post("/extract")
def extract_assessment_data(payload: dict, db: Session = Depends(get_db)):
    """执行考核数据抽取。"""
    output_mode = payload.get("output_mode", "file")
    session_name = payload.get("session_name") or None
    if output_mode not in ("file", "session"):
        raise HTTPException(status_code=400, detail="output_mode must be 'file' or 'session'")
    try:
        job = run_extraction(db, output_mode, session_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "id": job.id,
        "output_mode": job.output_mode,
        "session_name": job.session_name,
        "status": job.status,
        "rows": job.rows,
        "upload_session_id": job.upload_session_id,
        "file_path": job.file_path,
        "message": job.message,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


@router.get("/extractions")
def list_extractions(db: Session = Depends(get_db)):
    """列出抽取任务历史。"""
    jobs = db.scalars(select(ExtractionJob).order_by(ExtractionJob.id.desc())).all()
    return [
        {
            "id": j.id,
            "output_mode": j.output_mode,
            "session_name": j.session_name,
            "status": j.status,
            "rows": j.rows,
            "upload_session_id": j.upload_session_id,
            "created_at": j.created_at.isoformat() if j.created_at else None,
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
        }
        for j in jobs
    ]


@router.get("/extractions/{job_id}")
def get_extraction(job_id: int, db: Session = Depends(get_db)):
    """获取抽取任务详情。"""
    job = db.get(ExtractionJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return {
        "id": job.id,
        "output_mode": job.output_mode,
        "session_name": job.session_name,
        "status": job.status,
        "rows": job.rows,
        "upload_session_id": job.upload_session_id,
        "file_path": job.file_path,
        "message": job.message,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


@router.get("/extractions/{job_id}/download")
def download_extraction(job_id: int, db: Session = Depends(get_db)):
    """下载抽取结果文件。"""
    job = db.get(ExtractionJob, job_id)
    if not job or not job.file_path or not os.path.exists(job.file_path):
        raise HTTPException(status_code=404, detail="file not found")
    return FileResponse(
        job.file_path,
        filename=Path(job.file_path).name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
