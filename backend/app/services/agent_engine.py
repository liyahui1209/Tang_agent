"""Agent 引擎:意图分类 -> 工具调用 -> LLM 润色 -> 模板 fallback"""
from __future__ import annotations
import re
import json
from typing import AsyncIterator
from sqlalchemy.orm import Session

from app.services import agent_tools
from app.services.llm_client import stream_chat_with_fallback, is_llm_configured


SYSTEM_PROMPT = """你是「糖策 Agent」,一名天津医保糖尿病门特按人头总额付费考核领域的专业助手。

你的职责:
1. 回答关于机构得分、扣分原因、风险研判的问题
2. 基于数据事实给出解读,引用具体指标与口径
3. 在不确定时主动告知用户
4. 回答专业、简洁,使用 markdown 格式(标题/列表/表格)

口径要点(必须遵守):
- 总分 = 满意度(30%) + 5 项指标分(各25) + 附加分(20),封顶 100
- 风险等级:最终分 < 50 高风险,50~70 中风险,> 70 低风险
- 差值占比 P > 50% 时,上传/核心质量/糖化达标均记 0 分
- 满意度按「(签约患者 - 短期签约患者) / 签约患者」计算,30% 权重

回答时请使用结构化排版,数据要带具体数字,不要泛泛而谈。
"""


# ===== 工具调度(不依赖 LLM 的快路径)=====
def _route_intent(question: str, session_id: int, db: Session) -> dict | None:
    """根据关键词直接路由到工具,降低延迟和成本。返回 None 表示交给 LLM。"""
    q = question.strip()
    ql = q.lower()

    # 1) 特定机构查询:提取 ORG/HOSP_xxx
    org_match = re.search(r"\b(ORG_\w+|HOSP_\w+)\b", q, re.IGNORECASE)
    if org_match:
        org_id = org_match.group(1).upper()
        if not org_id.startswith("HOSP_") and not org_id.startswith("ORG_"):
            org_id = org_id.upper()
        score = agent_tools.query_org_score(session_id, org_id, db)
        if score.get("found"):
            return {
                "kind": "org_detail",
                "data": score,
                "summary_hint": f"机构 {org_id} 的详细得分与风险分析",
            }

    # 2) 高/中/低风险
    if any(k in q for k in ["高风险", "高危", "high risk"]):
        rows = agent_tools.list_orgs_by(session_id, risk_level="high", limit=10, db=db)
        if rows:
            return {"kind": "risk_list", "data": rows, "summary_hint": "高风险机构清单(前10)"}

    if any(k in q for k in ["中风险"]) and "低" not in q:
        rows = agent_tools.list_orgs_by(session_id, risk_level="medium", limit=10, db=db)
        return {"kind": "risk_list", "data": rows, "summary_hint": "中风险机构清单(前10)"}

    # 3) 最低/最高分
    if any(k in q for k in ["最低", "最差", "末位", "垫底"]):
        rows = agent_tools.list_orgs_by(session_id, sort_by="final_score", order="asc", limit=10, db=db)
        return {"kind": "rank_list", "data": rows, "summary_hint": "得分最低的 10 家机构"}
    if any(k in q for k in ["最高", "最好", "前10", "前十", "TOP"]):
        rows = agent_tools.list_orgs_by(session_id, sort_by="final_score", order="desc", limit=10, db=db)
        return {"kind": "rank_list", "data": rows, "summary_hint": "得分最高的 10 家机构"}

    # 4) 总体/汇总
    if any(k in q for k in ["总体", "概览", "汇总", "dashboard", "概要"]):
        data = agent_tools.dashboard_summary(session_id, db)
        return {"kind": "dashboard", "data": data, "summary_hint": "本批次考核总体情况"}

    # 5) 差值占比解释(口径题,模板直接出)
    if any(k in q for k in ["差值占比", "diff ratio", "差值"]):
        return {
            "kind": "explainer",
            "data": {"topic": "diff_ratio"},
            "summary_hint": "差值占比指标解释",
        }

    # 6) 质控异常
    if any(k in q for k in ["质控", "异常", "数据质量", "QC"]):
        data = agent_tools.query_qc_issues(session_id, limit=20, db=db)
        return {"kind": "qc", "data": data, "summary_hint": "质控异常清单(前20)"}

    return None


def _build_user_prompt(question: str, tool_result: dict) -> str:
    """将工具结果包装成用户 prompt,让 LLM 基于数据回答"""
    return f"""用户问题:{question}

参考数据(来自工具调用):
{json.dumps(tool_result, ensure_ascii=False, indent=2)}

请基于上述数据,组织成专业、清晰的回答(用 markdown 格式)。"""


# ===== 流式主流程 =====
async def stream_agent_answer(
    question: str,
    session_id: int,
    db: Session,
) -> AsyncIterator[dict]:
    """
    流式产出 Agent 回答。yield 形如:
    - {"event": "tool", "data": {...}}
    - {"event": "token", "data": "..."}
    - {"event": "done"}
    - {"event": "error", "data": "..."}
    """
    # 1) 意图路由(快路径)
    routed = _route_intent(question, session_id, db)
    if routed:
        yield {"event": "tool", "data": routed}

    # 2) 模板模式(无 LLM)
    if not is_llm_configured():
        text = _render_template(question, routed, session_id, db)
        for token in _chunk_text(text, size=4):
            yield {"event": "token", "data": token}
        yield {"event": "done", "data": {"mode": "template"}}
        return

    # 3) LLM 模式
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if routed:
        messages.append({"role": "user", "content": _build_user_prompt(question, routed["data"])})
        messages.append({"role": "user", "content": "请基于以上数据组织回答。"})
    else:
        messages.append({"role": "user", "content": question})

    try:
        async for token in stream_chat_with_fallback(messages, prefer="deepseek"):
            yield {"event": "token", "data": token}
        yield {"event": "done", "data": {"mode": "llm"}}
    except Exception as e:
        # LLM 失败,降级到模板
        text = _render_template(question, routed, session_id, db)
        for token in _chunk_text(text, size=4):
            yield {"event": "token", "data": token}
        yield {"event": "done", "data": {"mode": "template_fallback", "error": str(e)}}


# ===== 模板渲染(无 LLM 时的保底输出)=====

_RISK_LABEL = {"high": "高风险", "medium": "中风险", "low": "低风险"}


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    """生成标准 GFM Markdown 表格,前端统一渲染样式。"""
    head = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    body = "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    return f"{head}\n{sep}\n{body}"


def _render_template(question: str, routed: dict | None, session_id: int, db: Session) -> str:
    if not routed:
        return (
            "## 暂未理解您的问题\n\n"
            "您可以尝试以下查询:\n\n"
            "- **机构ID**(例:`HOSP_0001`)— 分析具体机构\n"
            "- **高风险机构** — 列出高风险清单\n"
            "- **得分最低 / 最高** — 排名查询\n"
            "- **总体情况** — 驾驶舱汇总\n"
            "- **差值占比** — 指标口径解释\n"
            "- **质控异常** — 异常清单\n\n"
            "> 💡 配置 `DEEPSEEK_API_KEY` 后可获得 LLM 增强的智能解读。"
        )

    kind = routed["kind"]
    data = routed["data"]
    if kind == "org_detail":
        d = data
        risk = _RISK_LABEL.get(str(d.get("risk_level") or "").lower(), "-")
        table = _md_table(
            ["指标", "得分", "满分"],
            [
                ["满意度(30%权重)", f"{d.get('satisfaction_score', 0):.1f}", "100"],
                ["上传全面性", f"{d.get('upload_completeness_score', 0):.1f}", "25"],
                ["核心质量", f"{d.get('core_quality_score', 0):.1f}", "25"],
                ["糖化达标", f"{d.get('hba1c_control_score', 0):.1f}", "25"],
                ["及时率", f"{d.get('timeliness_score', 0):.1f}", "25"],
                ["附加分", f"{d.get('additional_score', 0):.1f}", "20"],
                ["差值占比", f"{(d.get('diff_ratio') or 0) * 100:.1f}%", "—"],
            ],
        )
        return (
            f"## {d['org_id']} 考核得分分析\n\n"
            f"> 最终得分 **{d['final_score']:.2f}** · 排名第 **{d.get('rank') or '-'}** · "
            f"风险等级 **{risk}**\n\n"
            f"### 分项得分\n\n"
            f"{table}\n\n"
            f"### 兑现建议\n\n"
            f"{d.get('settlement_suggestion') or '—'}\n\n"
            f"### 整改建议\n\n"
            f"1. 核实高分项与扣分项的具体成因;\n"
            f"2. 重点提升得分偏低的指标;\n"
            f"3. 若差值占比 > 20%,需排查上传与申报数据的一致性。"
        )
    if kind == "risk_list":
        if not data:
            return "当前未发现该风险等级机构。"
        table = _md_table(
            ["排名", "机构ID", "得分", "差值占比", "兑现建议"],
            [
                [
                    str(r.get('rank') or '-'),
                    r['org_id'],
                    f"{r['final_score']:.2f}",
                    f"{(r.get('diff_ratio') or 0) * 100:.1f}%",
                    r.get('settlement_suggestion') or '—',
                ]
                for r in data
            ],
        )
        return f"## {routed['summary_hint']}\n\n{table}"
    if kind == "rank_list":
        if not data:
            return "未找到数据。"
        table = _md_table(
            ["排名", "机构ID", "得分", "风险"],
            [
                [
                    str(r.get('rank') or '-'),
                    r['org_id'],
                    f"{r['final_score']:.2f}",
                    _RISK_LABEL.get(str(r.get('risk_level') or '').lower(), "—"),
                ]
                for r in data
            ],
        )
        return f"## {routed['summary_hint']}\n\n{table}"
    if kind == "dashboard":
        d = data
        return (
            "## 考核总体情况\n\n"
            "| 指标 | 数值 |\n| --- | --- |\n"
            f"| 参评机构 | **{d['org_count']}** 家 |\n"
            f"| 平均得分 | **{d['avg_score']:.2f}** 分 |\n"
            f"| 得分区间 | **{d['min_score']:.0f}** ~ **{d['max_score']:.0f}** |\n"
            f"| 高风险 | **{d['risk_high']}** 家 |\n"
            f"| 中风险 | **{d['risk_medium']}** 家 |\n"
            f"| 低风险 | **{d['risk_low']}** 家 |"
        )
    if kind == "qc":
        issues = data.get("issues", [])
        sev_label = {"error": "错误", "warning": "警告", "info": "提示"}
        table = _md_table(
            ["机构", "严重度", "类型", "详情"],
            [
                [
                    i.get('org_id') or '—',
                    sev_label.get(i.get('severity'), i.get('severity') or '—'),
                    i.get('issue_type') or '—',
                    (i.get('detail') or '—').replace("|", "/").replace("\n", " "),
                ]
                for i in issues[:20]
            ],
        )
        return (
            f"## 质控异常清单\n\n"
            f"> 共 **{data.get('total', 0)}** 条,展示前 {len(issues)} 条\n\n"
            f"{table}"
        )
    if kind == "explainer":
        table = _md_table(
            ["P 范围", "处理方式"],
            [
                ["P ≤ 20%", "不扣减"],
                ["20% < P ≤ 50%", "健康管理数据得分 × (1 − P)"],
                ["P > 50%", "上传全面性、核心质量、糖化达标率均记 0 分"],
            ],
        )
        return (
            "## 差值占比 指标说明\n\n"
            "**定义** — 将机构上传的三项核心数据(糖化、肌酐、LDL-C)人次与医保联网申报人次进行比对,"
            "统计差值大于 2 的患者占比。\n\n"
            "**计算方式**\n\n"
            "- 对每位患者计算 |上传次数 − 申报次数|\n"
            "- 差值 > 2 判定为「不一致」\n"
            "- P = 不一致患者数 ÷ 总患者数\n\n"
            "**扣减规则**\n\n"
            f"{table}\n\n"
            "> 依据:《2025 医保协议年度天津市糖尿病门特按人头总额付费考核评价方案》"
        )
    return "已完成查询。"


def _chunk_text(text: str, size: int = 4):
    for i in range(0, len(text), size):
        yield text[i:i + size]
