"""与 Java 业务层之间的数据契约。

字段命名同时兼容两种风格：
- Java 侧传 camelCase（userId / sessionId / coursewareId），对应 alias；
- Python 内部用 snake_case，便于阅读。

契约来源：docs/03-开发环境与接口约定.md · 3.4 Java ⇄ Python 的契约

关于"字段名保留英文"：JSON 字段名是 Vue / Spring Boot / FastAPI 三方共用的接口标识，
用英文可以避免跨语言的序列化与编码差异；而**展示给学生的文字一律用中文**
（模型标题 title、字段说明 description 都是中文，会直接显示在 /docs 接口文档里）。
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.answer_sources import SOURCE_UNKNOWN


class TraceStep(BaseModel):
    """ReAct 循环的一步：思考 → 行动 → 观察。

    这是本项目的亮点字段：前端可以把整个过程展开给学生看，
    体现"可解释的智能体"。
    """

    model_config = ConfigDict(title="思考轨迹", populate_by_name=True)

    step: int = Field(description="第几轮思考，从 1 开始")
    thought: str = Field(default="", description="思考：模型这一轮在想什么")
    action: str | None = Field(default=None, description="行动：调用了哪个工具")
    observation: str | None = Field(default=None, description="观察：工具返回了什么")
    source_type: str | None = Field(
        default=None,
        alias="sourceType",
        description="仅最终步骤标注：本条回答的来源类型（courseware / courseware_plus_general / general_knowledge / none）",
    )


class HistoryMessage(BaseModel):
    """会话历史中的一条消息（由 Java 层按 userId + sessionId 查好后传入）。"""

    model_config = ConfigDict(title="历史消息")

    role: str = Field(max_length=16, description="消息角色：user 或 assistant")
    content: str = Field(default="", description="消息正文（Markdown 文本）")


class ChatRequest(BaseModel):
    """学生的一轮提问。"""

    model_config = ConfigDict(populate_by_name=True, title="对话请求")

    user_id: int = Field(alias="userId", description="用户编号，用于隔离数据")
    session_id: str = Field(alias="sessionId", description="会话编号，用于串联多轮对话")
    courseware_id: int | None = Field(
        default=None, alias="coursewareId", description="指定课件编号；为空表示在该用户全部课件中检索"
    )
    question: str = Field(min_length=1, description="学生的自然语言问题")
    answer_mode: Literal["courseware", "hybrid"] = Field(
        default="hybrid",
        alias="answerMode",
        description="回答模式：courseware=仅依据课件原文；hybrid=课件优先，未覆盖时允许大模型补充知识并标注来源",
    )
    history: list[HistoryMessage] = Field(
        default_factory=list,
        description="当前会话最近的历史消息；由 Java 层按 userId + sessionId 查询后传入，为空则不带历史",
    )


class ArchiveDraft(BaseModel):
    """待 Java 业务层落库的归档草稿；智能体只提交草稿，不持有真实笔记编号。"""

    model_config = ConfigDict(title="归档草稿")

    title: str = Field(default="未命名笔记", description="笔记标题")
    content: str = Field(default="", description="要归档的 Markdown 正文")


class ChatResponse(BaseModel):
    """智能体的回复。answer 为 Markdown 文本，前端负责渲染富文本与公式。"""

    model_config = ConfigDict(title="对话响应", populate_by_name=True)

    answer: str = Field(description="Markdown 格式的回答")
    trace: list[TraceStep] = Field(default_factory=list, description="ReAct 思考轨迹")
    finished: bool = Field(default=True, description="本轮任务是否已完成")
    archive: ArchiveDraft | None = Field(
        default=None,
        description="待 Java 业务层保存的归档草稿；真实编号或失败原因由业务层回填到 trace",
    )
    answer_source: str = Field(
        default=SOURCE_UNKNOWN,
        alias="answerSource",
        description="回答来源类型：courseware（仅课件）/ courseware_plus_general（课件+通用知识补充）/ general_knowledge（通用知识补充）/ none（仅说明课件未覆盖）/ unknown（未判定）",
    )


class ParseRequest(BaseModel):
    """Java 业务层发起的课件解析请求。"""

    model_config = ConfigDict(populate_by_name=True, title="解析请求")

    courseware_id: int = Field(alias="coursewareId", gt=0, description="课件编号，对应 t_courseware.id")
    user_id: int = Field(alias="userId", gt=0, description="课件所属用户编号，用于检索隔离")
    file_path: str = Field(
        alias="filePath",
        min_length=1,
        description="课件文件路径；相对路径以 UPLOAD_ROOT 为基准",
    )
    file_name: str = Field(
        default="", alias="fileName", description="原始文件名，用于展示与识别格式"
    )


class ParseParagraph(BaseModel):
    """解析出的一个段落，对应 t_courseware_text 的一行。"""

    model_config = ConfigDict(title="课件段落")

    seq: int = Field(ge=1, description="段落序号，从 1 开始")
    section: str | None = Field(default=None, description="所属小节标题，可为空")
    content: str = Field(description="清洗后的段落正文")


class ParseResponse(BaseModel):
    """课件解析结果；parseStatus：1 已完成 / 2 解析失败。"""

    model_config = ConfigDict(populate_by_name=True, title="解析响应")

    courseware_id: int = Field(alias="coursewareId", description="课件编号")
    parse_status: int = Field(alias="parseStatus", description="解析状态：1 已完成 / 2 解析失败")
    parse_message: str | None = Field(
        default=None, alias="parseMessage", description="失败原因（成功时为空）"
    )
    char_count: int = Field(default=0, alias="charCount", description="清洗后的正文字数")
    indexed: bool = Field(default=False, description="是否已写入检索索引")
    finished: bool = Field(default=True, description="本次解析是否结束")
    sections: list[str] = Field(
        default_factory=list, description="课件小节标题，按出现顺序去重"
    )
    paragraphs: list[ParseParagraph] = Field(
        default_factory=list, description="按小节切分的段落，便于业务层写入课件文本表与知识点"
    )


class RemoveCoursewareResponse(BaseModel):
    """移除课件索引的结果。"""

    model_config = ConfigDict(populate_by_name=True, title="移除响应")

    courseware_id: int = Field(alias="coursewareId", description="课件编号")
    removed: bool = Field(description="是否从索引中移除了该课件（不存在或不属于本人时为空操作）")
    finished: bool = Field(default=True, description="本次操作是否结束")
