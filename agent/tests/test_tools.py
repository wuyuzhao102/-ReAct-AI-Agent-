"""工具层测试。"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.store.memory import InMemoryStore, store
from app.tools.archive import make_archive_tool
from app.tools.base import ToolError, ToolRegistry
from app.tools.box import ToolBox
from app.tools.courseware import SEARCH_COURSEWARE
from app.tools.exercise import GENERATE_EXERCISES
from app.tools.plan import GENERATE_STUDY_PLAN

DOC = """第一章 极限

1.1 极限的定义
设函数 f(x) 在点 x0 的某个去心邻域内有定义，当 x 无限趋近于 x0 时，函数值无限趋近于常数 A，则称 A 为极限。

1.2 两个重要极限
lim(x→0) sin x / x = 1；lim(x→∞) (1 + 1/x)^x = e。

1.3 洛必达法则
对于 0/0 型未定式，若分子分母可导且分母导数不为零，则可用洛必达法则。"""


@pytest.fixture(autouse=True)
def _fresh_store():
    store.clear()
    store.add_courseware(1, "高等数学 · 极限", DOC, user_id=1)
    yield
    store.clear()


# ---------------- 注册表 ----------------
def test_registry_raises_for_unknown_tool():
    registry = ToolRegistry()
    with pytest.raises(ToolError):
        registry.get("nope")


def test_toolbox_registers_four_tools():
    box = ToolBox(user_id=1, session_id="s")
    assert len(box.names) == 4
    assert set(box.names) == {
        "课件检索",
        "习题生成",
        "备考计划",
        "笔记归档",
    }


def test_registry_describe_lists_tools_with_required_args():
    box = ToolBox(user_id=1, session_id="s")
    text = box.describe()
    assert "课件检索(keyword)" in text
    assert "笔记归档(title, content)" in text


# ---------------- 检索 ----------------
def test_search_returns_courseware_paragraph():
    out = SEARCH_COURSEWARE.run(keyword="极限")
    assert "课件原文" in out
    assert "当 x 无限趋近于 x0" in out


def test_search_miss_returns_hint():
    out = SEARCH_COURSEWARE.run(keyword="量子力学")
    assert "未在课件中找到" in out


def test_search_limits_to_courseware_id():
    out = SEARCH_COURSEWARE.run(keyword="极限", courseware_id=999)
    assert "未在课件中找到" in out


def test_search_small_courseware_returns_full_text():
    """短课件命中关键词时直接返回全文，而不是只返回命中的前几段。"""
    out = SEARCH_COURSEWARE.run(keyword="极限")

    assert "以下提供全文" in out
    assert "极限" in out
    # 同一份小课件中未直接命中关键词的其他小节也应提供给模型
    assert "洛必达法则" in out


def test_search_small_courseware_miss_keeps_full_text_for_checking():
    """短课件关键词未直接命中时仍附全文，同时保留未命中提示，便于如实回答边界。"""
    out = SEARCH_COURSEWARE.run(keyword="量子力学")

    assert "未在课件中找到" in out
    assert "洛必达法则" in out


def test_overview_question_returns_whole_course_outline_for_large_courseware():
    """“梳理这份课件的重点”没有具体关键词，大课件也要返回总览而不是未命中。"""
    from app.parsers.sections import TextParagraph

    paragraphs = [
        TextParagraph(
            seq=i,
            section=f"1.{i} 第{i}节",
            content=f"第 {i} 节代表段落：" + "函数极限与连续性的讲解内容。" * 30,
        )
        for i in range(1, 26)
    ]
    store.add_courseware(
        2,
        "高等数学 · 函数极限",
        "\n\n".join(p.content for p in paragraphs),
        user_id=1,
        paragraphs=paragraphs,
    )

    out = SEARCH_COURSEWARE.run(keyword="帮我梳理这份课件的重点")

    assert "未在课件中找到" not in out
    assert "结构总览" in out
    assert "1.1 第1节" in out
    assert "【1】" in out


def test_generic_request_words_are_removed_before_matching():
    from app.store.memory import query_terms

    assert query_terms("帮我梳理这份课件的重点") == set()
    terms = query_terms("请帮我解释一下函数的极限")
    assert {"函数", "极限"} <= terms
    assert "帮我" not in terms


# ---------------- 出题 ----------------
def test_generate_exercises_produces_questions_and_answers():
    out = GENERATE_EXERCISES.run(context=DOC, count=2, difficulty="easy")
    assert out.startswith("## 练习题")
    assert "基础" in out
    assert out.count("参考答案") == 2


def test_generate_exercises_rejects_empty_context():
    assert "无法出题" in GENERATE_EXERCISES.run(context="")


def test_generate_exercises_ignores_retrieval_wrapper():
    """检索结果里的编号/书名号包装行不能被当成正文拿来出题。"""
    wrapped = (
        "找到以下课件原文（回答时请引用这里的依据）：\n\n"
        "【1】《高等数学 · 极限》· 课件 1\n"
        "第一个重要极限：lim(x→0) sin x / x = 1，这是课堂重点内容之一。\n"
    )
    out = GENERATE_EXERCISES.run(context=wrapped, count=1)
    assert "【1】" not in out
    assert "《高等数学" not in out
    assert "参考答案" in out


def test_generate_exercises_does_not_blank_out_text():
    """规则版按小节出简答题，不切词挖空，避免把词切坏。"""
    out = GENERATE_EXERCISES.run(context=DOC, count=3)
    assert "____" not in out
    assert "两个重要极限" in out


def test_generate_exercises_needs_enough_context():
    assert "无法生成题目" in GENERATE_EXERCISES.run(context="太短了", count=2)


def test_generate_exercises_uses_distinct_sections_and_varies_between_calls():
    """三道题不能反复问同一个“本节”，连续两次出题也要换小节/问法。"""
    import re

    from app.tools.exercise import reset_exercise_rotation

    reset_exercise_rotation()
    wrapped = "\n\n".join(
        f"【{i}】《高等数学》· 课件 1 · 小节：1.{i} 第{i}节\n"
        f"第 {i} 节正文内容，包含足够长度的原文说明用于核对。"
        for i in range(1, 6)
    )

    first = GENERATE_EXERCISES.run(context=wrapped, count=3, difficulty="medium")
    second = GENERATE_EXERCISES.run(context=wrapped, count=3, difficulty="medium")
    titles_first = re.findall(r"课件「(1\.\d 第\d节)」", first)
    titles_second = re.findall(r"课件「(1\.\d 第\d节)」", second)

    assert first.count("参考答案") == 3
    assert second.count("参考答案") == 3
    assert len(titles_first) == 3
    assert len(set(titles_first)) == 3
    assert len(set(titles_second)) == 3
    assert titles_first != titles_second


def test_parse_exercise_count_from_question():
    from app.tools.exercise import parse_exercise_count

    assert parse_exercise_count("帮我出 5 道题") == 5
    assert parse_exercise_count("再出三道题") == 3
    assert parse_exercise_count("来十道题") == 10
    assert parse_exercise_count("出一套题") == 3


# ---------------- 备考计划 ----------------
def test_study_plan_contains_phases():
    exam = (date.today() + timedelta(days=20)).isoformat()
    out = GENERATE_STUDY_PLAN.run(exam_date=exam, weak_points="洛必达法则,等价无穷小")
    assert "备考计划" in out
    assert "构建知识框架" in out
    assert "洛必达法则" in out


def test_study_plan_rejects_bad_date():
    assert "无法识别考试日期" in GENERATE_STUDY_PLAN.run(exam_date="下个月")


def test_study_plan_rejects_past_date():
    out = GENERATE_STUDY_PLAN.run(exam_date="2020-01-01")
    assert "已经过去" in out


# ---------------- 归档 ----------------
def test_archive_submits_draft_without_claiming_success():
    box = ToolBox(user_id=7, session_id="sess-1")
    tool = box.registry.get("笔记归档")
    out = tool.run(title="极限复习提纲", content="极限定义与两个重要极限")

    assert "等待业务层保存" in out
    assert "已归档" not in out
    assert box.archive_draft is not None
    assert box.archive_draft.title == "极限复习提纲"
    assert box.archive_draft.content == "极限定义与两个重要极限"


def test_archive_keeps_first_draft_when_called_twice():
    box = ToolBox(user_id=7, session_id="sess-1")
    tool = box.registry.get("笔记归档")
    tool.run(title="第一条", content="第一条正文")
    second = tool.run(title="第二条", content="第二条正文")

    assert "已提交过" in second
    assert box.archive_draft is not None
    assert box.archive_draft.title == "第一条"


def test_archive_rejects_empty_content():
    box = ToolBox(user_id=7, session_id="s")
    out = box.registry.get("笔记归档").run(title="空", content="   ")

    assert "归档失败" in out
    assert box.archive_draft is None


def test_archive_without_business_writer_fails_explicitly():
    tool = make_archive_tool(user_id=7, session_id="s")
    out = tool.run(title="标题", content="正文")

    assert "归档失败" in out
    assert "没有业务层写入通道" in out


# ---------------- 检索分词 ----------------
def test_query_terms_splits_chinese_into_bigrams():
    from app.store.memory import query_terms

    terms = query_terms("下周要考高数极限")
    assert "极限" in terms
    assert "高数" in terms


def test_store_is_isolated_per_instance():
    other = InMemoryStore()
    assert other.list_courseware() == []
