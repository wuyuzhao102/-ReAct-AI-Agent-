"""工具 2：习题生成（规则版）。

为什么不做"挖空填空"：
    没有中文分词器的前提下，按 n-gram 挑出来的词会横跨词边界
    （例如把「两个重要极限」挖成「两____限」），题面直接变成错误文本。
    所以规则版改为**按课件小节出简答题**：题目问"这一节讲了什么"，
    参考答案就是课件原文 —— 不改编原文，也就不会出错的题。

接入大模型后，仍保留这个规则版作为兜底（断网/没配 Key 时也能出题）。
"""

from __future__ import annotations

import re

from app.parsers.sections import split_sections
from app.tools.base import tool

# 检索工具返回的"包装行"，出题时要剔除
_WRAPPER_LINE = re.compile(r"^(【\d+】|找到以下课件原文|回答时请引用)")
_TITLE_LINE = re.compile(r"^《.*》")

DIFFICULTY_LABEL = {"easy": "基础", "medium": "中等", "hard": "较难"}
_ANSWER_MAX = 160


def _strip_retrieval_wrapper(context: str) -> str:
    """去掉检索结果里的编号、书名号标题和提示语，只留课件正文。"""
    kept: list[str] = []
    for line in context.split("\n"):
        stripped = line.strip()
        if not stripped:
            kept.append("")
            continue
        if _WRAPPER_LINE.match(stripped) or _TITLE_LINE.match(stripped) or stripped.startswith("#"):
            continue
        kept.append(stripped)
    return "\n".join(kept)


@tool(
    name="习题生成",
    description=(
        "基于最近一次课件检索结果生成配套练习题与参考答案。"
        "调用前应先用课件检索工具拿到可信的课件内容；context 留空即可，由系统自动填入。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "context": {
                "type": "string",
                "description": "课件原文；留空时自动使用最近一次「课件检索」结果，请勿重复复制长文本",
            },
            "count": {"type": "integer", "description": "出题数量，默认 3", "default": 3},
            "difficulty": {
                "type": "string",
                "enum": ["easy", "medium", "hard"],
                "description": "难度，默认 medium",
                "default": "medium",
            },
        },
        "required": [],
    },
)
def generate_exercises(context: str = "", count: int = 3, difficulty: str = "medium") -> str:
    context = _strip_retrieval_wrapper(context or "").strip()
    if not context:
        return "没有提供课件原文，无法出题。请先调用课件检索工具取得内容。"

    try:
        count = max(1, min(int(count), 10))
    except (TypeError, ValueError):
        count = 3
    level = DIFFICULTY_LABEL.get(str(difficulty), "中等")

    sections = split_sections(context)
    if not sections:
        return "课件原文内容过短或缺少小节标题，暂无法生成题目。"

    lines = [f"## 练习题（{level} · 共 {count} 题）", ""]
    for i in range(count):
        title, body = sections[i % len(sections)]
        answer = body if len(body) <= _ANSWER_MAX else body[:_ANSWER_MAX] + "…"
        lines += [
            f"**第 {i + 1} 题（简答）** 课件的「{title}」这一节讲了什么？请结合课件原文说明。",
            "",
            f"> 参考答案：{answer}",
            "",
        ]

    lines.append("> 📌 当前为**规则版出题**（不依赖大模型）；接入后在此补充计算题、变式题与详细解析。")
    return "\n".join(lines)


GENERATE_EXERCISES = generate_exercises
