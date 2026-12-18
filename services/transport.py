# -*- coding: utf-8 -*-
"""HTTP 请求层。

把超时、重试、状态码判断集中在一个地方，数据源模块只关心 JSON 内容。
错误用异常类型区分，方便上层给出不同的提示语。
"""

from __future__ import annotations

import time
from typing import Any

import requests


class UpstreamError(Exception):
    """外部服务调用失败的基类。"""


class UpstreamTimeout(UpstreamError):
    """连接或读取超时。"""


class UpstreamUnavailable(UpstreamError):
    """网络不可达、DNS 失败等。"""


class UpstreamStatus(UpstreamError):
    """对方返回了 4xx/5xx。"""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__("上游返回状态码 %d" % status_code)


class UpstreamFormat(UpstreamError):
    """响应不是预期的 JSON。"""


class JsonTransport:
    """带重试的简单 HTTP 客户端。"""

    def __init__(self, timeout: int, retries: int, agent: str) -> None:
        self._timeout = timeout
        self._retries = max(int(retries), 0)
        self._agent = agent
        self._session = requests.Session()

    def get_json(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        response = self._get(url, params=params, headers=headers)
        try:
            return response.json()
        except ValueError as exc:
            raise UpstreamFormat("响应内容不是合法 JSON") from exc

    def get_text(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> str:
        return self._get(url, params=params, headers=headers).text

    def _get(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        merged = {"User-Agent": self._agent, "Accept": "application/json"}
        if headers:
            merged.update(headers)

        last_error: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                response = self._session.get(
                    url,
                    params=params,
                    headers=merged,
                    timeout=self._timeout,
                    allow_redirects=True,
                )
            except requests.Timeout as exc:
                last_error = UpstreamTimeout("请求超时")
            except requests.ConnectionError as exc:
                last_error = UpstreamUnavailable("网络连接失败")
            except requests.RequestException as exc:
                raise UpstreamUnavailable(str(exc)) from exc
            else:
                # 5xx 视为对方临时故障，重试几次再报错
                if response.status_code >= 500 and attempt < self._retries:
                    time.sleep(0.4 * (attempt + 1))
                    continue
                if response.status_code >= 400:
                    raise UpstreamStatus(response.status_code)
                return response

            if attempt < self._retries:
                time.sleep(0.4 * (attempt + 1))

        raise last_error or UpstreamUnavailable("请求失败")
