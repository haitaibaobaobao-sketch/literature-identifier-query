# -*- coding: utf-8 -*-
"""CrossRef 数据源适配。"""

from __future__ import annotations

from services.source import SearchPage, Source, SourceFailure
from services.transport import UpstreamStatus
from utils.records import Paper
from utils.text import author_text, date_text, strip_markup, year_number


class CrossrefSource(Source):
    """通过 CrossRef REST API 检索期刊论文元数据。"""

    label = "CrossRef"

    def _headers(self) -> dict[str, str]:
        agent = "LiteratureLookup/1.0"
        if self.settings.crossref_mailbox:
            agent += " (mailto:%s)" % self.settings.crossref_mailbox
        return {"User-Agent": agent, "Accept": "application/json"}

    def _to_paper(self, item: dict) -> Paper:
        titles = item.get("title") or []
        title = titles[0] if titles else "无标题"

        journals = item.get("container-title") or []
        journal = journals[0] if journals else "未知期刊"

        stamp = item.get("published-print") or item.get("published-online") or item.get("created")

        return Paper.build(
            title=title or "无标题",
            authors=author_text(item.get("author") or [], "crossref"),
            journal=journal or "未知期刊",
            year=year_number(stamp),
            date=date_text(stamp),
            doi=item.get("DOI", "") or "",
            abstract=strip_markup(item.get("abstract", "")),
            cited_count=item.get("is-referenced-by-count", 0) or 0,
            publisher=item.get("publisher", "") or "未知出版商",
            type=item.get("type", "") or "未知类型",
            url=item.get("URL", "") or "",
            source="crossref",
        )

    def search(self, query: str, page: int, per_page: int) -> SearchPage:
        keyword = (query or "").strip()
        if not keyword:
            return SearchPage(records=[], total=0, page=page, per_page=per_page, error="搜索关键词不能为空")

        cache_key = "crossref/query/%s/%d/%d" % (keyword.lower(), page, per_page)
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        params = {
            "query": keyword,
            "rows": per_page,
            "offset": (page - 1) * per_page,
            "sort": "relevance",
            "order": "desc",
        }
        if self.settings.crossref_mailbox:
            params["mailto"] = self.settings.crossref_mailbox

        try:
            payload = self.transport.get_json(
                self.settings.crossref_endpoint + "/works",
                params=params,
                headers=self._headers(),
            )
        except Exception as exc:
            return SearchPage(records=[], total=0, page=page, per_page=per_page, error=self.explain(exc))

        message = payload.get("message") or {}
        items = message.get("items") or []
        result = SearchPage(
            records=[self._to_paper(item) for item in items],
            total=int(message.get("total-results") or 0),
            page=page,
            per_page=per_page,
        )
        self.cache.write(cache_key, result)
        return result

    def lookup(self, doi: str) -> Paper | None:
        cache_key = "crossref/doi/" + doi.lower()
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        try:
            payload = self.transport.get_json(
                self.settings.crossref_endpoint + "/works/" + doi,
                headers=self._headers(),
            )
        except UpstreamStatus as exc:
            if exc.status_code == 404:
                return None
            raise self.failure(exc) from exc
        except Exception as exc:
            raise self.failure(exc) from exc

        record = self._to_paper(payload.get("message") or {})
        self.cache.write(cache_key, record)
        return record
