from __future__ import annotations

from datetime import date
from typing import Iterable

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RawRecord, QCResult, UploadSession

VALID_RANGES = {
    "hba1c": (1.0, 25.0),
    "creatinine": (1.0, 3500.0),
    "ldl_c": (0.0, 20.0),
}

FIELD_LABELS = {
    "hba1c": "糖化血红蛋白",
    "creatinine": "肌酐",
    "ldl_c": "低密度脂蛋白胆固醇",
}

DEADLINE_DAYS = 31


def load_records_df(db: Session, session_id: int) -> pd.DataFrame:
    rows = db.scalars(
        select(RawRecord).where(RawRecord.upload_session_id == session_id)
    ).all()
    if not rows:
        return pd.DataFrame()
    data = [r.__dict__ for r in rows]
    df = pd.DataFrame(data)
    for col in ("contract_start", "contract_end", "event_date", "upload_date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def run_qc(db: Session, session_id: int) -> dict:
    df = load_records_df(db, session_id)
    if df.empty:
        return {"session_id": session_id, "issues": 0, "by_type": {}}

    db.query(QCResult).filter(QCResult.upload_session_id == session_id).delete()
    issues: list[dict] = []
    today = date.today()

    for idx, row in df.iterrows():
        record_id = str(row.get("id"))
        org_id = row.get("org_id")
        patient_id = row.get("patient_id")

        for field, (lo, hi) in VALID_RANGES.items():
            v = row.get(field)
            valid = row.get(f"{field}_valid")
            if pd.isna(v):
                issues.append(_issue(session_id, org_id, patient_id, record_id,
                    field, "missing_core",
                    f"{FIELD_LABELS[field]} 缺失",
                    "warning"))
                continue
            try:
                fv = float(v)
            except (ValueError, TypeError):
                continue
            if not (lo <= fv <= hi):
                issues.append(_issue(session_id, org_id, patient_id, record_id,
                    field, "out_of_range",
                    f"{FIELD_LABELS[field]}={fv} 超出合理区间 [{lo},{hi}]",
                    "error"))
            elif valid is False:
                issues.append(_issue(session_id, org_id, patient_id, record_id,
                    field, "flagged_invalid",
                    f"{FIELD_LABELS[field]}={fv} 被标记为不合规但仍在合理区间内",
                    "warning"))

        ed = row.get("event_date")
        ud = row.get("upload_date")
        if pd.notna(ed) and pd.notna(ud):
            td = (ud.date() - ed.date()).days
            if td > DEADLINE_DAYS:
                issues.append(_issue(session_id, org_id, patient_id, record_id,
                    "upload_date", "late_upload",
                    f"上传距业务发生日 {td} 天,超过 {DEADLINE_DAYS} 天",
                    "warning"))

        for f in ("contract_start", "contract_end"):
            v = row.get(f)
            if pd.isna(v):
                issues.append(_issue(session_id, org_id, patient_id, record_id,
                    f, "missing_contract_date",
                    f"签约字段 {f} 缺失或为占位符",
                    "info"))

        if row.get("age") is None:
            issues.append(_issue(session_id, org_id, patient_id, record_id,
                "age", "missing_age",
                "年龄字段缺失,糖化达标差异化和老年比例附加项无法精确判定",
                "info"))

    by_type: dict[str, int] = {}
    objs = []
    for it in issues:
        by_type[it["issue_type"]] = by_type.get(it["issue_type"], 0) + 1
        objs.append(QCResult(
            upload_session_id=it["upload_session_id"],
            org_id=it["org_id"],
            patient_id=it["patient_id"],
            record_id=it["record_id"],
            field_name=it["field_name"],
            issue_type=it["issue_type"],
            issue_detail=it["issue_detail"],
            severity=it["severity"],
        ))
    if objs:
        db.bulk_save_objects(objs)
    session = db.get(UploadSession, session_id)
    if session:
        session.status = "qc_done"
    db.commit()

    return {
        "session_id": session_id,
        "issues": len(issues),
        "by_type": by_type,
    }


def _issue(session_id, org_id, patient_id, record_id, field, itype, detail, severity):
    return {
        "upload_session_id": session_id,
        "org_id": org_id,
        "patient_id": patient_id,
        "record_id": record_id,
        "field_name": field,
        "issue_type": itype,
        "issue_detail": detail,
        "severity": severity,
    }


def list_qc(db: Session, session_id: int, severity: str | None = None,
            org_id: str | None = None, limit: int = 200) -> list[dict]:
    q = select(QCResult).where(QCResult.upload_session_id == session_id)
    if severity:
        q = q.where(QCResult.severity == severity)
    if org_id:
        q = q.where(QCResult.org_id == org_id)
    q = q.order_by(QCResult.id).limit(limit)
    rows = db.scalars(q).all()
    return [{
        "id": r.id,
        "org_id": r.org_id,
        "patient_id": r.patient_id,
        "record_id": r.record_id,
        "field": r.field_name,
        "type": r.issue_type,
        "detail": r.issue_detail,
        "severity": r.severity,
    } for r in rows]


def qc_summary(db: Session, session_id: int) -> dict:
    rows = db.scalars(
        select(QCResult).where(QCResult.upload_session_id == session_id)
    ).all()
    by_type: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    by_org: dict[str, int] = {}
    for r in rows:
        by_type[r.issue_type] = by_type.get(r.issue_type, 0) + 1
        if r.severity:
            by_severity[r.severity] = by_severity.get(r.severity, 0) + 1
        if r.org_id:
            by_org[r.org_id] = by_org.get(r.org_id, 0) + 1
    top_orgs = sorted(by_org.items(), key=lambda x: -x[1])[:10]
    return {
        "session_id": session_id,
        "total": len(rows),
        "by_type": by_type,
        "by_severity": by_severity,
        "top_orgs": top_orgs,
    }