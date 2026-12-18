# -*- coding: utf-8 -*-
"""数据源公共接口。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from config import Settings
from services.transport import (
    JsonTransport,
    UpstreamError,
    UpstreamFormat,
    UpstreamStatus,
    UpstreamTimeout,
    UpstreamUnavailable,
)
from utils.cache import TTLCache
from utils.records import Paper


@dataclass
class SearchPage:
    """一次关键词搜索的返回结果。"""

    records: list[Paper] = field(default_factory=list)
    total: int = 0
    page: int = 1
    per_page: int = 0
    error: str | None = None


class SourceFailure(Exception):
    """查询单篇文献失败，消息可直接展示给用户。"""


class Source(ABC):
    """所有数据源适配器的共同父类。"""

    label = "数据源"

    def __init__(self, settings: Settings, transport: JsonTransport, cache: TTLCache) -> None:
        self.settings = settings
        self.transport = transport
        self.cache = cache

    @abstractmethod
    def search(self, query: str, page: int, per_page: int) -> SearchPage:
        """按关键词检索。"""

    @abstractmethod
    def lookup(self, doi: str) -> Paper | None:
        """按 DOI 取单篇记录；对方明确表示不存在时返回 None。"""

    def explain(self, exc: Exception) -> str:
        """把底层异常翻译成用户能看懂的一句话。"""
        if isinstance(exc, UpstreamTimeout):
            return "%s API 请求超时，请稍后重试" % self.label
        if isinstance(exc, UpstreamUnavailable):
            return "无法连接到 %s API，请检查网络连接" % self.label
        if isinstance(exc, UpstreamStatus):
            return "%s API 返回错误: %d" % (self.label, exc.status_code)
        if isinstance(exc, UpstreamFormat):
            return "%s 返回的数据格式异常" % self.label
        if isinstance(exc, UpstreamError):
            return "%s 查询出错: %s" % (self.label, str(exc))
        return "%s 查询出错: %s" % (self.label, str(exc))

    def failure(self, exc: Exception) -> SourceFailure:
        return SourceFailure(self.explain(exc))
