"""工具 1：课件检索。

这是整个项目的"反幻觉"关键 —— 强制 Agent 先查学生自己的课件，
再基于原文作答，而不是凭模型记忆编造。

检索策略（按课件大小自适应）：
- 课件文字较少（≤ small_courseware_max_chars）：直接返回全文，让模型能回答课件内的任何问题；
- 课件文字较多：按小节检索相关段落，并带出命中段落前后相邻的段落，扩大上下文；
- 完全未命中：返回“未找到”，并附上当前课件已覆盖的小节，便于模型如实说明边界。

检索按 user_id 隔离：ToolBox 构造时绑定当前用户，只能查到本人的课件。
"""

from __future__ import annotations

import re

from app.config import get_settings
from app.parsers.sections import TextParagraph
from app.store.memory import CoursewareDoc, SearchHit, store
from app.tools.base import Tool

DEFAULT_SEARCH_TOP_K = 5
MAX_SEARCH_TOP_K = 10
MAX_OUTLINE_SECTIONS = 20
# 整份课件总览：每小节最多带出几段、每段最多展示多少字
OVERVIEW_MAX_PARAGRAPHS_PER_SECTION = 2
OVERVIEW_PARAGRAPH_CHARS = 260

# “梳理/总结整份课件的重点”这类问题没有点名知识点，按概览处理
_SUMMARY_INTENT_RE = re.compile(
    r"重点|要点|梳理|总结|概括|归纳|提纲|大纲|框架|脉络|概览|摘要|速记|思维导图"
    r"|讲了什么|讲了哪些|讲什么|哪些章节|章节结构|主要内容|核心内容|全部内容"
    r"|整份|全文|知识框架|知识结构|主要知识点|全部知识点|核心知识点"
)
# 更宽泛的“整份课件型”请求：出题/计划这类问题同样需要整份内容作为上下文
_GENERIC_LEARNING_REQUEST_RE = re.compile(
    r"重点|要点|梳理|总结|概括|归纳|提纲|大纲|框架|脉络|概览|摘要|速记|思维导图"
    r"|讲了什么|讲了哪些|讲什么|章节|小节|主要内容|核心内容|全部内容|整份|全文"
    r"|知识点|知识框架|知识结构|出题|练习题|习题|练习|题目|道题|复习计划|备考计划"
    r"|学习计划|考前|预习"
)


def is_summary_request(text: str) -> bool:
    """学生是否在要“整份课件的重点/总结/提纲”，而不是某个具体知识点。"""
    return bool(_SUMMARY_INTENT_RE.search(text or ""))


def is_generic_learning_request(text: str) -> bool:
    """没有点名知识点、但需要基于整份课件作答的请求（重点、出题、计划等）。"""
    return bool(_GENERIC_LEARNING_REQUEST_RE.search(text or ""))


_SEARCH_DESCRIPTION = (
    "在学生上传的课件原文中检索知识点。课件文字较少时会返回全文，"
    "文字较多时返回相关小节段落；学生要梳理整份课件的重点、章节或出题时，"
    "会返回整份课件的结构总览和各小节代表段落；未命中时会列出课件已覆盖的小节。"
    "涉及课程内容时必须先调用本工具取得课件依据；课件未覆盖时，可按问题类型使用"
    "通用知识补充并明确标注来源，但禁止把通用知识冒充课件原文。"
)
_SEARCH_PARAMETERS = {
    "type": "object",
    "properties": {
        "keyword": {
            "type": "string",
            "description": "检索关键词或整句疑问，例如「极限」「洛必达法则的适用条件」",
        },
        "courseware_id": {
            "type": "integer",
            "description": "只在某一份课件里检索；不传表示在该用户全部课件中检索",
        },
        "top_k": {
            "type": "integer",
            "description": "返回最多几个段落，默认 5；短课件会直接返回全文",
            "default": DEFAULT_SEARCH_TOP_K,
        },
    },
    "required": ["keyword"],
}


def _sections_of(doc: CoursewareDoc) -> list[str]:
    """按出现顺序取去重后的小节标题，用于未命中时告诉模型课件覆盖了什么。"""
    sections: list[str] = []
    seen: set[str] = set()
    for block in store.paragraphs_of(doc):
        section = (block.section or "").strip()
        if section and section not in seen:
            seen.add(section)
            sections.append(section)
    return sections


def _full_text_blocks(docs: list[CoursewareDoc], budget: int) -> list[str]:
    """把课件全文格式化成带出处、带小节号的段落块，并限制总字数。"""
    blocks: list[str] = []
    used = 0
    index = 0

    for doc in docs:
        sections = _sections_of(doc)
        if sections:
            outline = (
                f"《{doc.title}》· 课件 {doc.id} · 小节目录："
                + "、".join(sections[:MAX_OUTLINE_SECTIONS])
            )
            if used + len(outline) <= budget:
                blocks.append(outline)
                used += len(outline)

        for block in store.paragraphs_of(doc):
            content = (block.content or "").strip()
            if not content:
                continue
            remaining = budget - used
            if remaining <= 0:
                break
            body = content[:remaining]
            if len(body) < len(content):
                body += "…"
            section = f" · 小节：{block.section}" if block.section else ""
            index += 1
            text = f"【{index}】《{doc.title}》· 课件 {doc.id}{section}\n{body}"
            blocks.append(text)
            used += len(text)

    return blocks


def _format_full_text(
    docs: list[CoursewareDoc],
    *,
    header: str,
    budget: int,
) -> str:
    blocks = _full_text_blocks(docs, budget)
    if not blocks:
        return header
    return header + "\n\n" + "\n\n".join(blocks)


def _format_overview(docs: list[CoursewareDoc], *, budget: int) -> str:
    """大课件的整份总览：结构目录 + 每个小节最先出现的代表段落。

    “帮我梳理这份课件的重点”这类问题没有具体关键词，直接做关键词匹配必然
    落空；改为按小节给出可溯源的原文摘要，模型据此整理，规则引擎也能照着回答。
    """
    blocks: list[str] = []
    used = 0
    index = 0

    for doc in docs:
        sections = _sections_of(doc)
        outline = (
            f"《{doc.title}》· 课件 {doc.id} · 小节目录："
            + ("、".join(sections[:MAX_OUTLINE_SECTIONS]) if sections else "（未识别出小节标题）")
        )
        if used + len(outline) <= budget:
            blocks.append(outline)
            used += len(outline)

        per_section: dict[str, int] = {}
        for block in store.paragraphs_of(doc):
            content = (block.content or "").strip()
            if not content:
                continue
            key = block.section or ""
            if per_section.get(key, 0) >= OVERVIEW_MAX_PARAGRAPHS_PER_SECTION:
                continue
            if used >= budget:
                break

            body = content
            if len(body) > OVERVIEW_PARAGRAPH_CHARS:
                body = body[:OVERVIEW_PARAGRAPH_CHARS].rstrip() + "…"
            if len(body) > budget - used:
                body = body[: max(0, budget - used - 1)].rstrip() + "…"
            where = f" · 小节：{block.section}" if block.section else ""
            text = f"【{index + 1}】《{doc.title}》· 课件 {doc.id}{where}\n{body}"
            if used + len(text) > budget:
                break

            index += 1
            per_section[key] = per_section.get(key, 0) + 1
            blocks.append(text)
            used += len(text)

    if not blocks:
        return ""
    header = (
        "找到以下课件原文（回答时请引用这里的依据）。"
        "这份课件内容较多，以下按小节给出结构总览和各小节代表段落，请据此梳理重点："
    )
    return header + "\n\n" + "\n\n".join(blocks)


def _format_hits_with_context(
    hits: list[SearchHit],
    docs: list[CoursewareDoc],
    *,
    budget: int,
) -> str:
    """大课件：命中段落 + 同一小节内前后相邻段落，去重并控制总篇幅。"""
    docs_by_id = {doc.id: doc for doc in docs}
    blocks: list[str] = []
    seen: set[tuple[int, int]] = set()
    used = 0
    index = 0

    for hit in hits:
        doc = docs_by_id.get(hit.courseware_id)
        if doc is None:
            continue
        paragraphs = store.paragraphs_of(doc)
        position = next(
            (
                i
                for i, block in enumerate(paragraphs)
                if block.seq == hit.seq and (block.content or "").strip() == hit.paragraph
            ),
            None,
        )
        if position is None:
            position = next(
                (
                    i
                    for i, block in enumerate(paragraphs)
                    if (block.content or "").strip() == hit.paragraph
                ),
                None,
            )

        if position is None:
            candidates = [
                TextParagraph(
                    seq=hit.seq or 1,
                    section=hit.section,
                    content=hit.paragraph,
                )
            ]
        else:
            # 前后各带一段，且不跨到其他小节，避免把无关章节塞进上下文
            low = max(0, position - 1)
            high = min(len(paragraphs), position + 2)
            candidates = [
                block
                for block in paragraphs[low:high]
                if (block.section or None) == (hit.section or None)
            ]
            if not candidates:
                candidates = [paragraphs[position]]

        for block in candidates:
            content = (block.content or "").strip()
            if not content:
                continue
            key = (doc.id, block.seq)
            if key in seen:
                continue
            seen.add(key)
            remaining = budget - used
            if remaining <= 0:
                break
            body = content[:remaining]
            if len(body) < len(content):
                body += "…"
            where = f" · 小节：{block.section}" if block.section else ""
            index += 1
            text = f"【{index}】《{doc.title}》· 课件 {doc.id}{where}\n{body}"
            blocks.append(text)
            used += len(text)

    if not blocks:
        return ""
    return "找到以下课件原文（回答时请引用这里的依据）：\n\n" + "\n\n".join(blocks)


def _coverage_outline(docs: list[CoursewareDoc]) -> str:
    lines: list[str] = []
    for doc in docs:
        sections = _sections_of(doc)
        if sections:
            lines.append(
                f"《{doc.title}》· 课件 {doc.id}："
                + "、".join(sections[:MAX_OUTLINE_SECTIONS])
            )
        else:
            lines.append(f"《{doc.title}》· 课件 {doc.id}（未识别出小节标题）")
    return "\n".join(lines)


def _search_courseware(
    keyword: str,
    courseware_id: int | None,
    top_k: int,
    user_id: int | None,
) -> str:
    keyword = (keyword or "").strip()
    if not keyword:
        return "检索关键词为空，请提供一个具体的知识点名称。"

    try:
        limit = max(1, min(int(top_k or DEFAULT_SEARCH_TOP_K), MAX_SEARCH_TOP_K))
    except (TypeError, ValueError):
        limit = DEFAULT_SEARCH_TOP_K

    settings = get_settings()
    budget = max(1000, int(settings.search_max_context_chars))
    small_limit = max(1, int(settings.small_courseware_max_chars))

    docs = store.get_documents(courseware_id=courseware_id, user_id=user_id)
    if not docs:
        return (
            f"未在课件中找到与「{keyword}」相关的内容。"
            "该学生尚未上传可检索的课件，请先上传对应课件并等待解析完成。"
        )

    total_chars = sum(len((doc.text or "").strip()) for doc in docs)
    hits = store.search(
        keyword,
        courseware_id=courseware_id,
        top_k=limit,
        user_id=user_id,
    )

    # 小课件：不管关键词是否直接命中，都把全文（或带未命中提示的全文）交给模型
    if total_chars <= small_limit:
        # “梳理重点/出题/排计划”这类整份请求不靠关键词命中，不能标成未命中，
        # 否则规则引擎会把它当成“课件没有这部分内容”直接拒答。
        whole_course_request = is_generic_learning_request(keyword)
        if hits or whole_course_request:
            header = (
                "找到以下课件原文（回答时请引用这里的依据）。"
                "该课件内容较少，以下提供全文，请充分利用全文回答："
            )
        else:
            header = (
                f"未在课件中找到与「{keyword}」直接匹配的内容。"
                "该课件内容较少，以下提供全文供核对；回答时仍只能依据课件原文，"
                "未覆盖的内容要明确说明，禁止编造："
            )
        return _format_full_text(docs, header=header, budget=budget)

    # 大课件：按小节检索相关段落，并带出前后相邻段落
    if hits:
        formatted = _format_hits_with_context(hits, docs, budget=budget)
        if formatted:
            return formatted

    # 没有任何关键词命中，但学生要的是整份课件的重点/总结/出题/复习计划：
    # 返回结构总览与各小节代表段落，而不是“课件未覆盖”。
    if is_generic_learning_request(keyword):
        overview = _format_overview(docs, budget=budget)
        if overview:
            return overview

    outline = _coverage_outline(docs)
    return (
        f"未在课件中找到与「{keyword}」相关的内容。\n\n"
        f"当前课件已覆盖的小节：\n{outline}\n\n"
        "可能是课件未覆盖该知识点，或关键词不匹配。"
        "请换一个关键词再检索；仍查不到就如实说明课件未覆盖，并建议补充对应章节。"
    )


def make_search_tool(user_id: int | None = None) -> Tool:
    """构造绑定用户上下文的课件检索工具；ToolBox 传入当前用户以隔离数据。"""

    def run(
        keyword: str,
        courseware_id: int | None = None,
        top_k: int = DEFAULT_SEARCH_TOP_K,
    ) -> str:
        return _search_courseware(keyword, courseware_id, top_k, user_id)

    return Tool(
        name="课件检索",
        description=_SEARCH_DESCRIPTION,
        parameters=_SEARCH_PARAMETERS,
        func=run,
    )


# 不限用户的全局版（调试 / 单测用），ToolBox 里用的是按用户绑定的版本
SEARCH_COURSEWARE = make_search_tool()
