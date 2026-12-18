# -*- coding: utf-8 -*-
"""文献记录的统一载体。

记录本身就是一个 dict，因此可以直接交给 Flask 的 jsonify；
额外提供属性访问，让模板里可以写 paper.title 而不是 paper['title']。
缺失字段会抛出 AttributeError，模板里的 `is defined` 判断才能按预期工作。
"""

from __future__ import annotations

from typing import Any


_DEFAULT_FIELDS: dict[str, Any] = {
    "title": "无标题",
    "authors": "未知作者",
    "journal": "未知期刊",
    "year": None,
    "date": "未知日期",
    "doi": "",
    "abstract": "",
    "cited_count": 0,
    "publisher": "未知出版商",
    "type": "未知类型",
    "url": "",
    "source": "",
}


class Paper(dict):
    """一条文献元数据。"""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    @classmethod
    def build(cls, **values: Any) -> "Paper":
        """以默认字段为底，叠加本次解析出的值。"""
        record = cls(_DEFAULT_FIELDS)
        record.update(values)
        return record

    def copy_as_paper(self) -> "Paper":
        """返回同类型副本，合并数据时使用。"""
        return Paper(self)

    def has_value(self, field: str) -> bool:
        """字段存在且不是空值时返回 True。"""
        value = self.get(field)
        if value is None:
            return False
        if isinstance(value, (str, list, tuple, dict)) and len(value) == 0:
            return False
        return True
