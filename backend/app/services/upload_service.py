from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RawRecord, UploadSession
from app.config import config


INT_DATE_PLACEHOLDER = 0
DATE_PLACEHOLDER_END = "2080-12-31"

EXCEL_COLUMN_MAP = {
    "样本序号": "sample_seq",
    "医院编码": "org_id",
    "医院名称": "org_name",
    "个人编码": "patient_id",
    "组合编码": "combo_code",
    "门特登记病种编码": "outpatient_disease_codes",
    "签约开始时间": "contract_start",
    "签约结束时间": "contract_end",
    "管理类型": "event_type",
    "业务发生时间": "event_date",
    "上传时间": "upload_date",
    "患者记录序号": "patient_record_seq",
    "应上传人次数": "required_total_count",
    "关键指标上传量": "uploaded_count",
    "关键指标上传标准数": "required_count",
    "关键指标上传率": "upload_completeness",
    "考核指标-糖化血红蛋白": "hba1c",
    "考核指标-糖化血红蛋白是否合规": "hba1c_valid",
    "糖化血红蛋白申报次数": "hba1c_claim_count",
    "考核指标-肌酐": "creatinine",
    "考核指标-肌酐是否合规": "creatinine_valid",
    "肌酐申报次数": "creatinine_claim_count",
    "考核指标-低密度脂蛋白胆固醇": "ldl_c",
    "考核指标-低密度脂蛋白胆固醇是否合规": "ldl_c_valid",
    "低密度脂蛋白胆固醇申报次数": "ldl_c_claim_count",
    "年龄": "age",
    "年龄(截止到2026.12.31)": "age",
}


def _parse_bool(v: Any) -> bool | None:
    if v is None:
        return None
    s = str(v).strip().lower()
    if s in ("是", "yes", "true", "1", "t"):
        return True
    if s in ("否", "no", "false", "0", "f"):
        return False
    if s in ("空", "none", "nan", ""):
        return None
    return None


def _parse_date(v: Any) -> date | None:
    if v is None:
        return None
    if isinstance(v, date) and not isinstance(v, datetime):
        return v
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, (int, float)):
        if v == INT_DATE_PLACEHOLDER:
            return None
        try:
            ts = pd.Timestamp(v, unit="D")
        except Exception:
            return None
        if pd.isna(ts):
            return None
        return ts.date()
    if isinstance(v, str):
        s = v.strip()
        if not s or s == "0":
            return None
        try:
            return pd.to_datetime(s).date()
        except Exception:
            return None
    return None


def read_excel_to_df(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path)
    df.columns = [str(c).strip() for c in df.columns]
    rename_map = {k: v for k, v in EXCEL_COLUMN_MAP.items() if k in df.columns}
    df = df.rename(columns=rename_map)
    return df


def ingest_dataframe(db: Session, df: pd.DataFrame, session: UploadSession) -> dict:
    expected_fields = [
        "sample_seq", "org_id", "org_name", "patient_id", "combo_code",
        "outpatient_disease_codes", "contract_start", "contract_end",
        "event_type", "event_date", "upload_date", "patient_record_seq",
        "required_count", "uploaded_count", "required_total_count",
        "upload_completeness",
        "hba1c", "hba1c_valid", "hba1c_claim_count",
        "creatinine", "creatinine_valid", "creatinine_claim_count",
        "ldl_c", "ldl_c_valid", "ldl_c_claim_count",
        "age",
    ]
    for field in expected_fields:
        if field not in df.columns:
            df[field] = None

    records: list[RawRecord] = []
    for _, row in df.iterrows():
        rec = RawRecord(
            upload_session_id=session.id,
            sample_seq=_safe_int(row.get("sample_seq")),
            org_id=str(row.get("org_id") or "").strip(),
            org_name=_safe_str(row.get("org_name")),
            patient_id=str(row.get("patient_id") or "").strip(),
            combo_code=_safe_str(row.get("combo_code")),
            outpatient_disease_codes=_safe_str(row.get("outpatient_disease_codes")),
            contract_start=_parse_date(row.get("contract_start")),
            contract_end=_parse_date(row.get("contract_end")),
            event_type=_safe_str(row.get("event_type")),
            event_date=_parse_date(row.get("event_date")),
            upload_date=_parse_date(row.get("upload_date")),
            patient_record_seq=_safe_int(row.get("patient_record_seq")),
            required_count=_safe_int(row.get("required_count")) or 0,
            uploaded_count=_safe_int(row.get("uploaded_count")) or 0,
            required_total_count=_safe_int(row.get("required_total_count")),
            upload_completeness=_safe_float(row.get("upload_completeness")),
            hba1c=_safe_float(row.get("hba1c")),
            hba1c_valid=_parse_bool(row.get("hba1c_valid")),
            hba1c_claim_count=_safe_int(row.get("hba1c_claim_count")) or 0,
            creatinine=_safe_float(row.get("creatinine")),
            creatinine_valid=_parse_bool(row.get("creatinine_valid")),
            creatinine_claim_count=_safe_int(row.get("creatinine_claim_count")) or 0,
            ldl_c=_safe_float(row.get("ldl_c")),
            ldl_c_valid=_parse_bool(row.get("ldl_c_valid")),
            ldl_c_claim_count=_safe_int(row.get("ldl_c_claim_count")) or 0,
            age=_safe_int(row.get("age")),
        )
        if rec.org_id and rec.patient_id:
            records.append(rec)

    db.bulk_save_objects(records)
    session.total_records = len(records)
    session.total_orgs = len({r.org_id for r in records}) if records else 0
    session.total_patients = len({r.patient_id for r in records}) if records else 0
    session.status = "imported"
    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "total_records": session.total_records,
        "total_orgs": session.total_orgs,
        "total_patients": session.total_patients,
    }


def create_session(db: Session, file_path: str, source_name: str) -> UploadSession:
    session = UploadSession(
        session_name=source_name,
        source_file=file_path,
        status="parsing",
        file_count=1,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_sessions(db: Session) -> list[dict]:
    rows = db.scalars(
        select(UploadSession).order_by(UploadSession.id.desc())
    ).all()
    return [_session_summary(s) for s in rows]


def get_session(db: Session, session_id: int) -> UploadSession | None:
    return db.get(UploadSession, session_id)


def preview_session(db: Session, session_id: int, limit: int = 20) -> dict:
    session = get_session(db, session_id)
    if not session:
        return {"error": "session not found"}
    rows = db.scalars(
        select(RawRecord)
        .where(RawRecord.upload_session_id == session_id)
        .order_by(RawRecord.id)
        .limit(limit)
    ).all()
    org_count = db.scalar(
        select(RawRecord.org_id)
        .where(RawRecord.upload_session_id == session_id)
        .distinct()
    )
    return {
        "session": _session_summary(session),
        "preview": [_record_dict(r) for r in rows],
    }


def _session_summary(s: UploadSession) -> dict:
    return {
        "id": s.id,
        "name": s.session_name,
        "source": s.source_file,
        "status": s.status,
        "records": s.total_records,
        "orgs": s.total_orgs,
        "patients": s.total_patients,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _record_dict(r: RawRecord) -> dict:
    return {
        "id": r.id,
        "org_id": r.org_id,
        "patient_id": r.patient_id,
        "event_type": r.event_type,
        "event_date": r.event_date.isoformat() if r.event_date else None,
        "upload_date": r.upload_date.isoformat() if r.upload_date else None,
        "hba1c": r.hba1c,
        "creatinine": r.creatinine,
        "ldl_c": r.ldl_c,
        "hba1c_valid": r.hba1c_valid,
        "age": r.age,
        "outpatient_disease_codes": r.outpatient_disease_codes,
    }


def _safe_int(v: Any) -> int | None:
    if v is None:
        return None
    try:
        iv = int(v)
        return iv
    except (ValueError, TypeError):
        try:
            f = float(v)
            if pd.isna(f):
                return None
            return int(f)
        except (ValueError, TypeError):
            return None


def _safe_float(v: Any) -> float | None:
    if v is None:
        return None
    try:
        f = float(v)
        if pd.isna(f):
            return None
        return f
    except (ValueError, TypeError):
        return None


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    if not s or s in ("nan", "None", "NaT"):
        return None
    if s == "-":
        return None
    return s