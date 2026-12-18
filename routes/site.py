# -*- coding: utf-8 -*-
"""浏览器页面路由。"""

from __future__ import annotations

import math

from flask import Blueprint, current_app, render_template, request

from utils.doi_codec import looks_like_doi, normalize_identifier

site = Blueprint("site", __name__)


def _service():
    return current_app.extensions["literature_service"]


def _settings():
    return current_app.extensions["settings"]


@site.get("/")
def home():
    return render_template("index.html")


@site.get("/search")
def search_results():
    keyword = (request.args.get("q") or "").strip()
    page = request.args.get("page", 1, type=int) or 1
    if page < 1:
        page = 1
    order = request.args.get("sort") or "relevance"

    if not keyword:
        return render_template("index.html", error="请输入搜索关键词")

    size = _settings().page_size
    records, total, issues = _service().search(
        keyword,
        page=page,
        per_page=size,
        order=order,
    )
    pages = math.ceil(total / size) if total > 0 else 0

    return render_template(
        "result.html",
        query=keyword,
        papers=records,
        total=total,
        page=page,
        total_pages=pages,
        sort=order,
        errors=issues,
    )


@site.get("/doi/<path:doi>")
def paper_detail(doi: str):
    clean = normalize_identifier(doi)
    if not looks_like_doi(clean):
        return render_template("index.html", error="DOI格式不正确，请检查后重试")

    record = _service().record_by_doi(clean)
    if record is None:
        return render_template("index.html", error="未找到DOI为 %s 的论文信息" % clean)

    bibtex, _ = _service().citation_for(clean)
    return render_template("detail.html", paper=record, bibtex=bibtex or "")
