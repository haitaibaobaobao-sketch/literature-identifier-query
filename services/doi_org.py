# -*- coding: utf-8 -*-
"""doi.org 官方解析服务适配：DOI 验证、Citeproc 元数据、BibTeX 引用。"""

from __future__ import annotations

from services.source import SourceFailure
from services.transport import (
    JsonTransport,
    UpstreamStatus,
    UpstreamTimeout,
    UpstreamUnavailable,
)
from utils.cache import TTLCache
from utils.records import Paper
from utils.text import author_text


class DoiOrgGateway:
    """封装 doi.org 的三类接口。"""

    def __init__(self, settings, transport: JsonTransport, cache: TTLCache) -> None:
        self.settings = settings
        self.transport = transport
        self.cache = cache

    # ---------- DOI 是否存在 ----------

    def verify(self, doi: str) -> dict:
        cache_key = "handle/verify/" + doi.lower()
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        try:
            payload = self.transport.get_json(self.settings.handle_endpoint + "/" + doi)
        except UpstreamStatus:
            return {"valid": False, "url": None, "error": "该DOI不存在或未注册"}
        except UpstreamTimeout:
            return {"valid": False, "url": None, "error": "DOI验证请求超时"}
        except UpstreamUnavailable:
            return {"valid": False, "url": None, "error": "无法连接到 doi.org，请检查网络"}
        except Exception as exc:
            return {"valid": False, "url": None, "error": "DOI验证出错: %s" % str(exc)}

        if int(payload.get("responseCode") or 0) != 1:
            result = {"valid": False, "url": None, "error": "该DOI不存在或未注册"}
        else:
            target = None
            for entry in payload.get("values") or []:
                if entry.get("type") == "URL":
                    target = (entry.get("data") or {}).get("value") or ""
                    break
            result = {"valid": True, "url": target, "error": None}

        self.cache.write(cache_key, result)
        return result

    # ---------- Citeproc 元数据 ----------

    def citeproc(self, doi: str) -> Paper | None:
        cache_key = "citeproc/" + doi.lower()
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        try:
            payload = self.transport.get_json(
                self.settings.doi_endpoint + "/" + doi,
                headers={"Accept": "application/vnd.citeprocjson"},
            )
        except UpstreamStatus as exc:
            if exc.status_code == 404:
                return None
            if exc.status_code == 406:
                raise SourceFailure("该DOI不支持Citeproc JSON格式") from exc
            raise SourceFailure("请求错误: %d" % exc.status_code) from exc
        except UpstreamTimeout as exc:
            raise SourceFailure("元数据请求超时，请稍后重试") from exc
        except UpstreamUnavailable as exc:
            raise SourceFailure("无法连接到 doi.org，请检查网络连接") from exc
        except Exception as exc:
            raise SourceFailure("获取元数据出错: %s" % str(exc)) from exc

        record = self._citeproc_record(doi, payload)
        self.cache.write(cache_key, record)
        return record

    def _citeproc_record(self, doi: str, payload: dict) -> Paper:
        title = payload.get("title", "无标题")
        if isinstance(title, list):
            title = title[0] if title else "无标题"

        journal = payload.get("container-title", "未知期刊")
        if isinstance(journal, list):
            journal = journal[0] if journal else "未知期刊"

        return Paper.build(
            title=title or "无标题",
            authors=author_text(payload.get("author") or [], "citeproc"),
            journal=journal or "未知期刊",
            year=self._pick_year(payload),
            doi=doi,
            abstract=payload.get("abstract", "") or "",
            publisher=payload.get("publisher", "") or "未知出版商",
            type=payload.get("type", "") or "未知类型",
            url=payload.get("URL", "") or "",
            source="citeproc",
            volume=payload.get("volume", "") or "",
            issue=payload.get("issue", "") or "",
            page=payload.get("page", "") or "",
            issn=payload.get("ISSN", []) or [],
            raw_data=payload,
        )

    @staticmethod
    def _pick_year(payload: dict) -> int | None:
        """Citeproc 的年份藏在 issued / published / created 三处，依次尝试。"""
        for field in ("issued", "published", "created"):
            block = payload.get(field) or {}
            parts = block.get("date-parts") or []
            if parts and parts[0] and parts[0][0]:
                try:
                    return int(parts[0][0])
                except (TypeError, ValueError):
                    continue
        return None

    # ---------- BibTeX ----------

    def bibtex(self, doi: str) -> tuple[str | None, str | None]:
        """成功返回 (文本, None)，失败返回 (None, 错误说明)。"""
        cache_key = "bibtex/" + doi.lower()
        cached = self.cache.read(cache_key)
        if cached is not None:
            return cached

        try:
            text = self.transport.get_text(
                self.settings.doi_endpoint + "/" + doi,
                headers={"Accept": "application/x-bibtex; charset=utf-8"},
            )
        except UpstreamStatus as exc:
            if exc.status_code == 404:
                return None, "未找到DOI为 %s 的论文" % doi
            if exc.status_code == 406:
                return None, "该DOI不支持BibTeX格式"
            return None, "请求错误: %d" % exc.status_code
        except UpstreamTimeout:
            return None, "BibTeX请求超时，请稍后重试"
        except UpstreamUnavailable:
            return None, "无法连接到 doi.org，请检查网络连接"
        except Exception as exc:
            return None, "获取BibTeX出错: %s" % str(exc)

        result = (text.strip(), None)
        self.cache.write(cache_key, result)
        return result
