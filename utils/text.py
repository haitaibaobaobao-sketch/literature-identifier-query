# -*- coding: utf-8 -*-
"""把各家接口返回的字段整理成页面可直接显示的文本。"""

from __future__ import annotations

import re
from typing import Any, Iterable

_TAG = re.compile(r"<[^>]+>")
_YEAR = re.compile(r"(\d{4})")


def author_text(entries: Iterable[Any], dialect: str) -> str:
    """按数据源的字段习惯拼接作者名。

    dialect 取 crossref / citeproc / openalex 三种。
    """
    names: list[str] = []

    for item in entries or []:
        if not isinstance(item, dict):
            continue

        if dialect == "openalex":
            label = item.get("display_name") or ""
            if not label:
                nested = item.get("author") or {}
                if isinstance(nested, dict):
                    label = nested.get("display_name") or ""
            if label:
                names.append(label)
            continue

        family = item.get("family") or ""
        given = item.get("given") or ""
        if given and family:
            names.append(given + " " + family)
        elif family:
            names.append(family)
        elif given and dialect == "crossref":
            names.append(given)

    if not names:
        return "未知作者"
    return ", ".join(names)


def date_text(node: Any) -> str:
    """CrossRef 的日期是 {"date-parts": [[年, 月, 日]]}，这里转成文本。"""
    if not node:
        return "未知日期"

    parts = node
    try:
        if isinstance(node, dict):
            parts = node.get("date-parts") or []
        if isinstance(parts, list) and parts and isinstance(parts[0], list):
            parts = parts[0]
        if not isinstance(parts, (list, tuple)) or not parts:
            return "未知日期"

        if len(parts) >= 3:
            return "%s-%02d-%02d" % (parts[0], int(parts[1]), int(parts[2]))
        if len(parts) == 2:
            return "%s-%02d" % (parts[0], int(parts[1]))
        return str(parts[0])
    except (TypeError, ValueError, IndexError):
        return "未知日期"


def year_number(node: Any) -> int | None:
    """从各种日期写法里提取四位年份。"""
    if not node:
        return None

    try:
        if isinstance(node, dict):
            parts = node.get("date-parts") or []
            if parts and parts[0] and parts[0][0]:
                return int(parts[0][0])
            return None

        if isinstance(node, (list, tuple)):
            head = node[0] if node else None
            if isinstance(head, (list, tuple)) and head:
                return int(head[0])
            if isinstance(head, (int, float)):
                return int(head)
            return None

        if isinstance(node, str):
            found = _YEAR.search(node)
            return int(found.group(1)) if found else None

        if isinstance(node, (int, float)):
            return int(node)
    except (TypeError, ValueError, IndexError):
        return None

    return None


def strip_markup(raw: str) -> str:
    """CrossRef 的摘要里会夹带 HTML 标签，展示前去掉。"""
    if not raw:
        return ""
    return _TAG.sub("", str(raw)).strip()
