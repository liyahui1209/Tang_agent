"""扫描 data/processed，发现 Excel 文件、Sheet、字段与样本数据。"""
from __future__ import annotations

import re
from typing import Any

import pandas as pd

from app.services.preprocessing_config import (
    PROCESSED_DIR,
    FIELD_ALIASES,
    IGNORED_COLUMNS,
    TABLE_BUSINESS_DESCRIPTIONS,
    COMMON_COLUMN_DESCRIPTIONS,
)


def _normalize_column_name(name: Any) -> str:
    s = str(name).strip()
    if s == "" or s.lower() == "nan":
        return ""
    return s


def _infer_dtype(series: pd.Series) -> str:
    """根据前 200 行样本推断字段类型。"""
    non_null = series.dropna()
    if non_null.empty:
        return "string"

    # 尝试数值
    try:
        converted = pd.to_numeric(non_null, errors="coerce")
        if converted.notna().sum() / len(non_null) >= 0.8:
            return "number"
    except Exception:
        pass

    # 尝试日期
    try:
        converted = pd.to_datetime(non_null, errors="coerce", format="mixed")
        if converted.notna().sum() / len(non_null) >= 0.5:
            return "date"
    except Exception:
        pass

    return "string"


def _make_sample_values(series: pd.Series, n: int = 3) -> list[Any]:
    non_null = series.dropna().head(n)
    return [v.isoformat() if hasattr(v, "isoformat") else v for v in non_null.tolist()]


def _table_key(file_stem: str, sheet_name: str) -> str:
    """根据文件名和 sheet 名生成表标识。"""
    # 去掉 `_样本同步脱敏版` 等后缀
    prefix = re.sub(r"_样本同步脱敏版.*$", "", file_stem).strip()

    # 如果 sheet 名本身已包含附表编号（如“附表4 患者签约明细”），直接用它作为表标识
    if sheet_name and re.match(r"附表\d+", sheet_name.strip()):
        return sheet_name.strip().replace(" ", "_")

    # 默认/通用 sheet 名（Sheet1 / SheetJS / 导出结果）使用文件名前缀
    if sheet_name in ("Sheet1", "导出结果") or str(sheet_name).startswith("Sheet"):
        return prefix.replace(" ", "_")

    return f"{prefix.replace(' ', '_')}_{sheet_name.strip().replace(' ', '_')}"


def discover_tables(max_rows: int = 200) -> dict:
    """发现 processed 目录下所有有效表，返回元数据列表与扫描告警。"""
    warnings: list[str] = []
    if not PROCESSED_DIR.exists():
        warnings.append(f"目录不存在：{PROCESSED_DIR}")
        return {"tables": [], "warnings": warnings}

    xlsx_files = sorted(PROCESSED_DIR.glob("*.xlsx"))
    if not xlsx_files:
        warnings.append(f"{PROCESSED_DIR} 下未找到 .xlsx 文件")

    tables: list[dict] = []
    for file_path in xlsx_files:
        try:
            xl = pd.ExcelFile(str(file_path))
        except Exception as e:
            warnings.append(f"无法解析文件 {file_path.name}：{e}")
            continue

        for sheet_name in xl.sheet_names:
            try:
                df = pd.read_excel(str(file_path), sheet_name=sheet_name, nrows=max_rows)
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
            raw_columns = [_normalize_column_name(c) for c in df.columns]
            # 处理空列名
            columns = []
            for i, c in enumerate(raw_columns):
                if not c:
                    c = f"列_{i + 1}"
                columns.append(c)
            df.columns = columns

            # 推断行数：用 nrows 读取时只能拿到 max_rows，这里尝试完整读取一列计数
            try:
                full_df = pd.read_excel(
                    str(file_path), sheet_name=sheet_name, usecols=[0]
                )
                row_count = len(full_df)
            except Exception:
                row_count = len(df)

            table_key = _table_key(file_path.stem, sheet_name)

            column_metadata: list[dict] = []
            for col in columns:
                if col in IGNORED_COLUMNS:
                    continue
                canonical = FIELD_ALIASES.get(col, col)
                series = df[col]
                column_metadata.append({
                    "name": col,
                    "canonical_name": canonical,
                    "dtype": _infer_dtype(series),
                    "sample_values": _make_sample_values(series),
                    "business_desc": COMMON_COLUMN_DESCRIPTIONS.get(col),
                })

            sample_records = df.head(5).fillna("").to_dict(orient="records")
            # 把非 JSON 友好的值转为字符串
            sample_records = [
                {k: (v.isoformat() if hasattr(v, "isoformat") else str(v) if pd.notna(v) else "")
                 for k, v in row.items()}
                for row in sample_records
            ]

            tables.append({
                "table_key": table_key,
                "file_name": file_path.name,
                "sheet_name": sheet_name,
                "row_count": row_count,
                "columns": column_metadata,
                "sample_records": sample_records,
                "business_desc": TABLE_BUSINESS_DESCRIPTIONS.get(table_key),
            })

    return {"tables": tables, "warnings": warnings}


def get_processed_files() -> list[str]:
    """返回 processed 目录下所有 xlsx 文件名。"""
    if not PROCESSED_DIR.exists():
        return []
    return [p.name for p in sorted(PROCESSED_DIR.glob("*.xlsx"))]
