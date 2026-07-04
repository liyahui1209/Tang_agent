"""考核数据抽取：按 EXTRACTION_RULES 从 processed 表关联、聚合生成考核宽表。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.models import ExtractionJob, UploadSession
from app.services.preprocessing_config import (
    PROCESSED_DIR,
    FIELD_ALIASES,
    EXTRACTION_RULES,
)
from app.services.schema_discovery_service import _table_key
from app.services.upload_service import EXCEL_COLUMN_MAP, create_session, ingest_dataframe


EXPORT_DIR = Path(__file__).resolve().parents[3] / "data" / "exports"
# 用于文件输出的中文表头（优先与 data/raw 对齐）
INTERNAL_TO_CHINESE = {v: k for k, v in EXCEL_COLUMN_MAP.items()}
# 规则中额外字段的中文名
INTERNAL_TO_CHINESE.update({
    "sample_seq": "样本序号",
    "combo_code": "组合编码",
})


def _ensure_exports_dir() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def _load_processed_tables() -> dict:
    """加载 processed 目录下所有 xlsx 文件，返回 {tables, warnings}。"""
    tables: dict[str, pd.DataFrame] = {}
    warnings: list[str] = []

    if not PROCESSED_DIR.exists():
        warnings.append(f"目录不存在：{PROCESSED_DIR}")
        return {"tables": tables, "warnings": warnings}

    xlsx_files = sorted(PROCESSED_DIR.glob("*.xlsx"))
    if not xlsx_files:
        warnings.append(f"{PROCESSED_DIR} 下未找到 .xlsx 文件")

    for file_path in xlsx_files:
        try:
            xl = pd.ExcelFile(str(file_path))
        except Exception as e:
            warnings.append(f"无法解析文件 {file_path.name}：{e}")
            continue
        for sheet_name in xl.sheet_names:
            try:
                df = pd.read_excel(str(file_path), sheet_name=sheet_name)
            except Exception as e:
                warnings.append(f"{file_path.name} / {sheet_name} 读取失败：{e}")
                continue
            if df.empty:
                continue
            if len(df.columns) < 2:
                warnings.append(
                    f"{file_path.name} / {sheet_name} 字段数过少（{len(df.columns)} 列），已跳过"
                )
                continue

            # 标准化列名
            columns = []
            for i, c in enumerate(df.columns):
                s = str(c).strip()
                if s == "" or s.lower() == "nan":
                    s = f"列_{i + 1}"
                columns.append(s)
            df.columns = columns

            # 应用字段别名归一化
            df = df.rename(columns=FIELD_ALIASES)

            key = _table_key(file_path.stem, sheet_name)
            tables[key] = df
    return {"tables": tables, "warnings": warnings}


def _determine_join_keys(base_cols: set[str], source_cols: set[str]) -> list[str] | None:
    """根据字段优先级确定 base 与 source 之间的关联键。"""
    if "组合编码" in base_cols and "组合编码" in source_cols:
        return ["组合编码"]
    has_org = "医院编码" in base_cols and "医院编码" in source_cols
    has_patient = "个人编码" in base_cols and "个人编码" in source_cols
    if has_org and has_patient:
        return ["医院编码", "个人编码"]
    if has_patient:
        return ["个人编码"]
    if has_org:
        return ["医院编码"]
    if "身份证号" in base_cols and "身份证号" in source_cols:
        return ["身份证号"]
    return None


def _parse_bool_series(s: pd.Series) -> pd.Series:
    """将中文/英文布尔值解析为 bool，无法解析为 NaN。"""
    if pd.api.types.is_bool_dtype(s):
        return s
    mapping = {
        "是": True, "yes": True, "true": True, "1": True, "t": True,
        "否": False, "no": False, "false": False, "0": False, "f": False,
    }
    lower = s.astype(str).str.lower().str.strip()
    return lower.map(mapping)


def _to_numeric(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce")


def _derive_age(s: pd.Series) -> pd.Series:
    """从出生日期计算截止到 2026-12-31 的年龄。"""
    ref = pd.Timestamp("2026-12-31")
    dates = pd.to_datetime(s, errors="coerce")
    days = (ref - dates).dt.days
    age = (days / 365.25).round().astype("Int64")
    return age


def _aggregate_group(
    df: pd.DataFrame,
    source_col: str,
    agg: str,
    join_keys: list[str],
) -> pd.Series:
    """将 source 表按 join_keys 聚合到 base 粒度。"""
    if source_col not in df.columns:
        # 尝试字段别名归一化
        source_col = FIELD_ALIASES.get(source_col, source_col)
    if source_col not in df.columns:
        return pd.Series(dtype=object)

    # 避免 source_col 与 join_key 重复导致列重复
    cols = list(dict.fromkeys(join_keys + [source_col]))
    sub = df[cols].copy()

    if agg == "derive_age":
        grouped = sub.groupby(join_keys, dropna=False)[source_col]
        return _derive_age(grouped.first())

    if agg in ("any_true", "any_true_across_tables"):
        sub[source_col] = _parse_bool_series(sub[source_col])
        return sub.groupby(join_keys, dropna=False)[source_col].any()

    # 数值型聚合先转数值
    if agg in ("sum", "mean"):
        sub[source_col] = _to_numeric(sub[source_col])

    grouped = sub.groupby(join_keys, dropna=False)[source_col]
    if agg == "first":
        return grouped.first()
    if agg == "min":
        return grouped.min()
    if agg == "max":
        return grouped.max()
    if agg == "sum":
        return grouped.sum(min_count=1)
    if agg == "mean":
        return grouped.mean()
    # 默认 first
    return grouped.first()


def _merge_series(series_list: list[pd.Series], strategy: str) -> pd.Series:
    """合并来自多张表的同义序列。"""
    if not series_list:
        return pd.Series(dtype=object)
    if len(series_list) == 1:
        return series_list[0]

    merged = pd.concat(series_list, axis=1)

    if strategy == "sum_across_tables":
        # 先转数值再按行求和
        numeric = merged.apply(lambda col: pd.to_numeric(col.astype(str).str.replace(",", ""), errors="coerce"))
        return numeric.sum(axis=1, min_count=1)
    if strategy == "mean_across_tables":
        numeric = merged.apply(lambda col: pd.to_numeric(col.astype(str).str.replace(",", ""), errors="coerce"))
        return numeric.mean(axis=1)
    if strategy == "any_true_across_tables":
        bool_df = merged.apply(lambda col: _parse_bool_series(col))
        return bool_df.any(axis=1)
    # first_non_null：取第一张表非空值
    return merged.bfill(axis=1).iloc[:, 0]


def _build_output_column(
    base_df: pd.DataFrame,
    rule: dict,
    tables: dict[str, pd.DataFrame],
    warnings: list[str],
) -> pd.Series:
    """根据单条 output_columns 规则生成输出列。"""
    target = rule["target"]

    if rule.get("source") == "row_number":
        return pd.Series(range(1, len(base_df) + 1), index=base_df.index, name=target)

    source_fields = rule.get("source_fields", [])
    if not source_fields:
        warnings.append(f"字段 {target} 未配置 source_fields")
        return pd.Series(index=base_df.index, name=target, dtype=object)

    base_cols = set(base_df.columns) | set(base_df.index.names)
    series_list: list[pd.Series] = []

    for sf in source_fields:
        table_key = sf["table"]
        source_col = sf["column"]
        agg = sf.get("agg", "first")

        if table_key == "base":
            src_df = base_df.reset_index()
            join_keys = list(base_df.index.names)
        elif table_key not in tables:
            warnings.append(f"字段 {target} 依赖的表 {table_key} 不存在，已跳过")
            continue
        else:
            src_df = tables[table_key]
            join_keys = _determine_join_keys(base_cols, set(src_df.columns))
            if not join_keys:
                warnings.append(
                    f"字段 {target} 无法在 base 与 {table_key} 之间找到关联键，已跳过"
                )
                continue

        series = _aggregate_group(src_df, source_col, agg, join_keys)
        if series.empty:
            warnings.append(f"字段 {target} 在 {table_key}.{source_col} 无有效数据")
            continue
        series.name = target
        # 对齐到 base 索引
        series = series.reindex(base_df.index)
        series_list.append(series)

    strategy = rule.get("merge_strategy", "first_non_null")
    merged = _merge_series(series_list, strategy)
    merged.name = target
    return merged


def _build_output_dataframe(
    tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, list[str]]:
    """根据 EXTRACTION_RULES 构建考核宽表。"""
    warnings: list[str] = []
    base_table = EXTRACTION_RULES["base_table"]
    target_grain = EXTRACTION_RULES["target_grain"]

    if base_table not in tables:
        available = ", ".join(sorted(tables.keys())) or "无"
        raise ValueError(f"基础表 {base_table} 不存在，无法抽取。当前可用表：{available}")

    base_df = tables[base_table].copy()
    missing_grain = [c for c in target_grain if c not in base_df.columns]
    if missing_grain:
        raise ValueError(
            f"基础表 {base_table} 缺少粒度字段：{', '.join(missing_grain)}，"
            f"当前字段：{', '.join(base_df.columns)}"
        )

    # 确保粒度唯一
    base_df = base_df.drop_duplicates(subset=target_grain, keep="first")
    base_df = base_df.set_index(target_grain)

    output_cols: list[pd.Series] = []
    for rule in EXTRACTION_RULES["output_columns"]:
        series = _build_output_column(base_df, rule, tables, warnings)
        output_cols.append(series)

    output_df = pd.concat(output_cols, axis=1)
    output_df = output_df.reset_index(drop=True)

    # 如果所有列都是空值，说明没有任何规则命中有效数据
    if output_df.empty or output_df.isna().all().all():
        raise ValueError("未生成任何有效考核数据，请检查 processed 数据与抽取规则")

    return output_df, warnings


def _save_to_excel(df: pd.DataFrame, name_prefix: str = "考核数据抽取") -> Path:
    """保存为带中文表头的 Excel 文件。"""
    _ensure_exports_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = EXPORT_DIR / f"{name_prefix}_{timestamp}.xlsx"
    # 中文表头
    chinese_columns = {c: INTERNAL_TO_CHINESE.get(c, c) for c in df.columns}
    df = df.rename(columns=chinese_columns)
    df.to_excel(str(file_path), index=False, engine="openpyxl")
    return file_path


def run_extraction(
    db: Session,
    output_mode: str,
    session_name: str | None = None,
) -> ExtractionJob:
    """执行考核数据抽取，返回 ExtractionJob。"""
    job = ExtractionJob(
        output_mode=output_mode,
        session_name=session_name,
        status="running",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        loaded = _load_processed_tables()
        tables = loaded["tables"]
        load_warnings = loaded["warnings"]
        if not tables:
            raise ValueError("data/processed 目录下没有可解析的表")

        output_df, build_warnings = _build_output_dataframe(tables)
        all_warnings = load_warnings + build_warnings

        # 先保存文件（两种模式都保留，便于追溯）
        prefix = session_name or "考核数据抽取"
        file_path = _save_to_excel(output_df, name_prefix=prefix)

        job.rows = len(output_df)
        job.file_path = str(file_path)
        job.message = "；".join(all_warnings) if all_warnings else None

        if output_mode == "session":
            # 使用英文内部列名写入 ingestion
            internal_df = output_df.rename(
                columns={v: k for k, v in INTERNAL_TO_CHINESE.items() if k in output_df.columns}
            )
            upload_session = create_session(db, str(file_path), session_name or f"抽取-{file_path.stem}")
            ingest_dataframe(db, internal_df, upload_session)
            job.upload_session_id = upload_session.id

        job.status = "completed"
        job.completed_at = datetime.now()
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    except Exception as e:
        job.status = "failed"
        job.message = f"{e}"
        job.completed_at = datetime.now()
        db.add(job)
        db.commit()
        db.refresh(job)
        raise
