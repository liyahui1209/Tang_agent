"""基于公共字段推断 processed 表之间的关系与基数。"""
from __future__ import annotations

import itertools
from typing import Any

from app.services.preprocessing_config import (
    CANDIDATE_KEYS,
    FIELD_ALIASES,
    relationship_desc,
)


def _canonical_fields(columns: list[dict]) -> set[str]:
    """返回一张表的所有 canonical 字段名。"""
    fields = set()
    for col in columns:
        name = col.get("name", "")
        canonical = col.get("canonical_name") or FIELD_ALIASES.get(name, name)
        if canonical:
            fields.add(canonical)
    return fields


def _has_candidate_key(columns: list[dict], key: str) -> bool:
    fields = _canonical_fields(columns)
    return key in fields


def _infer_cardinality(
    source_row_count: int,
    target_row_count: int,
    source_unique_ratio: float,
    target_unique_ratio: float,
    join_fields: list[str],
) -> str:
    """根据行数和唯一值比例推断基数。"""
    # 仅含机构编码的表通常对一个机构有多患者/多记录
    if set(join_fields) == {"医院编码"}:
        if source_row_count >= target_row_count:
            return "1:N"
        return "N:1"

    src_unique = source_unique_ratio >= 0.9
    tgt_unique = target_unique_ratio >= 0.9

    if src_unique and tgt_unique:
        return "1:1"
    if src_unique and not tgt_unique:
        return "1:N"
    if not src_unique and tgt_unique:
        return "N:1"
    return "N:M"


def _compute_confidence(join_fields: list[str], source_ratio: float, target_ratio: float) -> float:
    """综合字段匹配度和唯一值比例计算置信度。"""
    base = 0.6
    if "个人编码" in join_fields and "医院编码" in join_fields:
        base = 0.95
    elif "个人编码" in join_fields or "组合编码" in join_fields:
        base = 0.9
    elif "医院编码" in join_fields:
        base = 0.75
    elif "身份证号" in join_fields:
        base = 0.5

    avg_ratio = (source_ratio + target_ratio) / 2
    # 唯一值比例越高，置信度越高
    return round(min(base + avg_ratio * 0.05, 0.99), 2)


def infer_relationships(tables: list[dict], sample_size: int = 200) -> list[dict]:
    """根据表元数据推断表间关系。"""
    relationships: list[dict] = []
    seen_edges: set[tuple[str, str, tuple[str, ...]]] = set()

    # 预计算每张表的候选键集合
    table_keys = {t["table_key"]: t for t in tables}

    for src, tgt in itertools.combinations(tables, 2):
        src_key = src["table_key"]
        tgt_key = tgt["table_key"]

        src_fields = _canonical_fields(src["columns"])
        tgt_fields = _canonical_fields(tgt["columns"])
        common = src_fields & tgt_fields & set(CANDIDATE_KEYS)
        if not common:
            continue

        # 优先使用复合键：如果同时有个人编码和医院编码，优先组合
        if {"个人编码", "医院编码"} <= common:
            join_fields = ["医院编码", "个人编码"]
        elif "组合编码" in common:
            join_fields = ["组合编码"]
        elif "个人编码" in common:
            join_fields = ["个人编码"]
        elif "医院编码" in common:
            join_fields = ["医院编码"]
        elif "身份证号" in common:
            join_fields = ["身份证号"]
        elif "门特登记病种编码" in common:
            join_fields = ["门特登记病种编码"]
        else:
            join_fields = sorted(common)

        edge_key = tuple(sorted([src_key, tgt_key])) + (tuple(join_fields),)
        if edge_key in seen_edges:
            continue
        seen_edges.add(edge_key)

        # 计算 join 字段在各自表中的唯一值比例（用 sample_records 估算）
        src_unique_ratio = _estimate_unique_ratio(src, join_fields, sample_size)
        tgt_unique_ratio = _estimate_unique_ratio(tgt, join_fields, sample_size)

        rel_type = _infer_cardinality(
            src.get("row_count", 0),
            tgt.get("row_count", 0),
            src_unique_ratio,
            tgt_unique_ratio,
            join_fields,
        )
        confidence = _compute_confidence(join_fields, src_unique_ratio, tgt_unique_ratio)

        relationships.append({
            "source": src_key,
            "target": tgt_key,
            "join_fields": join_fields,
            "relationship_type": rel_type,
            "confidence": confidence,
            "business_desc": relationship_desc(src_key, tgt_key, join_fields, rel_type),
        })

    return relationships


def _estimate_unique_ratio(table: dict, join_fields: list[str], sample_size: int) -> float:
    """利用 sample_records 估算 join 字段组合的唯一值比例。"""
    samples = table.get("sample_records", [])[:sample_size]
    if not samples:
        return 0.5

    # 找到 sample 中对应的字段名（注意 sample 用的是原始列名）
    column_name_map = {}
    for col in table.get("columns", []):
        canonical = col.get("canonical_name") or col.get("name", "")
        column_name_map[canonical] = col["name"]

    values = []
    total = 0
    for row in samples:
        total += 1
        key_parts = []
        for field in join_fields:
            original = column_name_map.get(field, field)
            val = row.get(original, "")
            key_parts.append(str(val))
        if any(key_parts):
            values.append("|".join(key_parts))

    if total == 0:
        return 0.5
    unique = len(set(values))
    return unique / total
