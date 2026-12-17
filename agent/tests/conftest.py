"""测试公共设置：默认阻断对 Java 业务层的真实索引请求。"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _isolate_backend_sync(monkeypatch):
    import app.main as main
    from app.store import backend_sync

    monkeypatch.setattr(main, "ensure_user_index_loaded", lambda user_id: 0)
    backend_sync.reset_backend_sync_state()
    yield
    backend_sync.reset_backend_sync_state()
