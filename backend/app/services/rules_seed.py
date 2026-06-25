from app.database import SessionLocal
from app.models import AssessmentRule

DEFAULT_RULES = [
    {
        "indicator_code": "satisfaction",
        "indicator_name": "短期签约服务时长占比",
        "category": "满意度",
        "paper_ref": "C3-1",
        "weight": 0.30,
        "max_score": 100.0,
        "scoring_method": "quantile_band_median_corrected",
        "threshold_config": {
            "percentiles": [15, 50, 85, 95],
            "scores": [100, 80, 60, 40, 20],
            "direction": "asc",
            "median_corrected": True,
        },
        "explanation_template": "短期签约占比越低越好。机构值 {value:.4f},中位数校正后 {corrected:.4f},落第 {band} 档,得分 {score}。",
        "policy_ref": "2025天津方案(一)满意度指标",
    },
    {
        "indicator_code": "upload_completeness",
        "indicator_name": "健康管理数据上传全面性",
        "category": "健康管理数据填报",
        "paper_ref": "B3-1",
        "weight": 0.175,
        "max_score": 25.0,
        "scoring_method": "quantile_band",
        "threshold_config": {
            "percentiles": [5, 15, 50, 85],
            "scores": [5, 10, 15, 20, 25],
            "direction": "asc",
        },
        "explanation_template": "上传关键数据完整率排序第 {band} 档,得分 {score}/25。",
        "policy_ref": "2025天津方案(二)1.上传全面性",
    },
    {
        "indicator_code": "core_quality",
        "indicator_name": "健康管理核心数据上传质量",
        "category": "健康管理数据填报",
        "paper_ref": "B3-2",
        "weight": 0.175,
        "max_score": 25.0,
        "scoring_method": "quantile_band",
        "threshold_config": {
            "percentiles": [5, 15, 50, 85],
            "scores": [5, 10, 15, 20, 25],
            "direction": "asc",
            "valid_ranges": {
                "hba1c": [1, 25],
                "creatinine": [1, 3500],
                "ldl_c": [0, 20],
            },
            "sum_three": True,
        },
        "explanation_template": "三项核心数据上传质量达标率加和得分 {score}/25。",
        "policy_ref": "2025天津方案(二)2.核心数据上传质量",
    },
    {
        "indicator_code": "hba1c_control",
        "indicator_name": "糖化血红蛋白达标率",
        "category": "健康管理数据填报",
        "paper_ref": "C1-1",
        "weight": 0.175,
        "max_score": 25.0,
        "scoring_method": "quantile_band_median_corrected",
        "threshold_config": {
            "percentiles": [5, 15, 50, 85],
            "scores": [5, 10, 15, 20, 25],
            "direction": "asc",
            "median_corrected": True,
            "target_thresholds": {"normal": 7.0, "elderly_or_complex": 7.5, "elderly_age": 65},
        },
        "explanation_template": "糖化达标率(中位数校正)落第 {band} 档,得分 {score}/25。",
        "policy_ref": "2025天津方案(二)3.糖化血红蛋白达标率",
    },
    {
        "indicator_code": "timeliness",
        "indicator_name": "数据上传及时率",
        "category": "健康管理数据填报",
        "paper_ref": "B3-3",
        "weight": 0.175,
        "max_score": 25.0,
        "scoring_method": "timeliness_with_average_floor",
        "threshold_config": {
            "percentiles": [5, 15, 50, 85],
            "scores": [0, -5, -10, -15, -25],
            "direction": "asc",
            "compare_average": True,
            "deadline_days": 31,
        },
        "explanation_template": "及时率 {value:.2%} {relation} 全市均值 {avg:.2%},{verdict}扣减,得分 {score}/25。",
        "policy_ref": "2025天津方案(二)4.数据上传及时率",
    },
    {
        "indicator_code": "diff_ratio",
        "indicator_name": "差值占比",
        "category": "健康管理数据填报",
        "paper_ref": None,
        "weight": 0.0,
        "max_score": 0.0,
        "scoring_method": "diff_ratio_deduction",
        "threshold_config": {
            "low_band": 0.20,
            "high_band": 0.50,
            "diff_threshold": 2,
        },
        "explanation_template": "差值占比 P={value:.2%},{verdict},质量评分 {adjustment}。",
        "policy_ref": "2025天津方案(二)5.差值占比",
    },
    {
        "indicator_code": "additional_elderly",
        "indicator_name": "附加-老年患者纳入",
        "category": "附加评价项",
        "paper_ref": "B1-3",
        "weight": 1.0,
        "max_score": 7.0,
        "scoring_method": "quantile_band",
        "threshold_config": {
            "percentiles": [10, 30, 60, 85],
            "scores": [0, 2, 3.5, 5, 7],
            "direction": "asc",
        },
        "explanation_template": "机构老年患者占比落第 {band} 档,附加得分 {score}/7。",
        "policy_ref": "2025天津方案(三)1.老年患者纳入",
    },
    {
        "indicator_code": "additional_complex",
        "indicator_name": "附加-病情复杂患者纳入",
        "category": "附加评价项",
        "paper_ref": None,
        "weight": 1.0,
        "max_score": 6.0,
        "scoring_method": "quantile_band",
        "threshold_config": {
            "percentiles": [10, 30, 60, 85],
            "scores": [0, 1.5, 3, 4.5, 6],
            "direction": "asc",
        },
        "explanation_template": "机构2种以上门特病患者占比落第 {band} 档,附加得分 {score}/6。",
        "policy_ref": "2025天津方案(三)2.病情复杂患者纳入",
    },
    {
        "indicator_code": "additional_visit",
        "indicator_name": "附加-就诊患者纳入比例",
        "category": "附加评价项",
        "paper_ref": None,
        "weight": 1.0,
        "max_score": 7.0,
        "scoring_method": "quantile_band",
        "threshold_config": {
            "percentiles": [10, 30, 60, 85],
            "scores": [0, 2, 3.5, 5, 7],
            "direction": "asc",
        },
        "explanation_template": "机构签约患者占门特就诊患者比落第 {band} 档,附加得分 {score}/7。",
        "policy_ref": "2025天津方案(三)3.就诊患者纳入比例",
    },
]


def seed_rules(db=None) -> int:
    from sqlalchemy import select

    close = False
    if db is None:
        db = SessionLocal()
        close = True
    try:
        for data in DEFAULT_RULES:
            existing = db.scalar(select(AssessmentRule).where(
                AssessmentRule.indicator_code == data["indicator_code"]
            ))
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
            else:
                db.add(AssessmentRule(**data))
        db.commit()
        return len(DEFAULT_RULES)
    finally:
        if close:
            db.close()


if __name__ == "__main__":
    n = seed_rules()
    print(f"seeded {n} rules")