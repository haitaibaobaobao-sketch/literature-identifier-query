# -*- coding: utf-8 -*-
"""DOI 的清洗与格式判断。"""

from __future__ import annotations

import re

# DOI 由注册机构前缀（10.xxxx）和斜杠后的后缀组成
_SHAPE = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)

_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi:",
)


def normalize_identifier(raw: str) -> str:
    """去掉常见的网址前缀和首尾空白，留下裸 DOI。"""
    if not raw:
        return ""
    text = str(raw).strip()
    lowered = text.lower()
    for prefix in _PREFIXES:
        if lowered.startswith(prefix):
            return text[len(prefix):].strip()
    return text


def looks_like_doi(raw: str) -> bool:
    """只做格式判断，不联网。"""
    if not raw or not isinstance(raw, str):
        return False
    return bool(_SHAPE.match(raw.strip()))


def doi_landing_url(doi: str) -> str:
    """生成 doi.org 的跳转地址。"""
    return "https://doi.org/" + normalize_identifier(doi)
