# -*- coding: utf-8 -*-
"""给程序调用的 JSON 接口。"""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from utils.doi_codec import looks_like_doi, normalize_identifier

rest = Blueprint("rest", __name__, url_prefix="/api")


def _service():
    return current_app.extensions["literature_service"]


def _settings():
    return current_app.extensions["settings"]


@rest.get("/search")
def search_api():
    keyword = (request.args.get("q") or "").strip()
    page = request.args.get("page", 1, type=int) or 1
    per_page = request.args.get("per_page", _settings().page_size, type=int) or _settings().page_size
    order = request.args.get("sort") or "relevance"
    source = request.args.get("source") or "all"

    if not keyword:
        return jsonify({"error": "缺少搜索关键词参数 q", "results": [], "total": 0}), 400

    if page < 1:
        page = 1
    if per_page > _settings().page_size_limit:
        per_page = _settings().page_size_limit

    records, total, issues = _service().search(
        keyword,
        page=page,
        per_page=per_page,
        order=order,
        source=source,
    )

    return jsonify(
        {
            "results": records,
            "total": total,
            "page": page,
            "per_page": per_page,
            "errors": issues if issues else None,
        }
    )


@rest.get("/doi/<path:doi>")
def doi_api(doi: str):
    clean = normalize_identifier(doi)
    if not looks_like_doi(clean):
        return jsonify({"error": "DOI格式不正确"}), 400

    record = _service().record_by_doi(clean)
    if record is None:
        return jsonify({"error": "未找到DOI为 %s 的论文" % clean}), 404

    return jsonify(record)


@rest.get("/bibtex/<path:doi>")
def bibtex_api(doi: str):
    clean = normalize_identifier(doi)
    if not looks_like_doi(clean):
        return jsonify({"error": "DOI格式不正确", "bibtex": None}), 400

    text, problem = _service().citation_for(clean)
    if problem:
        return jsonify({"bibtex": None, "error": problem}), 404

    return jsonify({"bibtex": text, "error": None})


@rest.get("/verify/<path:doi>")
def verify_api(doi: str):
    clean = normalize_identifier(doi)
    if not looks_like_doi(clean):
        return jsonify({"valid": False, "error": "DOI格式不正确"}), 400

    return jsonify(_service().verify_doi(clean))
