from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.config import config
from app.database import get_db
from app.models import UploadSession
from app.services import upload_service

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post("")
async def upload_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename:
        raise HTTPException(400, "filename required")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".xlsx", ".xls", ".csv"):
        raise HTTPException(400, "only xlsx/xls/csv supported")

    upload_dir = Path(config.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = upload_dir / f"sess_{file.filename}"
    with open(save_path, "wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)

    try:
        if suffix == ".csv":
            import pandas as pd
            df = pd.read_csv(save_path)
        else:
            df = upload_service.read_excel_to_df(str(save_path))
        session = upload_service.create_session(db, str(save_path), file.filename)
        result = upload_service.ingest_dataframe(db, df, session)
        return result
    except Exception as e:
        raise HTTPException(500, f"ingest failed: {e}")


@router.get("/sessions")
def sessions(db: Session = Depends(get_db)):
    return upload_service.list_sessions(db)


@router.get("/sessions/{session_id}")
def session_detail(session_id: int, db: Session = Depends(get_db)):
    session = upload_service.get_session(db, session_id)
    if not session:
        raise HTTPException(404, "session not found")
    return upload_service._session_summary(session)


@router.get("/sessions/{session_id}/preview")
def session_preview(session_id: int, limit: int = 20, db: Session = Depends(get_db)):
    return upload_service.preview_session(db, session_id, limit=limit)


@router.post("/sample")
def load_sample_data(db: Session = Depends(get_db)):
    project_root = Path(__file__).resolve().parents[3]
    candidates = [
        project_root / "1-3整合表-约1万条脱敏版.xlsx",
        Path(config.UPLOAD_DIR) / "sample.xlsx",
    ]
    sample_path = next((p for p in candidates if p.exists()), None)
    if not sample_path:
        raise HTTPException(404, "sample file not found")

    df = upload_service.read_excel_to_df(str(sample_path))
    session = upload_service.create_session(db, str(sample_path), sample_path.name)
    return upload_service.ingest_dataframe(db, df, session)