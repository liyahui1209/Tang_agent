"""LLM 增强：为缺少业务说明的表和关系生成描述。"""
from __future__ import annotations

from app.services.preprocessing_config import build_enrich_prompt, relationship_desc
from app.services.llm_client import chat_completion_sync, is_llm_configured


def enrich_table_description(table: dict) -> str | None:
    """若表缺少业务说明，调用 LLM 生成；否则返回原说明。"""
    if table.get("business_desc"):
        return table["business_desc"]
    if not is_llm_configured():
        return None

    prompt = build_enrich_prompt(
        table_name=table.get("table_key", ""),
        columns=[c.get("name", "") for c in table.get("columns", [])],
        samples=table.get("sample_records", []),
    )
    messages = [{"role": "user", "content": prompt}]
    desc = chat_completion_sync(messages)
    if desc:
        # 去除可能的多余引号与换行
        desc = desc.strip("\"'\n ")
    return desc or None


def enrich_relationship_description(rel: dict) -> str:
    """若关系缺少业务说明，使用模板生成。"""
    if rel.get("business_desc"):
        return rel["business_desc"]
    return relationship_desc(
        rel.get("source", ""),
        rel.get("target", ""),
        rel.get("join_fields", []),
        rel.get("relationship_type", "N:M"),
    )


def enrich_schema(tables: list[dict], relationships: list[dict]) -> tuple[list[dict], list[dict]]:
    """为缺少说明的表/关系补全业务描述。"""
    for table in tables:
        table["business_desc"] = enrich_table_description(table)
    for rel in relationships:
        rel["business_desc"] = enrich_relationship_description(rel)
    return tables, relationships
