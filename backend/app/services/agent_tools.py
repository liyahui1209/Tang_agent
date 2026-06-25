"""Agent 工具链:4 个核心工具,直接对数据库查询。"""
from __future__ import annotations
from typing import Any
from sqlalchemy import select, func, desc, asc
from sqlalchemy.orm import Session

from app.models.system_tables import (
    OrgAssessmentResult,
    QCResult,
    UploadSession,
)


def query_org_score(session_id: int, org_id: str, db: Session) -> dict[str, Any]:
    """查询指定机构的详细得分与分项"""
    row = db.execute(
        select(OrgAssessmentResult).where(
            OrgAssessmentResult.upload_session_id == session_id,
            OrgAssessmentResult.org_id == org_id,
        )
    ).scalar_one_or_none()
    if not row:
        return {"found": False, "org_id": org_id}
    return {
        "found": True,
        "org_id": row.org_id,
        "rank": row.rank,
        "final_score": row.final_score,
        "base_score": row.base_score,
        "diff_ratio": row.diff_ratio,
        "satisfaction_score": row.satisfaction_score,
        "upload_completeness_score": row.upload_completeness_score,
        "core_quality_score": row.core_quality_score,
        "hba1c_control_score": row.hba1c_control_score,
        "timeliness_score": row.timeliness_score,
        "additional_score": row.additional_score,
        "risk_level": row.risk_level,
        "settlement_suggestion": row.settlement_suggestion,
        "summary": row.summary,
    }


def list_orgs_by(
    session_id: int,
    risk_level: str | None = None,
    sort_by: str = "final_score",
    order: str = "desc",
    limit: int = 20,
    db: Session = None,
) -> list[dict[str, Any]]:
    """按条件列出机构(支持 risk_level 过滤 + 排序)"""
    stmt = select(OrgAssessmentResult).where(
        OrgAssessmentResult.upload_session_id == session_id
    )
    if risk_level:
        stmt = stmt.where(OrgAssessmentResult.risk_level == risk_level)

    col = getattr(OrgAssessmentResult, sort_by, None) or OrgAssessmentResult.final_score
    stmt = stmt.order_by(desc(col) if order == "desc" else asc(col)).limit(limit)
    rows = db.execute(stmt).scalars().all()
    return [
        {
            "rank": r.rank,
            "org_id": r.org_id,
            "final_score": r.final_score,
            "risk_level": r.risk_level,
            "diff_ratio": r.diff_ratio,
            "settlement_suggestion": r.settlement_suggestion,
        }
        for r in rows
    ]


def query_qc_issues(
    session_id: int,
    org_id: str | None = None,
    severity: str | None = None,
    issue_type: str | None = None,
    limit: int = 50,
    db: Session = None,
) -> dict[str, Any]:
    """查询质控异常"""
    stmt = select(QCResult).where(QCResult.upload_session_id == session_id)
    if org_id:
        stmt = stmt.where(QCResult.org_id == org_id)
    if severity:
        stmt = stmt.where(QCResult.severity == severity)
    if issue_type:
        stmt = stmt.where(QCResult.issue_type == issue_type)

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.execute(total_stmt).scalar() or 0

    stmt = stmt.limit(limit)
    rows = db.execute(stmt).scalars().all()

    return {
        "total": total,
        "issues": [
            {
                "id": r.id,
                "org_id": r.org_id,
                "patient_id": r.patient_id,
                "issue_type": r.issue_type,
                "severity": r.severity,
                "detail": r.issue_detail,
            }
            for r in rows
        ],
    }


def dashboard_summary(session_id: int, db: Session) -> dict[str, Any]:
    """驾驶舱汇总"""
    row = db.execute(
        select(
            func.count(OrgAssessmentResult.id).label("org_count"),
            func.avg(OrgAssessmentResult.final_score).label("avg_score"),
            func.max(OrgAssessmentResult.final_score).label("max_score"),
            func.min(OrgAssessmentResult.final_score).label("min_score"),
            func.sum(func.iif(OrgAssessmentResult.risk_level == "high", 1, 0)).label("risk_high"),
            func.sum(func.iif(OrgAssessmentResult.risk_level == "medium", 1, 0)).label("risk_medium"),
            func.sum(func.iif(OrgAssessmentResult.risk_level == "low", 1, 0)).label("risk_low"),
        ).where(OrgAssessmentResult.upload_session_id == session_id)
    ).one()

    return {
        "session_id": session_id,
        "org_count": row.org_count or 0,
        "avg_score": round(float(row.avg_score or 0), 2),
        "max_score": round(float(row.max_score or 0), 2),
        "min_score": round(float(row.min_score or 0), 2),
        "risk_high": int(row.risk_high or 0),
        "risk_medium": int(row.risk_medium or 0),
        "risk_low": int(row.risk_low or 0),
    }


# ===== 工具描述(供 LLM function calling)=====
TOOL_DEFS = [
    {
        "type": "function",
        "function": {
            "name": "query_org_score",
            "description": "查询某家机构的详细得分(总分、分项、风险等级、兑现建议)。当用户问'XX机构怎么样/为什么得分低'时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "org_id": {"type": "string", "description": "机构ID,如 HOSP_0001"}
                },
                "required": ["org_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_orgs_by",
            "description": "按风险等级列出机构(支持排序)。当用户问'高风险机构有哪些/最低分'时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "risk_level": {"type": "string", "enum": ["high", "medium", "low"]},
                    "sort_by": {"type": "string", "default": "final_score"},
                    "order": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
                    "limit": {"type": "integer", "default": 10},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_qc_issues",
            "description": "查询质控异常(可按机构/严重度/类型过滤)。",
            "parameters": {
                "type": "object",
                "properties": {
                    "org_id": {"type": "string"},
                    "severity": {"type": "string", "enum": ["error", "warning", "info"]},
                    "issue_type": {"type": "string"},
                    "limit": {"type": "integer", "default": 20},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dashboard_summary",
            "description": "查看本批次考核的总体情况(机构数/平均分/风险分布)。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]
