"""工具 2：习题生成（规则版）。

为什么不做"挖空填空"：
    没有中文分词器的前提下，按 n-gram 挑出来的词会横跨词边界
    （例如把「两个重要极限」挖成「两____限」），题面直接变成错误文本。
    所以规则版改为**按课件小节出简答题**：题目问"这一节讲了什么"，
    参考答案就是课件原文 —— 不改编原文，也就不会出错的题。

每次出题会轮换小节与问法：同一份课件连续出题时，不会反复出现完全相同的题目；
一轮内优先选取不同小节，小节不够时用不同问法区分，避免三道题一模一样。
接入大模型后，仍保留这个规则版作为兜底（断网/没配 Key 时也能出题）。
"""

from __future__ import annotations

import hashlib
import re
import threading

from app.parsers.sections import split_sections
from app.tools.base import tool

# 检索工具返回的"包装行"，出题时要剔除
_WRAPPER_LINE = re.compile(r"^(【\d+】|找到以下课件原文|回答时请引用)")
_TITLE_LINE = re.compile(r"^《.*》")
# 检索结果的段落块首行：【编号】《课件名》· 课件 N[ · 小节：xxx]
_RESULT_BLOCK_HEAD = re.compile(
    r"^【\d+】《(?P<title>.+?)》· 课件 \d+(?: · 小节：(?P<section>.+))?$"
)

_EXERCISE_REQUEST_RE = re.compile(
    r"练习题|习题|出题|题目|练习|(?:出|来|做|要|生成)\s*(?:[0-9]{1,2}|[一二两三四五六七八九十]{1,2}|几)\s*道"
)
_COUNT_RE = re.compile(
    r"(?:出|来|做|要|生成)\s*([0-9]{1,2}|[一二两三四五六七八九十]{1,2}|几)\s*道"
)
_CN_NUMBERS = {
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
    "几": 3,
}

DIFFICULTY_LABEL = {"easy": "基础", "medium": "中等", "hard": "较难"}
_ANSWER_MAX = 160

QUESTION_TEMPLATES = (
    "请简述{topic}讲了什么，并结合原文说明。",
    "{topic}强调了哪些关键结论？请分点说明。",
    "用自己的话解释{topic}的主要概念与结论。",
    "请根据课件原文，概括{topic}的核心要点。",
)
_DEFAULT_TOPIC = "课件中的这段内容"

# 同一个课件（context）连续出题时的轮换位置，确保每次都换小节/问法
_ROTATION_LOCK = threading.Lock()
_ROTATION_OFFSETS: dict[str, int] = {}
_MAX_ROTATION_KEYS = 256


def is_exercise_request(question: str) -> bool:
    """学生是否在要一组练习题（而不是普通知识问答）。"""
    return bool(_EXERCISE_REQUEST_RE.search(question or ""))


def parse_exercise_count(question: str, default: int = 3) -> int:
    """从“出 5 道题 / 出三道题”里提取题量，限制在 1~10，缺省用 default。"""
    match = _COUNT_RE.search(question or "")
    if not match:
        return max(1, min(int(default), 10))
    raw = match.group(1)
    if raw.isdigit():
        value = int(raw)
    elif raw == "十":
        value = 10
    elif len(raw) == 1:
        value = _CN_NUMBERS.get(raw, default)
    elif raw.startswith("十"):
        value = 10 + _CN_NUMBERS.get(raw[1:], 0)
    elif "十" in raw:
        left, right = raw.split("十", 1)
        value = _CN_NUMBERS.get(left, 1) * 10 + (_CN_NUMBERS.get(right, 0) if right else 0)
    else:
        value = default
    return max(1, min(value, 10))


def reset_exercise_rotation() -> None:
    """清空出题轮换状态（测试用）。"""
    with _ROTATION_LOCK:
        _ROTATION_OFFSETS.clear()


def _next_rotation(key: str, step: int) -> int:
    with _ROTATION_LOCK:
        offset = _ROTATION_OFFSETS.get(key, 0)
        _ROTATION_OFFSETS[key] = offset + max(1, step)
        if len(_ROTATION_OFFSETS) > _MAX_ROTATION_KEYS:
            _ROTATION_OFFSETS.pop(next(iter(_ROTATION_OFFSETS)), None)
        return offset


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


def _sections_from_retrieval(context: str) -> list[tuple[str, str]]:
    """从检索结果段落块中恢复“小节名 + 正文”，保留真实小节标题。

    检索结果的长这样：
      【1】《课件名》· 课件 6 · 小节：1.3 函数极限
      正文……
    之前把包装行整行丢掉后，小节名丢失，所有段落都被当成「本节」，
    导致三道题重复问同一个“本节讲了什么”。这里改为按小节归并正文。
    """
    blocks: list[dict[str, object]] = []
    current: dict[str, object] | None = None

    for raw in context.split("\n"):
        line = raw.strip()
        head = _RESULT_BLOCK_HEAD.match(line)
        if head:
            if current is not None:
                blocks.append(current)
            current = {
                "title": (head.group("title") or "").strip(),
                "section": (head.group("section") or "").strip(),
                "lines": [],
            }
            continue
        if current is None:
            continue
        if not line:
            continue
        if _WRAPPER_LINE.match(line) or _TITLE_LINE.match(line):
            continue
        current["lines"].append(line)  # type: ignore[union-attr]

    if current is not None:
        blocks.append(current)

    grouped: dict[tuple[str, str], list[str]] = {}
    names: dict[tuple[str, str], str] = {}
    order: list[tuple[str, str]] = []

    def add(title: str, section: str, body: str) -> None:
        if len(body) < 20:
            return
        key = (title, section)
        if key not in grouped:
            grouped[key] = []
            names[key] = section or title or _DEFAULT_TOPIC
            order.append(key)
        grouped[key].append(body)

    for block in blocks:
        title = str(block["title"])
        section = str(block["section"])
        body = " ".join(str(line) for line in block["lines"]).strip()  # type: ignore[union-attr]
        if not body:
            continue
        if section:
            add(title, section, body)
            continue
        parsed = split_sections(body)
        if parsed:
            for section_title, section_body in parsed:
                add(title, section_title, section_body)
        else:
            add(title, "", body)

    return [(names[key], " ".join(grouped[key]).strip()) for key in order]


def _context_sections(context: str) -> list[tuple[str, str]]:
    """先按检索结果块恢复小节；原始课件文本则退回原有的标题切分。"""
    parsed = _sections_from_retrieval(context)
    if parsed:
        return parsed
    cleaned = _strip_retrieval_wrapper(context).strip()
    return split_sections(cleaned)


def _topic_label(section: str) -> str:
    value = (section or "").strip()
    if not value or value in {"本节", "课件内容"}:
        return _DEFAULT_TOPIC
    return f"课件「{value}」这一节"


@tool(
    name="习题生成",
    description=(
        "基于最近一次课件检索结果生成配套练习题与参考答案。"
        "调用前应先用课件检索工具拿到可信的课件内容；context 留空即可，由系统自动填入。"
        "系统会轮换小节与问法，连续调用不会反复生成完全相同的题目。"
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
    context = (context or "").strip()
    if not context:
        return "没有提供课件原文，无法出题。请先调用课件检索工具取得内容。"

    try:
        count = max(1, min(int(count), 10))
    except (TypeError, ValueError):
        count = 3
    level = DIFFICULTY_LABEL.get(str(difficulty), "中等")

    sections = _context_sections(context)
    if not sections:
        return "课件原文内容过短或缺少小节标题，暂无法生成题目。"

    key = (
        f"{level}|{count}|"
        + hashlib.sha256(context.encode("utf-8")).hexdigest()
    )
    offset = _next_rotation(key, count)

    lines = [f"## 练习题（{level} · 共 {count} 题）", ""]
    total = len(sections)
    for i in range(count):
        section, body = sections[(offset + i) % total]
        topic = _topic_label(section)
        template = QUESTION_TEMPLATES[(offset + i) % len(QUESTION_TEMPLATES)]
        question = template.format(topic=topic)
        answer = body if len(body) <= _ANSWER_MAX else body[:_ANSWER_MAX] + "…"
        lines += [
            f"**第 {i + 1} 题（简答）** {question}",
            "",
            f"> 参考答案：{answer}",
            "",
        ]

    lines.append("> 📌 当前为**规则版出题**（不依赖大模型）；接入后在此补充计算题、变式题与详细解析。")
    return "\n".join(lines)


GENERATE_EXERCISES = generate_exercises
