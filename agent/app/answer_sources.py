"""回答来源策略：区分课件原文、通用知识补充与不提供实质回答的情况。

移植 LearnHarness 的准确性原则：课件是课程内容的首选依据，但不是唯一依据；
概念解释、背景与举例在课件未覆盖时可以补充通用知识，并明确标注来源。
作业 / 考试类问题仍要求以课件原文为准，没有课件依据时不生成通用知识替代答案。
"""

from __future__ import annotations

import re
from typing import Any, Iterable

SOURCE_COURSEWARE = "courseware"
SOURCE_COURSEWARE_GENERAL = "courseware_plus_general"
SOURCE_GENERAL = "general_knowledge"
SOURCE_NONE = "none"
SOURCE_UNKNOWN = "unknown"

# 用户在提问区选择的回答模式
ANSWER_MODE_COURSEWARE = "courseware"
ANSWER_MODE_HYBRID = "hybrid"


def normalize_answer_mode(value: Any) -> str:
    """规范回答模式：仅课件 or 课件+大模型知识；缺省/未知值回退到混合模式。"""
    raw = str(value or "").strip().lower()
    if raw in {"courseware", "courseware_only", "only_courseware"}:
        return ANSWER_MODE_COURSEWARE
    return ANSWER_MODE_HYBRID

_SOURCE_ALIASES = {
    "courseware": SOURCE_COURSEWARE,
    "courseware_plus_general": SOURCE_COURSEWARE_GENERAL,
    "courseware+general": SOURCE_COURSEWARE_GENERAL,
    "mixed": SOURCE_COURSEWARE_GENERAL,
    "general_knowledge": SOURCE_GENERAL,
    "general": SOURCE_GENERAL,
    "none": SOURCE_NONE,
    "unknown": SOURCE_UNKNOWN,
}

# 作业、考试、题目类问题必须引用课件；不得用通用知识替代。
_STRICT_COURSEWARE_RE = re.compile(
    r"作业|考试|测验|测试题|试卷|真题|期中|期末|小测|随堂测|练习册|习题集|题库"
    r"|答案|解答|解析|解题|求解|证明题|计算题|选择题|填空题|判断题|简答题|论述题"
    r"|第[一二三四五六七八九十\d]+题|这(?:道)?题|那(?:道)?题|做题|押题|考点"
    r"|练习题|习题|题目|出\s*\d*\s*道"
)

_COURSEWARE_HEADER = "找到以下课件原文"
_TITLE_RE = re.compile(r"《([^》\n]{1,120})》")


def requires_courseware_citation(question: str) -> bool:
    """作业 / 考试 / 题目类问题只接受有课件依据的回答。"""
    return bool(_STRICT_COURSEWARE_RE.search(question or ""))


def normalize_source_type(value: Any) -> str | None:
    """把模型或上游传来的来源标识规范成受支持的枚举；未知值返回 None。"""
    if not isinstance(value, str):
        return None
    return _SOURCE_ALIASES.get(value.strip().lower())


def _field(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        return item.get(name)
    return getattr(item, name, None)


def observation_has_courseware_context(observation: str | None) -> bool:
    """检索观察中是否真的带有课件原文段落。

    - 命中 / 总览：以“找到以下课件原文”开头；
    - 短课件未命中关键词：仍附整份全文（“以下提供全文” + 段落编号）。
    大课件未命中时只有小节目录，不算可用原文，避免把通用知识误标成课件来源。
    """
    text = (observation or "").lstrip()
    if not text:
        return False
    if text.startswith(_COURSEWARE_HEADER):
        return True
    if "以下提供全文" in text and "【" in text:
        return True
    failure_prefixes = (
        "未在课件中找到",
        "未找到",
        "检索关键词为空",
        "工具调用失败",
    )
    # 兼容简化格式的检索观察（如单测或早期版本直接给出一段命中原文）
    return not text.startswith(failure_prefixes)


def trace_has_courseware_context(trace: Iterable[Any]) -> bool:
    return any(
        _field(item, "action") == "课件检索"
        and observation_has_courseware_context(_field(item, "observation"))
        for item in trace
    )


def courseware_titles_from_trace(trace: Iterable[Any]) -> list[str]:
    """从检索观察的段落标题中提取课件名（去重，保持最近一次检索的顺序）。"""
    titles: list[str] = []
    seen: set[str] = set()
    for item in reversed(list(trace)):
        if _field(item, "action") != "课件检索":
            continue
        observation = str(_field(item, "observation") or "")
        for match in _TITLE_RE.finditer(observation):
            title = match.group(1).strip()
            if title and title not in seen:
                seen.add(title)
                titles.append(title)
    return titles


def strict_courseware_only_answer(question: str) -> str:
    """作业 / 考试类问题在没有课件依据时的确定性回答（不附带通用知识答案）。"""
    title = (question or "").strip()[:60]
    return (
        "## 课件中未找到直接依据\n\n"
        f"「{title}」属于作业或考试类问题，按照当前规则只依据你上传的课件作答。"
        "本轮课件检索没有找到可用的原文依据，因此这里不提供通用知识替代答案。\n\n"
        "### 建议\n"
        "- 换用课件中的小节名或术语重新提问；\n"
        "- 如果这道题来自补充资料或试题，请先上传对应课件后再问。"
    )


def courseware_only_answer(question: str) -> str:
    """仅课件模式下没有检索到原文时的确定性回答。"""
    title = (question or "").strip()[:60]
    return (
        "## 课件中未找到直接依据\n\n"
        f"当前选择的是「仅课件回答」模式，回答只能依据你上传的课件。"
        f"本轮课件检索没有找到与「{title}」相关的原文依据，因此不补充通用知识。\n\n"
        "### 建议\n"
        "- 换用课件中的小节名或术语重新提问；\n"
        "- 如果课件确实没有这部分内容，可以切换到「课件+大模型知识」模式再问。"
    )


def add_source_notice(answer: str, source_type: str) -> str:
    """保证通用知识补充在回答正文里也有可见的来源说明。"""
    text = (answer or "").strip()
    if source_type == SOURCE_GENERAL and "通用知识" not in text and "来源说明" not in text:
        notice = "> 来源说明：课件未覆盖此问题，以下为通用知识补充，仅供理解参考。"
        return f"{notice}\n\n{text}"
    if (
        source_type == SOURCE_COURSEWARE_GENERAL
        and "通用知识" not in text
        and "来源说明" not in text
    ):
        notice = "> 来源说明：以课件原文为主，课件未覆盖的部分使用通用知识补充。"
        return f"{notice}\n\n{text}"
    return text


def ensure_courseware_citation(answer: str, titles: list[str]) -> str:
    """作业 / 考试类回答若未出现课件名，补一行明确的课件依据。"""
    text = (answer or "").rstrip()
    if not titles or any(title in text for title in titles):
        return text
    cited = "、".join(f"《{title}》" for title in titles[:3])
    return f"{text}\n\n> 依据课件：{cited}"


def resolve_final_answer(
    question: str,
    trace: Iterable[Any],
    answer: str,
    declared_source: str | None,
    answer_mode: str = ANSWER_MODE_HYBRID,
) -> tuple[str, str]:
    """按回答模式与问题类型校正模型自报的来源，返回 (最终回答, 来源枚举)。

    - 仅课件模式：没有课件原文时直接给确定性说明，绝不补充通用知识；
      有课件原文时来源固定为 courseware，并要求出现课件名。
    - 混合模式 - 作业 / 考试类：没有课件原文时直接给确定性说明，避免通用知识冒充课内答案；
      有课件原文时来源固定为 courseware，并要求出现课件名。
    - 混合模式 - 其他问题：课件命中优先为 courseware；课件未覆盖且模型未声明时默认通用知识；
      无课件原文却自称课件来源的，降级为通用知识并补来源说明。
    """
    items = list(trace)
    mode = normalize_answer_mode(answer_mode)
    strict = requires_courseware_citation(question)
    has_context = trace_has_courseware_context(items)
    declared = normalize_source_type(declared_source)
    if declared == SOURCE_UNKNOWN:
        declared = None
    text = (answer or "").strip()

    if mode == ANSWER_MODE_COURSEWARE:
        if not has_context:
            return courseware_only_answer(question), SOURCE_NONE
        if declared == SOURCE_NONE:
            return text, SOURCE_NONE
        title_list = courseware_titles_from_trace(items)
        return ensure_courseware_citation(text, title_list), SOURCE_COURSEWARE

    if strict:
        if not has_context:
            return strict_courseware_only_answer(question), SOURCE_NONE
        if declared == SOURCE_NONE:
            return text, SOURCE_NONE
        title_list = courseware_titles_from_trace(items)
        return ensure_courseware_citation(text, title_list), SOURCE_COURSEWARE

    if not has_context:
        if declared in (None, SOURCE_COURSEWARE, SOURCE_COURSEWARE_GENERAL):
            declared = SOURCE_GENERAL
        return add_source_notice(text, declared), declared

    if declared is None:
        declared = SOURCE_COURSEWARE_GENERAL if "通用知识" in text else SOURCE_COURSEWARE
    return add_source_notice(text, declared), declared
