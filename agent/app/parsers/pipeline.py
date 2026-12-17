"""课件解析流程：解析上传文件 → 清洗文本 → 写入按用户隔离的检索索引。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.parsers.extractor import ParseError, extract_text
from app.store.memory import store


@dataclass
class ParseOutcome:
    ok: bool
    message: str | None = None
    char_count: int = 0
    indexed: bool = False


def resolve_upload_path(file_path: str, upload_root: str) -> Path:
    """把后端给出的课件路径解析成本地可读路径。

    - 绝对路径直接使用；
    - 相对路径相对 UPLOAD_ROOT 解析，并禁止跳出该目录（防路径穿越）。
    """
    raw = (file_path or "").strip()
    if not raw:
        raise ParseError("课件存储路径为空")
    path = Path(raw)
    if path.is_absolute():
        return path
    root = Path(upload_root).resolve()
    candidate = (root / path).resolve()
    if candidate == root or not candidate.is_relative_to(root):
        raise ParseError("课件路径不合法")
    return candidate


def parse_and_index(
    *,
    courseware_id: int,
    file_path: str,
    file_name: str = "",
    user_id: int,
    upload_root: str = "uploads",
) -> ParseOutcome:
    """解析课件并替换该课件在索引中的旧内容；任何失败都转成可读原因。"""
    try:
        path = resolve_upload_path(file_path, upload_root)
        if not path.is_file():
            raise ParseError("课件原文件不存在，可能上传未完成或已被清理")
        text = extract_text(path)
    except ParseError as exc:
        return ParseOutcome(ok=False, message=str(exc))
    except Exception:  # noqa: BLE001 未预期错误也要转成结果，不让接口 500
        return ParseOutcome(ok=False, message="课件解析失败，请稍后重试")

    title = (file_name or "").strip() or path.name
    store.add_courseware(courseware_id, title, text, user_id=user_id)
    return ParseOutcome(ok=True, char_count=len(text), indexed=True)
