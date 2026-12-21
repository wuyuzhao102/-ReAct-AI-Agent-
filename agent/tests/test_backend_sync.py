"""从 Java 业务层恢复课件索引的测试。"""

from __future__ import annotations

import types

import httpx

from app.store import backend_sync
from app.store.memory import store


def _settings(base_url: str = "http://backend.test", token: str = "") -> types.SimpleNamespace:
    return types.SimpleNamespace(
        backend_base_url=base_url,
        internal_api_token=token,
        backend_sync_timeout_seconds=2.0,
    )


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


def test_ensure_user_index_loaded_replaces_owned_docs_and_preserves_others(monkeypatch):
    store.clear()
    backend_sync.reset_backend_sync_state()
    store.add_courseware(1, "旧演示课件", "旧文本", user_id=1)
    store.add_courseware(2, "别人的课件", "别人的文本", user_id=2)
    captured: dict = {}

    def fake_get(url, *, params, headers, timeout, trust_env):
        captured.update(url=url, params=params, headers=headers, timeout=timeout, trust_env=trust_env)
        return _FakeResponse(
            {
                "code": 0,
                "message": "ok",
                "data": [
                    {
                        "coursewareId": 10,
                        "userId": 1,
                        "fileName": "高数.pdf",
                        "paragraphs": [
                            {"seq": 1, "section": "第一章 极限", "content": "极限的定义"},
                            {"seq": 2, "section": "1.1 极限", "content": "两个重要极限"},
                        ],
                    }
                ],
            }
        )

    monkeypatch.setattr(backend_sync.httpx, "get", fake_get)
    monkeypatch.setattr(backend_sync, "get_settings", lambda: _settings(token="internal-secret"))

    loaded = backend_sync.ensure_user_index_loaded(1)

    assert loaded == 1
    assert captured["url"] == "http://backend.test/api/internal/agent/courseware-index"
    assert captured["params"] == {"userId": 1}
    assert captured["headers"] == {"X-Internal-Token": "internal-secret"}
    assert captured["trust_env"] is False
    own_docs = store.list_courseware(user_id=1)
    assert [doc.id for doc in own_docs] == [10]
    assert own_docs[0].title == "高数.pdf"
    assert [p.section for p in own_docs[0].paragraphs] == ["第一章 极限", "1.1 极限"]
    hits = store.search("极限", user_id=1)
    assert hits and hits[0].courseware_id == 10
    assert [doc.id for doc in store.list_courseware(user_id=2)] == [2]


def test_ensure_user_index_loaded_is_cached_per_user(monkeypatch):
    store.clear()
    backend_sync.reset_backend_sync_state()
    calls: list[int] = []

    def fake_get(url, *, params, headers, timeout, trust_env):
        calls.append(params["userId"])
        return _FakeResponse({"code": 0, "message": "ok", "data": []})

    monkeypatch.setattr(backend_sync.httpx, "get", fake_get)
    monkeypatch.setattr(backend_sync, "get_settings", lambda: _settings())

    assert backend_sync.ensure_user_index_loaded(3) == 0
    assert backend_sync.ensure_user_index_loaded(3) == 0
    assert calls == [3]


def test_backend_failure_keeps_memory_data_and_allows_retry(monkeypatch):
    store.clear()
    backend_sync.reset_backend_sync_state()
    store.add_courseware(1, "本地兜底课件", "极限的定义", user_id=1)
    attempts = {"n": 0}

    def failing_get(*args, **kwargs):
        attempts["n"] += 1
        raise httpx.ConnectError("backend down")

    monkeypatch.setattr(backend_sync.httpx, "get", failing_get)
    monkeypatch.setattr(backend_sync, "get_settings", lambda: _settings())

    assert backend_sync.ensure_user_index_loaded(1) == 0
    assert store.list_courseware(user_id=1)[0].id == 1
    assert backend_sync.ensure_user_index_loaded(1) == 0
    assert attempts["n"] == 2
