"""数据预处理模块配置：字段别名、业务说明、候选关系键、抽取规则。"""
from __future__ import annotations

from pathlib import Path

# data/processed 目录，相对于 backend/app/services 目录上三级（项目根目录）
PROCESSED_DIR = Path(__file__).resolve().parents[3] / "data" / "processed"

# 用于推断表间关系的候选键（按优先级排序）
CANDIDATE_KEYS = [
    "个人编码",
    "医院编码",
    "组合编码",
    "组合条件",
    "身份证号",
    "门特登记病种编码",
]

# 字段别名归一化：不同文件中的同义字段统一为 canonical 名
FIELD_ALIASES = {
    "组合条件": "组合编码",
}

# 推断关系时忽略的列名（非业务关联键）
IGNORED_COLUMNS = {"#", "样本序号", "患者记录序号"}


# ===== 表级业务说明 =====
TABLE_BUSINESS_DESCRIPTIONS: dict[str, str] = {
    "附表1_入组管理": "记录糖尿病患者入组管理后的核心指标（糖化血红蛋白、肌酐、低密度脂蛋白胆固醇）及其上传量、标准数与上传率，用于评估数据上传完整性。",
    "附表2_随访管理": "记录签约患者在随访过程中采集的体征、检验与上传情况，是行数最多的随访明细表。",
    "附表3_年度检查": "记录签约患者年度检查中的筛查项目与核心指标，覆盖范围比随访管理更广。",
    "附表4_患者签约明细": "患者签约明细，包含签约起止时间、身份证号、组合条件等，是串联患者与机构关系的基础表。",
    "附表5_短期签约患者": "被识别为短期签约的患者清单，用于满意度/短期签约服务时长指标计算。",
    "附表6_短期签约率计算": "按机构汇总的短期签约率得分表，直接服务于满意度考核。",
    "附表7_纳入管理患者比例-个人统计": "个人维度是否纳入糖尿病管理的统计，用于附加分项计算。",
    "附表8_纳入管理患者比例-机构统计": "机构维度纳入管理患者比例汇总，用于考核机构覆盖情况。",
    "附表9_家签人员未签糖人头患者数统计": "统计家签但未签糖人头的人次/人数，用于识别签约转化缺口。",
    "附表11_核心指标相关项目申报次数": "记录三项核心指标的医保申报次数，用于计算申报/上传一致性。",
    "附表12_签约患者门特登记情况": "签约患者门特病种登记信息，包含门特登记病种编码，用于识别病情复杂患者。",
}


# ===== 通用字段业务说明 =====
COMMON_COLUMN_DESCRIPTIONS: dict[str, str] = {
    "医院编码": "签约医疗机构的唯一脱敏编码，机构级汇总与关联的主键。",
    "医院名称": "医疗机构的中文名称，用于展示。",
    "个人编码": "参保患者的唯一脱敏标识，患者级串联的主键。",
    "组合编码": "由医院编码与个人编码拼接而成的复合标识，用于唯一标识机构-患者组合。",
    "组合条件": "与组合编码同义，部分文件中使用的复合标识字段。",
    "身份证号": "患者脱敏身份证号，可作为患者关联的辅助键，但存在重复需谨慎使用。",
    "签约开始时间": "患者签约服务的开始日期。",
    "签约结束时间": "患者签约服务的结束日期。",
    "业务发生时间": "具体业务记录（入组/随访/年度检查）的发生日期。",
    "上传时间": "数据上传到平台的时间，用于计算上传及时率。",
    "管理类型": "记录所属管理场景，如年度、随访、入组等。",
    "关键指标上传量": "实际上传的关键指标项目数量。",
    "关键指标上传标准数": "按规则应上传的关键指标项目标准数量。",
    "上传率": "关键指标上传量与标准数的比值，反映数据上传完整性。",
    "应上传人次数": "按规则应当上传记录的人次数。",
    "糖化血红蛋白申报次数": "医保系统中糖化血红蛋白项目的申报次数。",
    "肌酐申报次数": "医保系统中肌酐项目的申报次数。",
    "低密度脂蛋白胆固醇申报次数": "医保系统中低密度脂蛋白胆固醇项目的申报次数。",
    "门特登记病种编码": "患者门特登记的病种编码，多个病种以逗号分隔。",
    "出生日期": "患者出生日期，用于计算年龄。",
    "就医次数": "患者就医次数。",
    "签约": "是否签约标识。",
    "医院等级": "医疗机构等级。",
    "人次": "统计人次。",
    "人数": "统计人数（去重）。",
    "分子": "纳入管理患者比例的分子。",
    "分母": "纳入管理患者比例的分母。",
    "纳入该医院糖人头付费签约患者比例": "机构维度纳入糖人头付费签约患者的比例。",
    "考核指标-糖化血红蛋白": "糖化血红蛋白检测值，用于评估血糖控制。",
    "考核指标-糖化血红蛋白是否合规": "糖化血红蛋白值是否在合理区间。",
    "考核指标-肌酐": "肌酐检测值。",
    "考核指标-肌酐是否合规": "肌酐值是否在合理区间。",
    "考核指标-低密度脂蛋白胆固醇": "低密度脂蛋白胆固醇检测值。",
    "考核指标-低密度脂蛋白胆固醇是否合规": "低密度脂蛋白胆固醇值是否在合理区间。",
}


# ===== 关系业务说明模板 =====
def relationship_desc(source: str, target: str, fields: list[str], rel_type: str) -> str:
    field_str = "、".join(fields)
    if rel_type == "1:1":
        return f"{source} 与 {target} 通过 {field_str} 一一对应。"
    if rel_type == "1:N":
        return f"{source} 中的一条记录可在 {target} 中对应多条记录，关联字段为 {field_str}。"
    return f"{source} 与 {target} 通过 {field_str} 多对多关联。"


# ===== 考核数据抽取规则 =====
EXTRACTION_RULES: dict = {
    "target_grain": ["医院编码", "个人编码"],
    "base_table": "附表4_患者签约明细",
    "output_columns": [
        {"target": "sample_seq", "source": "row_number"},
        {"target": "org_id", "source_fields": [{"table": "base", "column": "医院编码"}]},
        {"target": "org_name", "source_fields": [{"table": "base", "column": "医院名称"}]},
        {"target": "patient_id", "source_fields": [{"table": "base", "column": "个人编码"}]},
        {"target": "combo_code", "source_fields": [{"table": "base", "column": "组合编码"}]},
        {
            "target": "outpatient_disease_codes",
            "source_fields": [{"table": "附表12_签约患者门特登记情况", "column": "门特登记病种编码", "agg": "first"}],
        },
        {
            "target": "contract_start",
            "source_fields": [{"table": "base", "column": "签约开始时间", "agg": "min"}],
        },
        {
            "target": "contract_end",
            "source_fields": [{"table": "base", "column": "签约结束时间", "agg": "max"}],
        },
        {"target": "event_type", "source_fields": [{"table": "附表7_纳入管理患者比例-个人统计", "column": "签约", "agg": "first"}]},
        {
            "target": "event_date",
            "source_fields": [{"table": "base", "column": "签约开始时间", "agg": "min"}],
        },
        {
            "target": "upload_date",
            "source_fields": [{"table": "附表1_入组管理", "column": "上传时间", "agg": "max"}],
        },
        {
            "target": "required_total_count",
            "source_fields": [{"table": "base", "column": "应上传人次数", "agg": "sum"}],
        },
        {
            "target": "uploaded_count",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "关键指标上传量", "agg": "sum"},
                {"table": "附表2_随访管理", "column": "关键指标上传量", "agg": "sum"},
                {"table": "附表3_年度检查", "column": "关键指标上传数", "agg": "sum"},
            ],
            "merge_strategy": "sum_across_tables",
        },
        {
            "target": "required_count",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "关键指标上传标准数", "agg": "sum"},
                {"table": "附表2_随访管理", "column": "关键指标上传标准数", "agg": "sum"},
                {"table": "附表3_年度检查", "column": "关键指标上传标准数", "agg": "sum"},
            ],
            "merge_strategy": "sum_across_tables",
        },
        {
            "target": "upload_completeness",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "上传率", "agg": "mean"},
                {"table": "附表2_随访管理", "column": "关键指标上传率", "agg": "mean"},
                {"table": "附表3_年度检查", "column": "关键指标上传率", "agg": "mean"},
            ],
            "merge_strategy": "mean_across_tables",
        },
        {
            "target": "hba1c",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-糖化血红蛋白", "agg": "max"},
                {"table": "附表2_随访管理", "column": "考核指标-糖化血红蛋白", "agg": "max"},
                {"table": "附表3_年度检查", "column": "考核指标-糖化血红蛋白", "agg": "max"},
            ],
            "merge_strategy": "first_non_null",
        },
        {
            "target": "hba1c_valid",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-糖化血红蛋白是否合规", "agg": "any_true"},
                {"table": "附表2_随访管理", "column": "考核指标-糖化血红蛋白是否合规", "agg": "any_true"},
                {"table": "附表3_年度检查", "column": "考核指标-糖化血红蛋白是否合规", "agg": "any_true"},
            ],
            "merge_strategy": "any_true_across_tables",
        },
        {
            "target": "hba1c_claim_count",
            "source_fields": [{"table": "附表11_核心指标相关项目申报次数", "column": "糖化血红蛋白申报次数", "agg": "sum"}],
        },
        {
            "target": "creatinine",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-肌酐", "agg": "max"},
                {"table": "附表2_随访管理", "column": "考核指标-肌酐", "agg": "max"},
                {"table": "附表3_年度检查", "column": "考核指标-肌酐", "agg": "max"},
            ],
            "merge_strategy": "first_non_null",
        },
        {
            "target": "creatinine_valid",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-肌酐是否合规", "agg": "any_true"},
                {"table": "附表2_随访管理", "column": "考核指标-肌酐是否合规", "agg": "any_true"},
                {"table": "附表3_年度检查", "column": "考核指标-肌酐是否合规", "agg": "any_true"},
            ],
            "merge_strategy": "any_true_across_tables",
        },
        {
            "target": "creatinine_claim_count",
            "source_fields": [{"table": "附表11_核心指标相关项目申报次数", "column": "肌酐申报次数", "agg": "sum"}],
        },
        {
            "target": "ldl_c",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-低密度脂蛋白胆固醇", "agg": "max"},
                {"table": "附表2_随访管理", "column": "考核指标-低密度脂蛋白胆固醇", "agg": "max"},
                {"table": "附表3_年度检查", "column": "考核指标-低密度脂蛋白胆固醇", "agg": "max"},
            ],
            "merge_strategy": "first_non_null",
        },
        {
            "target": "ldl_c_valid",
            "source_fields": [
                {"table": "附表1_入组管理", "column": "考核指标-低密度脂蛋白胆固醇是否合规", "agg": "any_true"},
                {"table": "附表2_随访管理", "column": "考核指标-低密度脂蛋白胆固醇是否合规", "agg": "any_true"},
                {"table": "附表3_年度检查", "column": "考核指标-低密度脂蛋白胆固醇是否合规", "agg": "any_true"},
            ],
            "merge_strategy": "any_true_across_tables",
        },
        {
            "target": "ldl_c_claim_count",
            "source_fields": [{"table": "附表11_核心指标相关项目申报次数", "column": "低密度脂蛋白胆固醇申报次数", "agg": "sum"}],
        },
        {
            "target": "age",
            "source_fields": [{"table": "附表7_纳入管理患者比例-个人统计", "column": "出生日期", "agg": "derive_age"}],
        },
    ],
}


# ===== LLM 增强说明 =====
def build_enrich_prompt(table_name: str, columns: list[str], samples: list[dict]) -> str:
    """为缺少说明的表生成 LLM prompt。"""
    col_text = "、".join(columns[:30])
    sample_text = "\n".join([str(row) for row in samples[:3]])
    return (
        f"你是一名医保数据专家。请为下表生成一段简短的业务说明（50~100 字），"
        f"说明其在糖尿病门特按人头付费考核中的用途。\n"
        f"表名：{table_name}\n"
        f"字段：{col_text}\n"
        f"样例数据：\n{sample_text}\n"
        f"业务说明："
    )
