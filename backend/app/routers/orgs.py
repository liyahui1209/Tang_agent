from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RawRecord, QCResult
from app.services import calc_engine

router = APIRouter(prefix="/api/orgs", tags=["orgs"])


@router.get("/{org_id}")
def org_profile(org_id: str, session_id: int = 0, db: Session = Depends(get_db)):
    if session_id == 0:
        return {"error": "session_id required"}

    org_result = calc_engine.get_org_result(db, session_id, org_id)
    if not org_result:
        raise HTTPException(404, "org not found")

    total_records = db.scalar(select(func.count()).select_from(RawRecord).where(
        RawRecord.upload_session_id == session_id,
        RawRecord.org_id == org_id,
    )) or 0
    total_patients = db.scalar(select(func.count(func.distinct(RawRecord.patient_id))).where(
        RawRecord.upload_session_id == session_id,
        RawRecord.org_id == org_id,
    )) or 0
    qc_count = db.scalar(select(func.count()).select_from(QCResult).where(
        QCResult.upload_session_id == session_id,
        QCResult.org_id == org_id,
    )) or 0
    qc_error = db.scalar(select(func.count()).select_from(QCResult).where(
        QCResult.upload_session_id == session_id,
        QCResult.org_id == org_id,
        QCResult.severity == "error",
    )) or 0
    qc_warning = db.scalar(select(func.count()).select_from(QCResult).where(
        QCResult.upload_session_id == session_id,
        QCResult.org_id == org_id,
        QCResult.severity == "warning",
    )) or 0

    records_sample = db.scalars(select(RawRecord).where(
        RawRecord.upload_session_id == session_id,
        RawRecord.org_id == org_id,
    ).limit(20)).all()

    res = {
        "org_id": org_id,
        "total_records": total_records,
        "total_patients": total_patients,
        "qc_total": qc_count,
        "qc_error": qc_error,
        "qc_warning": qc_warning,
        "assessment": org_result,
        "recent_records": [_record_brief(r) for r in records_sample],
    }
    return res


def _record_brief(r: RawRecord) -> dict:
    return {
        "event_type": r.event_type,
        "event_date": r.event_date.isoformat() if r.event_date else None,
        "upload_date": r.upload_date.isoformat() if r.upload_date else None,
        "hba1c": r.hba1c,
        "hba1c_valid": r.hba1c_valid,
        "creatinine": r.creatinine,
        "creatinine_valid": r.creatinine_valid,
        "ldl_c": r.ldl_c,
        "ldl_c_valid": r.ldl_c_valid,
        "age": r.age,
    }