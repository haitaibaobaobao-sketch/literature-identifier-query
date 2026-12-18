# -*- coding: utf-8 -*-
"""平台运行参数。

所有参数都可以用环境变量覆盖；没有设置时使用本文件给出的默认值。
把参数集中在这里，业务代码只读取 Settings 实例，不再直接碰 os.environ。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# 项目根目录下的 .env 会在导入本模块时被读入环境变量
load_dotenv()


def _as_bool(name: str, default: bool) -> bool:
    """把常见写法（1/true/yes/on）解析成布尔值。"""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _as_int(name: str, default: int) -> int:
    """读取整数配置；写错时退回默认值，避免启动直接失败。"""
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw.strip())
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Settings:
    """一次运行期间保持不变的配置集合。"""

    secret_key: str
    debug: bool
    request_timeout: int
    request_retries: int
    page_size: int
    page_size_limit: int
    crossref_endpoint: str
    crossref_mailbox: str
    openalex_endpoint: str
    openalex_mailbox: str
    doi_endpoint: str
    handle_endpoint: str
    cache_enabled: bool
    cache_ttl: int
    cache_capacity: int

    @classmethod
    def load(cls) -> "Settings":
        """从环境变量组装配置对象。"""
        return cls(
            secret_key=os.getenv("SECRET_KEY", "literature-lookup-session-key"),
            debug=_as_bool("DEBUG", True),
            request_timeout=_as_int("API_TIMEOUT", 15),
            request_retries=_as_int("API_RETRY_COUNT", 2),
            page_size=_as_int("PER_PAGE", 10),
            page_size_limit=50,
            crossref_endpoint="https://api.crossref.org",
            crossref_mailbox=os.getenv("CROSSREF_MAILTO", ""),
            openalex_endpoint="https://api.openalex.org",
            openalex_mailbox=os.getenv("OPENALEX_MAILTO", ""),
            doi_endpoint="https://doi.org",
            handle_endpoint="https://doi.org/api/handles",
            cache_enabled=_as_bool("CACHE_ENABLED", True),
            cache_ttl=_as_int("CACHE_TTL", 1800),
            cache_capacity=_as_int("CACHE_MAX_SIZE", 500),
        )

    def endpoint_for(self, name: str) -> str:
        """按名字取数据源地址，供日志和错误提示使用。"""
        table = {
            "crossref": self.crossref_endpoint,
            "openalex": self.openalex_endpoint,
            "doi": self.doi_endpoint,
        }
        return table.get(name, "")
