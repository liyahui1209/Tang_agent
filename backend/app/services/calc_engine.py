from __future__ import annotations

from datetime import date
from typing import Callable

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AssessmentRule, IndicatorResult, OrgAssessmentResult,
    RawRecord, UploadSession,
)

ASSESSMENT_START = date(2025, 4, 1)
ASSESSMENT_END = date(2025, 12, 31)
SHORT_CONTRACT_DAYS = 91
DAYS_31 = 31

VALID_RANGES = {
    "hba1c": (1.0, 25.0),
    "creatinine": (1.0, 3500.0),
    "ldl_c": (0.0, 20.0),
}


def load_records_df(db: Session, session_id: int) -> pd.DataFrame:
    rows = db.scalars(
        select(RawRecord).where(RawRecord.upload_session_id == session_id)
    ).all()
    if not rows:
        return pd.DataFrame()
    data = []
    for r in rows:
        data.append({
            "org_id": r.org_id,
            "patient_id": r.patient_id,
            "event_type": r.event_type,
            "event_date": r.event_date,
            "upload_date": r.upload_date,
            "contract_start": r.contract_start,
            "contract_end": r.contract_end,
            "outpatient_disease_codes": r.outpatient_disease_codes,
            "age": r.age,
            "patient_record_seq": r.patient_record_seq,
            "required_count": r.required_count,
            "uploaded_count": r.uploaded_count,
            "required_total_count": r.required_total_count,
            "upload_completeness": r.upload_completeness,
            "hba1c": r.hba1c,
            "hba1c_valid": r.hba1c_valid,
            "hba1c_claim_count": r.hba1c_claim_count,
            "creatinine": r.creatinine,
            "creatinine_valid": r.creatinine_valid,
            "creatinine_claim_count": r.creatinine_claim_count,
            "ldl_c": r.ldl_c,
            "ldl_c_valid": r.ldl_c_valid,
            "ldl_c_claim_count": r.ldl_c_claim_count,
        })
    df = pd.DataFrame(data)
    for col in ("event_date", "upload_date", "contract_start", "contract_end"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def get_rules_map(db: Session) -> dict[str, AssessmentRule]:
    out = {}
    for r in db.scalars(select(AssessmentRule)).all():
        out[r.indicator_code] = r
    return out


def _quantile_band_score(values: pd.Series, cfg: dict, direction: str = "asc") -> pd.Series:
    quantiles = cfg.get("percentiles", [])
    asc_scores = cfg.get("scores", [])
    clean = values.replace([np.inf, -np.inf], np.nan)
    if direction == "asc":
        sorted_vals = clean.rank(method="average", pct=True)
    else:
        sorted_vals = (-clean).rank(method="average", pct=True)
    pct = sorted_vals
    bands = pd.Series(0, index=values.index, dtype=int)
    cut_points = [clean.quantile(q / 100.0) for q in quantiles] if quantiles else []
    for i, score in enumerate(asc_scores):
        if i == 0:
            mask = pct <= (quantiles[0] / 100.0) if quantiles else (pct >= 0)
        elif i < len(quantiles):
            mask = (pct > (quantiles[i - 1] / 100.0)) & (pct <= (quantiles[i] / 100.0))
        else:
            mask = pct > (quantiles[-1] / 100.0)
        bands[mask.values] = int(i)
    return bands


def _score_by_band(bands: pd.Series, cfg: dict) -> pd.Series:
    scores = cfg["scores"]
    return bands.map(lambda b: float(scores[int(b)]))


def calc_satisfaction(df: pd.DataFrame) -> pd.DataFrame:
    df_u = df.drop_duplicates(subset=["org_id", "patient_id"]).copy()
    start = pd.Timestamp(ASSESSMENT_START)
    end = pd.Timestamp(ASSESSMENT_END)
    df_u["contract_start"] = df_u["contract_start"].fillna(start)
    df_u["contract_end"] = df_u["contract_end"].fillna(end)
    df_u["overlap_start"] = df_u[["contract_start"]].clip(lower=start)
    df_u["overlap_end"] = df_u[["contract_end"]].clip(upper=end)
    df_u["overlap_days"] = (df_u["overlap_end"] - df_u["overlap_start"]).dt.days
    df_u["overlap_days"] = df_u["overlap_days"].clip(lower=0)
    df_u["short_days"] = df_u["overlap_days"].where(df_u["overlap_days"] <= SHORT_CONTRACT_DAYS, 0)
    agg = df_u.groupby("org_id").agg(
        short_days=("short_days", "sum"),
        total_days=("overlap_days", "sum"),
    ).reset_index()
    med_short = agg["short_days"].median() if not agg.empty else 0
    med_total = agg["total_days"].median() if not agg.empty else 1
    agg["ratio"] = (agg["short_days"] + med_short) / (agg["total_days"] + med_total).replace(0, np.nan)
    agg["ratio"] = agg["ratio"].fillna(0)
    return agg[["org_id", "ratio"]].rename(columns={"ratio": "value"})


def calc_upload_completeness(df: pd.DataFrame) -> pd.DataFrame:
    agg = df.groupby("org_id").agg(
        uploaded=("uploaded_count", "sum"),
        required=("required_count", "sum"),
    ).reset_index()
    agg["value"] = agg["uploaded"] / agg["required"].replace(0, np.nan)
    agg["value"] = agg["value"].fillna(0).clip(lower=0)
    return agg[["org_id", "value"]]


def calc_core_quality(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for field, (lo, hi) in VALID_RANGES.items():
        v = df[field]
        valid_flag = df[f"{field}_valid"]
        in_range = v.notna() & v.between(lo, hi) & valid_flag.fillna(False)
        grp = df.assign(_valid=in_range).groupby("org_id")["_valid"].agg(
            lambda s: float(s.sum()) / max(len(s), 1)
        ).reset_index()
        grp = grp.rename(columns={"_valid": field})
        rows.append(grp.set_index("org_id"))
    merged = pd.concat(rows, axis=1).fillna(0)
    merged["value"] = merged[["hba1c", "creatinine", "ldl_c"]].sum(axis=1)
    return merged.reset_index()[["org_id", "value"]]


def calc_hba1c_control(df: pd.DataFrame) -> pd.DataFrame:
    df_h = df[df["hba1c"].notna() & df["hba1c_valid"].fillna(False)].copy()
    if df_h.empty:
        return pd.DataFrame(columns=["org_id", "value"])
    df_h["target"] = df_h.apply(_hba1c_target, axis=1)
    df_h["good"] = (df_h["hba1c"] <= df_h["target"]).astype(int)
    grp = df_h.groupby("org_id").agg(
        good=("good", "sum"),
        total=("hba1c", "count"),
    ).reset_index()
    med_good = grp["good"].median() if not grp.empty else 0
    med_total = grp["total"].median() if not grp.empty else 1
    grp["value"] = (grp["good"] + med_good) / (grp["total"] + med_total).replace(0, np.nan)
    grp["value"] = grp["value"].fillna(0).clip(lower=0, upper=1)
    return grp[["org_id", "value"]]


def _hba1c_target(row):
    if row.get("age") is not None and not pd.isna(row.get("age")):
        if int(row["age"]) >= 65:
            return 7.5
    codes = str(row.get("outpatient_disease_codes") or "")
    if codes and codes != "-":
        count = len([c for c in codes.split(",") if c and c != "-"])
        if count >= 2:
            return 7.5
    return 7.0


def calc_timeliness(df: pd.DataFrame) -> pd.DataFrame:
    df_t = df[df["event_date"].notna() & df["upload_date"].notna()].copy()
    if df_t.empty:
        return pd.DataFrame(columns=["org_id", "value"])
    df_t["on_time"] = (df_t["upload_date"] - df_t["event_date"]).dt.days <= DAYS_31
    grp = df_t.groupby("org_id").agg(
        on_time=("on_time", "sum"),
        total=("event_date", "count"),
    ).reset_index()
    grp["value"] = grp["on_time"] / grp["total"].replace(0, np.nan)
    grp["value"] = grp["value"].fillna(0).clip(lower=0, upper=1)
    avg = grp["value"].mean()
    grp.attrs["average"] = float(avg)
    return grp[["org_id", "value"]]


def calc_diff_ratio(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for field in VALID_RANGES:
        ucol = f"{field}_claim_count"
        if field not in df.columns or ucol not in df.columns:
            continue
        sub = df[df[field].notna()].copy()
        if sub.empty:
            continue
        diff = (sub[ucol].fillna(0) - 1).abs()
        sub["_exceed"] = (diff >= 2).astype(int)
        grp = sub.groupby("org_id")["_exceed"].agg(
            lambda s: float(s.sum()) / max(len(s), 1)
        ).reset_index().rename(columns={"_exceed": field})
        rows.append(grp.set_index("org_id"))
    if not rows:
        return pd.DataFrame(columns=["org_id", "value"])
    merged = pd.concat(rows, axis=1).fillna(0)
    merged["value"] = merged.mean(axis=1)
    return merged.reset_index()[["org_id", "value"]]


def calc_additional_aging(df: pd.DataFrame) -> pd.DataFrame:
    df_u = df.drop_duplicates(subset=["org_id", "patient_id"]).copy()
    df_u["elderly"] = df_u["age"].apply(
        lambda a: 1 if (a is not None and not pd.isna(a) and int(a) >= 65) else 0
    )
    grp = df_u.groupby("org_id").agg(
        elderly=("elderly", "sum"),
        total=("patient_id", "count"),
    ).reset_index()
    grp["value"] = grp["elderly"] / grp["total"].replace(0, np.nan)
    grp["value"] = grp["value"].fillna(0)
    return grp[["org_id", "value"]]


def calc_additional_complex(df: pd.DataFrame) -> pd.DataFrame:
    df_u = df.drop_duplicates(subset=["org_id", "patient_id"]).copy()
    df_u["complex"] = df_u["outpatient_disease_codes"].apply(
        lambda s: 1 if (s and str(s) not in ("", "-", "nan")
                       and len([c for c in str(s).split(",") if c and c != "-"]) >= 2) else 0
    )
    grp = df_u.groupby("org_id").agg(
        complex_n=("complex", "sum"),
        total=("patient_id", "count"),
    ).reset_index()
    grp["value"] = grp["complex_n"] / grp["total"].replace(0, np.nan)
    grp["value"] = grp["value"].fillna(0)
    return grp[["org_id", "value"]]


def calc_additional_visit(df: pd.DataFrame) -> pd.DataFrame:
    df_u = df.drop_duplicates(subset=["org_id", "patient_id"]).copy()
    df_u["diabetes_outpatient"] = df_u["outpatient_disease_codes"].apply(
        lambda s: 1 if (s and str(s) not in ("", "-", "nan")
                       and any("M01600" in str(c) or c.startswith("M01") for c in str(s).split(","))) else 0
    )
    grp = df_u.groupby("org_id").agg(
        contracted=("patient_id", "count"),
        outpatient=("diabetes_outpatient", "sum"),
    ).reset_index()
    grp["value"] = grp["contracted"] / grp["outpatient"].replace(0, np.nan)
    grp["value"] = grp["value"].fillna(0)
    return grp[["org_id", "value"]]


INDICATOR_FUNCS: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "satisfaction": calc_satisfaction,
    "upload_completeness": calc_upload_completeness,
    "core_quality": calc_core_quality,
    "hba1c_control": calc_hba1c_control,
    "timeliness": calc_timeliness,
    "diff_ratio": calc_diff_ratio,
    "additional_elderly": calc_additional_aging,
    "additional_complex": calc_additional_complex,
    "additional_visit": calc_additional_visit,
}


def _score_for_indicator(df_val: pd.DataFrame, rules_map: dict, code: str,
                         df: pd.DataFrame) -> pd.DataFrame:
    rule = rules_map.get(code)
    cfg = rule.threshold_config or {}
    method = rule.scoring_method
    vals = df_val.set_index("org_id")["value"]

    if method == "quantile_band":
        bands = _quantile_band_score(vals, cfg, cfg.get("direction", "asc"))
        scores = _score_by_band(bands, cfg)
    elif method == "quantile_band_median_corrected":
        bands = _quantile_band_score(vals, cfg, cfg.get("direction", "asc"))
        scores = _score_by_band(bands, cfg)
    elif method == "timeliness_with_average_floor":
        avg_col = df_val.attrs.get("average")
        if avg_col is None:
            avg_col = float(vals.mean())
        scores = pd.Series(float(cfg["scores"][-1]) * 0, index=vals.index)
        above = vals >= avg_col
        scores[above] = float(rule.max_score)
        below = ~above
        if below.any():
            bands = _quantile_band_score(vals[below], cfg, cfg.get("direction", "asc"))
            scores_below = _score_by_band(bands, cfg)
            scores[below] = scores_below.values
    elif method == "diff_ratio_deduction":
        scores = pd.Series(0.0, index=vals.index)
    else:
        scores = pd.Series(0.0, index=vals.index)

    return pd.DataFrame({
        "org_id": vals.index,
        "value": vals.values,
        "score": scores.values,
    })


def calculate_all(db: Session, session_id: int) -> dict:
    df = load_records_df(db, session_id)
    if df.empty:
        return {"session_id": session_id, "org_count": 0, "indicators": []}
    rules_map = get_rules_map(db)

    results: dict[str, pd.DataFrame] = {}
    for code, func in INDICATOR_FUNCS.items():
        if code not in rules_map:
            continue
        try:
            df_val = func(df)
            if code == "timeliness" and not df_val.empty:
                df_val.attrs["average"] = float(df_val["value"].mean())
            scored = _score_for_indicator(df_val, rules_map, code, df)
            results[code] = scored
        except Exception as e:
            results[code] = pd.DataFrame(columns=["org_id", "value", "score"])
            results[code].attrs["error"] = str(e)

    diff_df = results.get("diff_ratio")
    if diff_df is None or diff_df.empty:
        diff_df = calc_diff_ratio(df)
    diff_map = diff_df.set_index("org_id")["value"] if not diff_df.empty else pd.Series(dtype=float)

    all_orgs = sorted({o for v in results.values() if not v.empty for o in v["org_id"]})
    rows = []
    for org_id in all_orgs:
        satisfaction = _get_score(results, "satisfaction", org_id)
        upload_comp = _get_score(results, "upload_completeness", org_id)
        core_q = _get_score(results, "core_quality", org_id)
        hba1c = _get_score(results, "hba1c_control", org_id)
        timeliness = _get_score(results, "timeliness", org_id)
        add_e = _get_score(results, "additional_elderly", org_id)
        add_c = _get_score(results, "additional_complex", org_id)
        add_v = _get_score(results, "additional_visit", org_id)

        P = float(diff_map.get(org_id, 0.0))
        if P <= 0.20:
            upload_comp_f = upload_comp
            core_q_f = core_q
            hba1c_f = hba1c
        elif P <= 0.50:
            factor = 1 - P
            upload_comp_f = upload_comp * factor
            core_q_f = core_q * factor
            hba1c_f = hba1c * factor
        else:
            upload_comp_f = 0.0
            core_q_f = 0.0
            hba1c_f = 0.0

        health_filling = upload_comp_f + core_q_f + hba1c_f + timeliness
        base = satisfaction * 0.30 + health_filling * 0.70
        additional = add_e + add_c + add_v
        final = min(base + additional, 100.0)

        if final >= 80:
            risk = "low"
            suggestion = "正常兑现"
        elif final >= 50:
            risk = "medium"
            suggestion = "兑现比例等于考核分数"
        else:
            risk = "high"
            suggestion = "核减50%激励结余"

        rows.append({
            "org_id": org_id,
            "satisfaction_score": satisfaction,
            "upload_completeness_score": upload_comp,
            "core_quality_score": core_q,
            "hba1c_control_score": hba1c,
            "timeliness_score": timeliness,
            "additional_score": additional,
            "diff_ratio": P,
            "base_score": float(base),
            "final_score": float(final),
            "risk_level": risk,
            "settlement_suggestion": suggestion,
        })

    if not rows:
        return {"session_id": session_id, "org_count": 0, "indicators": []}

    db.query(IndicatorResult).filter(IndicatorResult.upload_session_id == session_id).delete()
    db.query(OrgAssessmentResult).filter(OrgAssessmentResult.upload_session_id == session_id).delete()

    ind_objs = []
    for code, df_v in results.items():
        if df_v.empty:
            continue
        for _, r in df_v.iterrows():
            ind_objs.append(IndicatorResult(
                upload_session_id=session_id,
                org_id=r["org_id"],
                indicator_code=code,
                raw_value=float(r["value"]) if pd.notna(r["value"]) else None,
                score=float(r["score"]) if pd.notna(r["score"]) else None,
                calculation_detail={"rule_version": "2025"},
            ))
    if ind_objs:
        db.bulk_save_objects(ind_objs)

    rows.sort(key=lambda x: -x["final_score"])
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank

    org_objs = [OrgAssessmentResult(upload_session_id=session_id, **r) for r in rows]
    db.bulk_save_objects(org_objs)

    session = db.get(UploadSession, session_id)
    if session:
        session.status = "scored"
    db.commit()

    return {
        "session_id": session_id,
        "org_count": len(rows),
        "scored": sum(1 for r in rows if r["risk_level"] == "low"),
        "risk": sum(1 for r in rows if r["risk_level"] == "high"),
        "indicators_calculated": list(results.keys()),
    }


def _get_score(results: dict, code: str, org_id: str) -> float:
    df_v = results.get(code)
    if df_v is None or df_v.empty:
        return 0.0
    row = df_v[df_v["org_id"] == org_id]
    if row.empty:
        return 0.0
    v = row.iloc[0]["score"]
    return float(v) if pd.notna(v) else 0.0


def list_results(db: Session, session_id: int, sort_by: str = "final_score",
                 asc: bool = False) -> list[dict]:
    q = select(OrgAssessmentResult).where(OrgAssessmentResult.upload_session_id == session_id)
    rows = db.scalars(q).all()
    data = [_result_dict(r) for r in rows]
    if sort_by in ("final_score", "rank"):
        data.sort(key=lambda x: x.get(sort_by) if x.get(sort_by) is not None else 0,
                  reverse=not asc if sort_by == "final_score" else asc)
    return data


def get_org_result(db: Session, session_id: int, org_id: str) -> dict | None:
    r = db.scalar(select(OrgAssessmentResult).where(
        OrgAssessmentResult.upload_session_id == session_id,
        OrgAssessmentResult.org_id == org_id,
    ))
    if not r:
        return None
    out = _result_dict(r)
    inds = db.scalars(select(IndicatorResult).where(
        IndicatorResult.upload_session_id == session_id,
        IndicatorResult.org_id == org_id,
    )).all()
    out["indicators"] = [{
        "code": i.indicator_code,
        "value": i.raw_value,
        "score": i.score,
    } for i in inds]
    return out


def dashboard_summary(db: Session, session_id: int) -> dict:
    rows = db.scalars(select(OrgAssessmentResult).where(
        OrgAssessmentResult.upload_session_id == session_id
    )).all()
    if not rows:
        return {"session_id": session_id, "org_count": 0}
    finals = [r.final_score for r in rows]
    high_risk = [r for r in rows if r.risk_level == "high"]
    med_risk = [r for r in rows if r.risk_level == "medium"]
    low_risk = [r for r in rows if r.risk_level == "low"]
    return {
        "session_id": session_id,
        "org_count": len(rows),
        "avg_score": float(np.mean(finals)),
        "max_score": float(np.max(finals)),
        "min_score": float(np.min(finals)),
        "median_score": float(np.median(finals)),
        "risk_high": len(high_risk),
        "risk_medium": len(med_risk),
        "risk_low": len(low_risk),
        "total_deduction": float(np.sum([100 - r.final_score for r in rows])),
    }


def _result_dict(r: OrgAssessmentResult) -> dict:
    return {
        "org_id": r.org_id,
        "rank": r.rank,
        "satisfaction_score": r.satisfaction_score,
        "upload_completeness_score": r.upload_completeness_score,
        "core_quality_score": r.core_quality_score,
        "hba1c_control_score": r.hba1c_control_score,
        "timeliness_score": r.timeliness_score,
        "additional_score": r.additional_score,
        "diff_ratio": r.diff_ratio,
        "base_score": r.base_score,
        "final_score": r.final_score,
        "risk_level": r.risk_level,
        "settlement_suggestion": r.settlement_suggestion,
    }