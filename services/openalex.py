# -*- coding: utf-8 -*-
"""OpenAlex 数据源适配。"""

from __future__ import annotations

from services.source import SearchPage, Source, SourceFailure
from services.transport import UpstreamStatus
from utils.records import Paper
from utils.text import author_text


class OpenAlexSource(Source):
    """通过 OpenAlex Works API 检索开放学术记录。"""

    label = "OpenAlex"

    def _headers(self) -> dict[str, str]:
        return {"User-Agent": "LiteratureLookup/1.0", "Accept": "application/json"}

    def _common_params(self) -> dict[str, str]:
        if self.settings.openalex_mailbox:
            return {"mailto": self.settings.openalex_mailbox}
        return {}

    @staticmethod
    def _restore_abstract(index: dict | None) -> str:
        """OpenAlex 把摘要存成“词 → 位置”的倒排索引，这里还原成句子。"""
        if not index or not isinstance(index, dict):
            return ""
        try:
            slots: dict[int, str] = {}
            for word, positions in index.items():
                for slot in positions or []:
                    slots[int(slot)] = word
            if not slots:
                return ""
            length = max(slots) + 1
            return " ".join(slots.get(i, "") for i in range(length)).strip()
        except (TypeError, ValueError, AttributeError):
            return ""

    def _to_paper(self, item: dict) -> Paper:
        location = item.get("primary_location") or {}
        origin = location.get("source") or {}

        raw_doi = item.get("doi") or ""
        doi = raw_doi.replace("https://doi.org/", "").replace("http://doi.org/", "")

        concepts = [
            entry.get("display_name", "")
            for entry in (item.get("concepts") or [])[:5]
            if entry.get("display_name")
        ]

        year = item.get("publication_year")

        return Paper.build(
            title=item.get("title") or "无标题",
            authors=author_text(item.get("authorships") or [], "openalex"),
            journal=origin.get("display_name") or "未知期刊",
            year=year,
            date=str(year) if year else "未知日期",
            doi=doi,
            abstract=self._restore_abstract(item.get("abstract_inverted_index")),
            cited_count=item.get("cited_by_count", 0) or 0,
            publisher=origin.get("host_organization_name") or "未知出版商",
            type=item.get("type") or "未知类型",
            url=item.get("id", "") or "",
            source="openalex",
            concepts=concepts,
        )

    def search(self, query: str, page: int, per_page: int) -> SearchPage:
        keyword = (query or "").strip()
        if not keyword:
            return SearchPage(records=[], total=0, page=page, per_page=per_page, error="搜索关键词不能为空")

        cache_key = "openalex/query/%s/%d/%d" % (keyword.lower(), page, per_page)
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        params = self._common_params()
        params.update({"search": keyword, "page": page, "per_page": per_page})

        try:
            payload = self.transport.get_json(
                self.settings.openalex_endpoint + "/works",
                params=params,
                headers=self._headers(),
            )
        except Exception as exc:
            return SearchPage(records=[], total=0, page=page, per_page=per_page, error=self.explain(exc))

        records = [self._to_paper(item) for item in (payload.get("results") or [])]
        meta = payload.get("meta") or {}
        result = SearchPage(
            records=records,
            total=int(meta.get("count") or 0),
            page=page,
            per_page=per_page,
        )
        self.cache.write(cache_key, result)
        return result

    def lookup(self, doi: str) -> Paper | None:
        cache_key = "openalex/doi/" + doi.lower()
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        try:
            payload = self.transport.get_json(
                self.settings.openalex_endpoint + "/works/doi:" + doi,
                params=self._common_params(),
                headers=self._headers(),
            )
        except UpstreamStatus as exc:
            if exc.status_code == 404:
                return None
            raise self.failure(exc) from exc
        except Exception as exc:
            raise self.failure(exc) from exc

        record = self._to_paper(payload)
        self.cache.write(cache_key, record)
        return record
