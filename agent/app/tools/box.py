"""把四个工具按「谁在问」组装成一套可用的工具箱。

为什么需要 ToolBox：
    四个工具里有需要用户上下文的（归档笔记要写进"你的"档案），
    这类信息绝不能交给大模型决定，所以在构造时绑定死。
    归档工具只收集待保存草稿，由 Java 业务层统一写入数据库。
"""

from __future__ import annotations

from app.schemas import ArchiveDraft
from app.tools.archive import make_archive_tool
from app.tools.base import ToolRegistry
from app.tools.courseware import make_search_tool
from app.tools.exercise import GENERATE_EXERCISES
from app.tools.plan import GENERATE_STUDY_PLAN


class ToolBox:
    def __init__(
        self,
        user_id: int,
        session_id: str,
        courseware_id: int | None = None,
    ) -> None:
        self.user_id = user_id
        self.session_id = session_id
        self.courseware_id = courseware_id
        self.archive_draft: ArchiveDraft | None = None

        self.registry = ToolRegistry()
        self.registry.register(
            make_search_tool(user_id),
            GENERATE_EXERCISES,
            GENERATE_STUDY_PLAN,
            make_archive_tool(user_id, session_id, record_draft=self._record_archive),
        )

    def _record_archive(self, title: str, content: str) -> str:
        if self.archive_draft is not None:
            return "已提交过归档请求，本轮不再重复保存。"
        self.archive_draft = ArchiveDraft(title=title, content=content)
        return f"已提交归档请求：笔记《{title}》，等待业务层保存。"

    @property
    def names(self) -> list[str]:
        return self.registry.names()

    def describe(self) -> str:
        return self.registry.describe()
