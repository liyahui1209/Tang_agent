from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UploadSession, QCResult, RawRecord
from app.services import calc_engine

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/{session_id}")
def dashboard(session_id: int, db: Session = Depends(get_db)):
    return calc_engine.dashboard_summary(db, session_id)