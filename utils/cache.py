# -*- coding: utf-8 -*-
"""带过期时间的内存缓存。

查询外部接口比较慢，相同参数的请求在有效期内直接复用结果。
缓存按条数封顶，满了先清过期项，再按写入顺序淘汰最早的一条。
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any


class TTLCache:
    """线程安全的键值缓存。"""

    def __init__(self, ttl: int, capacity: int, enabled: bool = True) -> None:
        self._ttl = max(int(ttl), 1)
        self._capacity = max(int(capacity), 1)
        self._enabled = enabled
        self._store: "OrderedDict[str, tuple[float, Any]]" = OrderedDict()
        self._guard = threading.Lock()

    def read(self, key: str) -> Any | None:
        if not self._enabled:
            return None

        with self._guard:
            entry = self._store.get(key)
            if entry is None:
                return None

            expires_at, value = entry
            if time.monotonic() >= expires_at:
                self._store.pop(key, None)
                return None

            # 命中的条目移到末尾，淘汰时优先丢最久未使用的
            self._store.move_to_end(key)
            return value

    def write(self, key: str, value: Any) -> None:
        if not self._enabled:
            return

        with self._guard:
            if key in self._store:
                self._store.pop(key, None)
            elif len(self._store) >= self._capacity:
                self._drop_expired()
            while len(self._store) >= self._capacity:
                self._store.popitem(last=False)

            self._store[key] = (time.monotonic() + self._ttl, value)

    def invalidate(self, key: str) -> None:
        with self._guard:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._guard:
            self._store.clear()

    def _drop_expired(self) -> None:
        now = time.monotonic()
        stale = [k for k, (exp, _) in self._store.items() if now >= exp]
        for key in stale:
            self._store.pop(key, None)
