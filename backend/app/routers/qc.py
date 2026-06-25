from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import qc_engine

router = APIRouter(prefix="/api/qc", tags=["qc"])


@router.post("/{session_id}")
def run_qc(session_id: int, db: Session = Depends(get_db)):
    return qc_engine.run_qc(db, session_id)


@router.get("/{session_id}")
def qc_list(session_id: int, severity: str | None = None,
            org_id: str | None = None, limit: int = 200,
            db: Session = Depends(get_db)):
    return qc_engine.list_qc(db, session_id, severity=severity, org_id=org_id, limit=limit)


@router.get("/{session_id}/summary")
def qc_summary_route(session_id: int, db: Session = Depends(get_db)):
    return qc_engine.qc_summary(db, session_id)