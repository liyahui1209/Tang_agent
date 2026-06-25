from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import calc_engine

router = APIRouter(prefix="/api/reports", tags=["reports"])


_RISK_LABEL = {"high": "高风险", "medium": "中风险", "low": "低风险"}


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    """生成标准 GFM Markdown 表格,前端统一渲染样式。"""
    head = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    body = "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    return f"{head}\n{sep}\n{body}"


@router.post("/generate")
def generate_report(session_id: int, report_type: str = "gov",
                    org_id: str | None = None,
                    db: Session = Depends(get_db)):
    if report_type == "gov":
        return _gen_gov_report(db, session_id)
    if report_type == "org":
        if not org_id:
            raise HTTPException(400, "org_id required for org report")
        return _gen_org_report(db, session_id, org_id)
    raise HTTPException(400, "report_type must be 'gov' or 'org'")


def _gen_gov_report(db: Session, session_id: int) -> dict:
    summary = calc_engine.dashboard_summary(db, session_id)
    results = calc_engine.list_results(db, session_id)
    top10 = results[:10]
    bottom10 = sorted(results, key=lambda x: x["final_score"])[:10]
    high_risk = [r for r in results if r["risk_level"] == "high"]

    md = _render_gov_markdown(summary, top10, bottom10, high_risk)
    return {
        "report_type": "gov",
        "session_id": session_id,
        "summary": summary,
        "markdown": md,
    }


def _gen_org_report(db: Session, session_id: int, org_id: str) -> dict:
    org = calc_engine.get_org_result(db, session_id, org_id)
    if not org:
        raise HTTPException(404, "org not found")
    md = _render_org_markdown(org)
    return {
        "report_type": "org",
        "session_id": session_id,
        "org_id": org_id,
        "markdown": md,
    }


def _render_gov_markdown(summary, top10, bottom10, high_risk) -> str:
    lines = []
    lines.append("# 糖策 Agent · 医保部门版考核评价报告")
    lines.append("")
    lines.append(f"> 生成时间:{datetime.now().strftime('%Y-%m-%d %H:%M')}  \n> "
                 "依据:《2025 医保协议年度天津市糖尿病门特按人头总额付费考核评价方案》")
    lines.append("")
    lines.append("## 一、考核总体情况")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("| --- | --- |")
    lines.append(f"| 参评机构数 | **{summary['org_count']}** 家 |")
    lines.append(f"| 平均得分 | **{summary['avg_score']:.2f}** 分 |")
    lines.append(f"| 中位得分 | **{summary['median_score']:.2f}** 分 |")
    lines.append(f"| 得分区间 | **{summary['min_score']:.2f}** ~ **{summary['max_score']:.2f}** |")
    lines.append(f"| 高风险机构 | **{summary['risk_high']}** 家 |")
    lines.append(f"| 中风险机构 | **{summary['risk_medium']}** 家 |")
    lines.append(f"| 低风险机构 | **{summary['risk_low']}** 家 |")
    lines.append("")
    lines.append("## 二、得分排名前 10 机构")
    lines.append("")
    lines.append(_md_table(
        ["排名", "机构ID", "最终得分", "风险等级"],
        [[str(r['rank']), r['org_id'], f"{r['final_score']:.2f}",
          _RISK_LABEL.get(r['risk_level'], r['risk_level'])] for r in top10],
    ))
    lines.append("")
    lines.append("## 三、得分排名末 10 机构")
    lines.append("")
    lines.append(_md_table(
        ["排名", "机构ID", "最终得分", "风险等级"],
        [[str(r['rank']), r['org_id'], f"{r['final_score']:.2f}",
          _RISK_LABEL.get(r['risk_level'], r['risk_level'])] for r in bottom10],
    ))
    lines.append("")
    lines.append("## 四、高风险机构清单(建议协议处理)")
    lines.append("")
    if not high_risk:
        lines.append("> 本批次无高风险机构。")
    else:
        lines.append(_md_table(
            ["机构ID", "最终得分", "差值占比", "建议处理"],
            [[r['org_id'], f"{r['final_score']:.2f}", f"{r['diff_ratio']:.2%}",
              r['settlement_suggestion']] for r in high_risk],
        ))
    lines.append("")
    lines.append("## 五、政策依据")
    lines.append("")
    lines.append("- 本报告依据 **2025 医保协议年度天津市糖尿病门特按人头总额付费考核评价方案**。")
    lines.append("- 兑现规则:≥ 50 分按分数比例兑现;< 50 分核减 50% 激励结余;连续两年 < 50 分解除协议。")
    lines.append("- 指标体系科学性参考:李佳宁《'糖人头'背景下天津市医疗机构糖尿病管理质量评价指标体系构建与实证研究》(天津医科大学,2026/05)。")
    return "\n".join(lines)


def _render_org_markdown(org: dict) -> str:
    lines = []
    lines.append(f"# 糖策 Agent · 机构考核整改报告")
    lines.append("")
    lines.append(f"**机构ID**:{org['org_id']}")
    lines.append(f"> 生成时间:{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("## 一、考核概览")
    lines.append("")
    lines.append("| 指标 | 结果 |")
    lines.append("| --- | --- |")
    lines.append(f"| 全市排名 | 第 **{org['rank']}** 名 |")
    lines.append(f"| 最终得分 | **{org['final_score']:.2f}** 分(基础分 {org['base_score']:.2f} + 附加分 {org['additional_score']:.2f}) |")
    lines.append(f"| 风险等级 | **{_RISK_LABEL.get(org['risk_level'], org['risk_level'])}** |")
    lines.append(f"| 差值占比 | **{org['diff_ratio']:.2%}** |")
    lines.append(f"| 兑现建议 | {org['settlement_suggestion']} |")
    lines.append("")
    lines.append("## 二、分项指标得分")
    lines.append("")
    lines.append(_md_table(
        ["指标", "得分", "说明"],
        [
            ["短期签约时长占比(满意度)", f"{org['satisfaction_score']:.2f} / 100", "30% 权重"],
            ["上传全面性", f"{org['upload_completeness_score']:.2f} / 25", "70% 权重子项"],
            ["核心数据上传质量", f"{org['core_quality_score']:.2f} / 25", "70% 权重子项"],
            ["糖化血红蛋白达标率", f"{org['hba1c_control_score']:.2f} / 25", "70% 权重子项"],
            ["上传及时率", f"{org['timeliness_score']:.2f} / 25", "70% 权重子项"],
            ["附加评价项", f"{org['additional_score']:.2f} / 20", "封顶计入"],
        ],
    ))
    lines.append("")
    lines.append("## 三、扣除 / 风险归因")
    lines.append("")
    deductions = []
    if org['satisfaction_score'] < 60:
        deductions.append("- 短期签约服务时长占比偏高,需优化签约稳定性。")
    if org['upload_completeness_score'] < 15:
        deductions.append("- 健康管理关键数据上传完整率较低,需补传。")
    if org['core_quality_score'] < 15:
        deductions.append("- 三项核心数据质量不达标,需排查异常值。")
    if org['hba1c_control_score'] < 15:
        deductions.append("- 糖化达标率偏低,需加强血糖管理。")
    if org['timeliness_score'] < 20:
        deductions.append("- 数据上传及时率偏低,存在 31 天外上传。")
    if org['diff_ratio'] > 0.2:
        deductions.append(f"- 差值占比 {org['diff_ratio']:.2%} 偏高,健康管理数据与医保申报数据可能不一致。")
    if not deductions:
        deductions.append("- 暂无明显风险点,建议保持管理质量。")
    lines.extend(deductions)
    lines.append("")
    lines.append("## 四、整改建议")
    lines.append("")
    lines.append("- 加强随访完整性管理,补传缺失的关键数据项。")
    lines.append("- 校验三项核心检验值的合理区间,排查异常上传:")
    lines.append("  - 糖化血红蛋白:1–25 mg/dL")
    lines.append("  - 肌酐:1–3500 μmol/L")
    lines.append("  - 低密度脂蛋白胆固醇:0–20 mmol/L")
    lines.append("- 业务发生日 31 天内完成上传,避免超期。")
    lines.append("- 关注老年患者及病情复杂患者入组管理,争取附加评价得分。")
    return "\n".join(lines)