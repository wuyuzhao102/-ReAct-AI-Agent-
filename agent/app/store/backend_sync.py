"""从 Java 业务层恢复课件文本索引。

Java 侧把解析段落持久化在 t_courseware_text；Agent 进程重启后内存索引为空，
首次对话时通过业务层内部只读接口拉取该用户的已解析段落并替换本地索引。
"""

from __future__ import annotations

import logging
import threading

import httpx

from app.config import get_settings
from app.parsers.sections import TextParagraph
from app.store.memory import CoursewareDoc, store

logger = logging.getLogger(__name__)

_loaded_users: set[int] = set()
_lock = threading.Lock()


class BackendIndexError(RuntimeError):
    """业务层索引接口调用或数据格式异常。"""


def reset_backend_sync_state() -> None:
    """清空“已加载用户”缓存，供测试与手工重载使用。"""
    with _lock:
        _loaded_users.clear()


def _fetch_courseware_index(user_id: int) -> list[CoursewareDoc]:
    settings = get_settings()
    url = f"{settings.backend_base_url.rstrip('/')}/api/internal/agent/courseware-index"
    headers: dict[str, str] = {}
    token = (settings.internal_api_token or "").strip()
    if token:
        headers["X-Internal-Token"] = token

    try:
        # 业务层与智能体同机部署：绕过系统代理，避免本地回环请求被代理转发成 502。
        response = httpx.get(
            url,
            params={"userId": user_id},
            headers=headers,
            timeout=settings.backend_sync_timeout_seconds,
            trust_env=False,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # noqa: BLE001 网络、状态码与 JSON 错误统一转成可重试的失败
        raise BackendIndexError(f"业务层索引接口调用失败：{exc}") from exc

    if not isinstance(payload, dict) or payload.get("code") != 0:
        message = payload.get("message") if isinstance(payload, dict) else "响应格式错误"
        raise BackendIndexError(f"业务层索引接口返回失败：{message}")
    items = payload.get("data")
    if not isinstance(items, list):
        raise BackendIndexError("业务层索引接口返回的 data 不是列表")

    docs: list[CoursewareDoc] = []
    for item in items:
        if not isinstance(item, dict) or item.get("coursewareId") is None:
            continue
        courseware_id = int(item["coursewareId"])
        title = str(item.get("fileName") or f"课件 {courseware_id}")
        paragraphs: list[TextParagraph] = []
        for raw in item.get("paragraphs") or []:
            if not isinstance(raw, dict):
                continue
            content = str(raw.get("content") or "").strip()
            if not content:
                continue
            raw_seq = raw.get("seq")
            try:
                seq = int(raw_seq) if raw_seq is not None else len(paragraphs) + 1
            except (TypeError, ValueError):
                seq = len(paragraphs) + 1
            section = raw.get("section")
            section_text = str(section).strip() if section is not None else ""
            paragraphs.append(
                TextParagraph(
                    seq=max(1, seq),
                    section=section_text or None,
                    content=content,
                )
            )
        if not paragraphs:
            continue
        docs.append(
            CoursewareDoc(
                id=courseware_id,
                title=title,
                text="\n\n".join(paragraph.content for paragraph in paragraphs),
                user_id=user_id,
                paragraphs=paragraphs,
            )
        )
    return docs


def ensure_user_index_loaded(user_id: int) -> int:
    """首次为该用户拉取业务层索引；失败时保留内存数据并允许下次重试。"""
    if not isinstance(user_id, int) or user_id <= 0:
        return 0
    with _lock:
        if user_id in _loaded_users:
            return 0

    try:
        docs = _fetch_courseware_index(user_id)
    except BackendIndexError as exc:
        logger.warning("从业务层恢复课件索引失败，继续使用当前内存索引：%s", exc)
        return 0

    with _lock:
        store.replace_user_courseware(user_id, docs)
        _loaded_users.add(user_id)
    return len(docs)
