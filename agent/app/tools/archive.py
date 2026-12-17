"""工具 4：笔记归档。

智能体只校验并提交归档草稿，**不直接写数据库、不生成假笔记编号**。
真实笔记由 Java 业务层作为唯一写入方落库，再把真实编号或失败原因写回 trace。
userId / sessionId 由 ToolBox 构造时绑定，不暴露给大模型。
"""

from __future__ import annotations

from collections.abc import Callable

from app.tools.base import Tool, tool


def make_archive_tool(
    user_id: int,
    session_id: str,
    record_draft: Callable[[str, str], str] | None = None,
) -> Tool:
    @tool(
        name="笔记归档",
        description="提交本次生成的复习提纲、练习题等资料到 Java 业务层归档；本工具不直接写入数据库。",
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "笔记标题，例如「高数极限复习提纲」"},
                "content": {"type": "string", "description": "要归档的 Markdown 内容"},
            },
            "required": ["title", "content"],
        },
    )
    def archive_note(title: str, content: str) -> str:
        title = (title or "").strip() or "未命名笔记"
        content = (content or "").strip()
        if not content:
            return "归档失败：内容为空，未提交业务层保存。"
        if record_draft is None:
            return "归档失败：当前会话没有业务层写入通道，笔记未保存。"

        return record_draft(title, content)

    return archive_note
