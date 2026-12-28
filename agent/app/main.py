"""FastAPI 入口。

启动（在 agent/ 目录下）：
    .venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --port 8000

接口文档（全部中文）：http://localhost:8000/docs

    GET  /              服务信息
    GET  /health        健康检查
    GET  /agent/tools   当前可用工具清单（调试用）
    POST /agent/chat    ReAct 对话
    POST /agent/parse   课件解析（PDF / Word 文本提取并写入检索索引）
    DELETE /agent/courseware/{id}  移除课件索引（课件删除后调用）
"""

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query
from fastapi.openapi.utils import get_openapi

from app.answer_sources import ANSWER_MODE_HYBRID
from app.config import get_settings
from app.parsers.pipeline import parse_and_index
from app.react.agent import ReActAgent
from app.react.llm_reasoner import LLMReasoner
from app.react.reasoner import RuleBasedReasoner
from app.schemas import (
    ArchiveDraft,
    ChatRequest,
    ChatResponse,
    HistoryMessage,
    ParseParagraph,
    ParseRequest,
    ParseResponse,
    RemoveCoursewareResponse,
)
from app.store.backend_sync import ensure_user_index_loaded
from app.store.memory import boot_demo_data, store
from app.tools.box import ToolBox

settings = get_settings()

# ---- 接口文档里显示的标签（中文）----
标签 = [
    {"name": "基础信息", "description": "服务信息与健康检查"},
    {"name": "智能体", "description": "工具清单、ReAct 对话与课件解析"},
]

# ---- 数据模型在文档里的中文名 ----
模型中文名 = {
    "ChatRequest": "对话请求",
    "ChatResponse": "对话响应",
    "ArchiveDraft": "归档草稿",
    "HistoryMessage": "历史消息",
    "TraceStep": "思考轨迹",
    "ParseRequest": "解析请求",
    "ParseResponse": "解析响应",
    "ParseParagraph": "课件段落",
    "RemoveCoursewareResponse": "移除响应",
    "HTTPValidationError": "参数校验失败",
    "ValidationError": "字段校验失败",
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    # 开发期灌一份样例课件，方便前后端联调；接入真实上传后去掉
    if settings.app_env == "dev":
        boot_demo_data()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "基于 ReAct 的课程学习助手 · 智能体服务。\n\n"
        "工作方式：先检索学生上传的课件原文，再基于原文出题、排计划并归档，"
        "全过程对外输出思考轨迹（思考 → 行动 → 观察）。"
    ),
    lifespan=lifespan,
    openapi_tags=标签,
)


@app.get("/", tags=["基础信息"], summary="服务信息", description="返回服务名称与版本，用于快速确认服务已启动。")
def root() -> dict:
    return {
        "服务": "课程学习助手-智能体",
        "版本": settings.app_version,
        "接口文档": "/docs",
    }


@app.get("/health", tags=["基础信息"], summary="健康检查", description="返回服务状态与配置情况；只回报是否配置了密钥，不返回密钥本身。")
def health() -> dict:
    """健康检查。只回报是否配置了 Key，不返回 Key 本身。"""
    return {
        "状态": "正常",
        "运行环境": settings.app_env,
        "已配置大模型": settings.llm_configured,
        "模型名称": settings.llm_model,
        "最大思考轮次": settings.max_react_steps,
        "单次对话超时秒数": settings.agent_timeout_seconds,
        "决策方式": "大模型" if settings.llm_configured else "规则引擎",
    }


@app.get("/agent/tools", tags=["智能体"], summary="工具清单", description="列出智能体当前可调用的全部工具及其参数说明。")
def list_tools() -> dict:
    """列出当前可用工具（前端调试、答辩演示都能用）。"""
    box = ToolBox(user_id=0, session_id="inspect")
    return {
        "工具数量": len(box.names),
        "工具列表": [
            {
                "名称": tool.name,
                "说明": tool.description,
                "参数": tool.parameters,
            }
            for tool in box.registry.all()
        ],
    }


def _build_reasoner(
    history: list[HistoryMessage] | None = None,
    answer_mode: str = ANSWER_MODE_HYBRID,
):
    """配置了 API Key 就用大模型决策器（失败/超时自动降级规则引擎）；没配则直接用规则引擎。"""
    if settings.llm_configured:
        return LLMReasoner(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            history=history,
            answer_mode=answer_mode,
            fallback=RuleBasedReasoner(answer_mode=answer_mode),
        )
    return RuleBasedReasoner(answer_mode=answer_mode)


@app.post("/agent/chat", response_model=ChatResponse, tags=["智能体"], summary="发起对话", description="执行一次完整的 ReAct 循环：检索课件 → 生成练习 →（有考试日期则）排计划 → 归档，并返回思考轨迹。")
def chat(request: ChatRequest) -> ChatResponse:
    """ReAct 对话。

    配置了大模型 API Key 时由 LLMReasoner 决策；未配置、或调用失败/超时时，
    自动降级为规则引擎。两条路径共用同一个循环与四个工具。
    """
    # 进程重启后内存索引为空：首次对话时先从 Java 业务层恢复该用户的已解析段落。
    ensure_user_index_loaded(request.user_id)
    toolbox = ToolBox(
        user_id=request.user_id,
        session_id=request.session_id,
        courseware_id=request.courseware_id,
    )
    agent = ReActAgent(
        toolbox=toolbox,
        reasoner=_build_reasoner(request.history, request.answer_mode),
        max_steps=settings.max_react_steps,
        timeout_seconds=settings.agent_timeout_seconds,
    )
    return agent.run(request.question)


@app.post("/agent/parse", response_model=ParseResponse, tags=["智能体"], summary="解析课件", description="提取 PDF / Word 课件的文字、清洗并写入检索索引；失败时返回可读原因。")
def parse_courseware(request: ParseRequest) -> ParseResponse:
    """解析课件并写入该用户的检索索引。

    该接口由 Java 业务层在上传课件后异步调用；解析失败也返回 200，
    通过 parseStatus=2 与 parseMessage 说明原因，便于业务层回写状态。
    """
    outcome = parse_and_index(
        courseware_id=request.courseware_id,
        file_path=request.file_path,
        file_name=request.file_name,
        user_id=request.user_id,
        upload_root=settings.upload_root,
    )
    if outcome.ok:
        return ParseResponse(
            courseware_id=request.courseware_id,
            parse_status=1,
            parse_message=None,
            char_count=outcome.char_count,
            indexed=True,
            finished=True,
            sections=outcome.sections,
            paragraphs=[
                ParseParagraph(seq=item.seq, section=item.section, content=item.content)
                for item in outcome.paragraphs
            ],
        )
    return ParseResponse(
        courseware_id=request.courseware_id,
        parse_status=2,
        parse_message=outcome.message or "课件解析失败，请稍后重试",
        char_count=0,
        indexed=False,
        finished=True,
    )


@app.delete("/agent/courseware/{courseware_id}", response_model=RemoveCoursewareResponse, tags=["智能体"], summary="移除课件索引", description="课件被删除后通知智能体移除其文本索引，确保后续检索不再命中。")
def remove_courseware(
    courseware_id: int,
    user_id: int = Query(alias="userId", gt=0, description="课件所属用户编号"),
) -> RemoveCoursewareResponse:
    """课件被逻辑删除后，从内存索引里移除（仅允许移除本人的课件）。"""
    removed = store.remove_courseware(courseware_id, user_id=user_id)
    return RemoveCoursewareResponse(
        courseware_id=courseware_id, removed=removed, finished=True
    )


def 生成中文接口文档() -> dict:
    """把自动生成的 OpenAPI 里的模型名替换成中文，让 /docs 页面全中文显示。"""
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=标签,
    )

    # 先把所有 $ref 指向改成新名字，再改 components 里的键
    text = json.dumps(schema, ensure_ascii=False)
    for old, new in 模型中文名.items():
        text = text.replace(f"#/components/schemas/{old}", f"#/components/schemas/{new}")
    schema = json.loads(text)

    components = schema.get("components", {}).get("schemas", {})
    for old, new in 模型中文名.items():
        if old in components:
            components[new] = components.pop(old)
            components[new]["title"] = new

    app.openapi_schema = schema
    return schema


app.openapi = 生成中文接口文档


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
