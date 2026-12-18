# -*- coding: utf-8 -*-
"""把各个数据源组装成一个对页面友好的服务对象。"""

from __future__ import annotations

from config import Settings
from services.crossref import CrossrefSource
from services.doi_org import DoiOrgGateway
from services.merge import arrange, blend, dedupe
from services.openalex import OpenAlexSource
from services.source import SourceFailure
from services.transport import JsonTransport
from utils.cache import TTLCache
from utils.records import Paper


class LiteratureService:
    """页面路由只跟这个对象打交道。"""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.cache = TTLCache(
            ttl=settings.cache_ttl,
            capacity=settings.cache_capacity,
            enabled=settings.cache_enabled,
        )
        self.transport = JsonTransport(
            timeout=settings.request_timeout,
            retries=settings.request_retries,
            agent="LiteratureLookup/1.0",
        )
        self.crossref = CrossrefSource(settings, self.transport, self.cache)
        self.openalex = OpenAlexSource(settings, self.transport, self.cache)
        self.doi_org = DoiOrgGateway(settings, self.transport, self.cache)

    def search(
        self,
        query: str,
        page: int = 1,
        per_page: int | None = None,
        order: str = "relevance",
        source: str = "all",
    ) -> tuple[list[Paper], int, list[str]]:
        """返回 (记录列表, 总数, 错误提示列表)。"""
        size = per_page or self.settings.page_size
        records: list[Paper] = []
        issues: list[str] = []
        total = 0

        if source in ("crossref", "all"):
            result = self.crossref.search(query, page, size)
            records.extend(result.records)
            if result.error:
                issues.append(result.error)
            total = max(total, result.total)

        if source in ("openalex", "all"):
            result = self.openalex.search(query, page, size)
            records.extend(result.records)
            if result.error:
                issues.append(result.error)
            if source == "openalex":
                total = result.total

        return arrange(dedupe(records), order), total, issues

    def record_by_doi(self, doi: str) -> Paper | None:
        """先查两个元数据库，都查不到时再走 doi.org 的 Citeproc 接口。"""
        crossref_record = None
        openalex_record = None

        try:
            crossref_record = self.crossref.lookup(doi)
        except SourceFailure:
            crossref_record = None

        try:
            openalex_record = self.openalex.lookup(doi)
        except SourceFailure:
            openalex_record = None

        if crossref_record and openalex_record:
            return blend(crossref_record, openalex_record)
        if crossref_record:
            return crossref_record
        if openalex_record:
            return openalex_record

        try:
            return self.doi_org.citeproc(doi)
        except SourceFailure:
            return None

    def citation_for(self, doi: str) -> tuple[str | None, str | None]:
        return self.doi_org.bibtex(doi)

    def verify_doi(self, doi: str) -> dict:
        return self.doi_org.verify(doi)
