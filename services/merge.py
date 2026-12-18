# -*- coding: utf-8 -*-
"""多数据源结果的去重、排序与字段合并。"""

from __future__ import annotations

from typing import Iterable

from utils.records import Paper

# 这些字段允许用第二数据源补空缺
_FILLABLE = ("abstract", "cited_count", "open_access", "open_access_url", "concepts", "type")


def dedupe(records: Iterable[Paper]) -> list[Paper]:
    """同一 DOI 只保留最先出现的一条。"""
    seen: set[str] = set()
    kept: list[Paper] = []
    for record in records:
        doi = (record.get("doi") or "").strip().lower()
        if doi:
            if doi in seen:
                continue
            seen.add(doi)
        kept.append(record)
    return kept


def arrange(records: list[Paper], order: str) -> list[Paper]:
    """按页面选择的方式排序；相关度顺序保持数据源原样。"""
    if not records or order in (None, "", "relevance"):
        return records

    if order in ("year", "year_desc"):
        return sorted(records, key=lambda p: p.get("year") or 0, reverse=True)
    if order == "year_asc":
        return sorted(records, key=lambda p: p.get("year") or 9999)
    if order == "citations":
        return sorted(records, key=lambda p: p.get("cited_count") or 0, reverse=True)
    return records


def blend(primary: Paper | None, secondary: Paper | None) -> Paper:
    """以 primary 为主，secondary 只负责补齐空缺字段。"""
    if not primary:
        return secondary if secondary else Paper.build()
    if not secondary:
        return primary

    merged = primary.copy_as_paper()
    for field in _FILLABLE:
        if not merged.has_value(field) and secondary.has_value(field):
            merged[field] = secondary[field]
    return merged
