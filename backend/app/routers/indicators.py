from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import calc_engine

router = APIRouter(prefix="/api/indicators", tags=["indicators"])


@router.post("/calculate/{session_id}")
def calculate(session_id: int, db: Session = Depends(get_db)):
    return calc_engine.calculate_all(db, session_id)


@router.get("/{session_id}")
def list_results(session_id: int, sort_by: str = "final_score",
                 asc: bool = False, limit: int | None = None,
                 db: Session = Depends(get_db)):
    data = calc_engine.list_results(db, session_id, sort_by=sort_by, asc=asc)
    return data[:limit] if limit else data


@router.get("/{session_id}/org/{org_id}")
def org_detail(session_id: int, org_id: str, db: Session = Depends(get_db)):
    out = calc_engine.get_org_result(db, session_id, org_id)
    if not out:
        raise HTTPException(404, "org not found")
    return out


@router.get("/{session_id}/page/{page}")
def paged_results(session_id: int, page: int = 1,
                  page_size: int = 20, db: Session = Depends(get_db)):
    data = calc_engine.list_results(db, session_id)
    total = len(data)
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": data[start:end],
    }