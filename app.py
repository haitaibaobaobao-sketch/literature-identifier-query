# -*- coding: utf-8 -*-
"""文献标识查询平台 V1.0 —— 应用入口。

启动方式：
    python app.py

生产环境可以用 WSGI 服务器加载本模块的 app 对象。
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from config import Settings
from routes.rest import rest
from routes.site import site
from services.aggregator import LiteratureService


def create_application(settings: Settings | None = None) -> Flask:
    """组装 Flask 应用。"""
    active = settings or Settings.load()

    application = Flask(__name__)
    application.config["SECRET_KEY"] = active.secret_key
    application.config["JSON_AS_ASCII"] = False
    try:
        application.json.ensure_ascii = False
    except AttributeError:
        pass

    application.extensions["settings"] = active
    application.extensions["literature_service"] = LiteratureService(active)

    application.register_blueprint(site)
    application.register_blueprint(rest)
    install_error_pages(application)
    return application


def install_error_pages(application: Flask) -> None:
    """接口路径返回 JSON，页面路径回到首页并给出提示。"""

    def wants_json() -> bool:
        return request.path.startswith("/api/")

    @application.errorhandler(404)
    def page_missing(_error):
        if wants_json():
            return jsonify({"error": "请求的接口不存在"}), 404
        return render_template("index.html", error="页面不存在"), 404

    @application.errorhandler(500)
    def server_fault(_error):
        if wants_json():
            return jsonify({"error": "服务器内部错误，请稍后重试"}), 500
        return render_template("index.html", error="服务器内部错误，请稍后重试"), 500

    @application.errorhandler(400)
    def bad_arguments(_error):
        if wants_json():
            return jsonify({"error": "请求参数错误"}), 400
        return render_template("index.html", error="请求参数错误"), 400


app = create_application()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=app.extensions["settings"].debug,
    )
