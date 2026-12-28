"""回答来源策略测试：课件优先、通用知识补充与作业/考试类严格溯源。"""

from __future__ import annotations

import json

import httpx
import pytest

from app.answer_sources import (
    ANSWER_MODE_COURSEWARE,
    ANSWER_MODE_HYBRID,
    SOURCE_COURSEWARE,
    SOURCE_COURSEWARE_GENERAL,
    SOURCE_GENERAL,
    SOURCE_NONE,
    normalize_answer_mode,
    normalize_source_type,
    requires_courseware_citation,
)
from app.react.agent import ReActAgent
from app.react.llm_reasoner import LLMReasoner
from app.react.reasoner import RuleBasedReasoner
from app.schemas import TraceStep
from app.store.memory import DEMO_COURSEWARE, store
from app.tools.box import ToolBox

MISS = "未在课件中找到与「量子力学」相关的内容。\n\n当前课件已覆盖的小节：\n1.1 极限的定义"
HIT = (
    "找到以下课件原文（回答时请引用这里的依据）：\n\n"
    "【1】《高等数学（上）》· 课件 1 · 小节：1.1 极限的定义\n"
    "当 x 无限趋近于 x0 时，函数值趋近于常数 A。"
)


class FakeLLM:
    def __init__(self, *contents: str) -> None:
        self._contents = list(contents)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        content = self._contents.pop(0) if len(self._contents) > 1 else self._contents[0]
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": content}}]},
        )


def _llm(fake: FakeLLM, answer_mode: str = ANSWER_MODE_HYBRID) -> LLMReasoner:
    return LLMReasoner(
        api_key="sk-test-key",
        base_url="https://llm.test/v1",
        model="deepseek-chat",
        timeout=5,
        answer_mode=answer_mode,
        transport=httpx.MockTransport(fake),
    )


def _box() -> ToolBox:
    return ToolBox(user_id=1, session_id="sess-source")


@pytest.fixture(autouse=True)
def _seed():
    store.clear()
    store.add_courseware(1, "高等数学（上）· 第一章 极限", DEMO_COURSEWARE, user_id=1)
    yield
    store.clear()


def _final(answer: str, source: str | None = None) -> str:
    payload = {"thought": "整理回答", "final_answer": answer}
    if source is not None:
        payload["source_type"] = source
    return json.dumps(payload, ensure_ascii=False)


def test_source_request_classification_and_aliases():
    assert requires_courseware_citation("作业第 3 题的答案是什么？")
    assert requires_courseware_citation("根据课件内容出 3 道练习题")
    assert not requires_courseware_citation("帮我梳理这份课件的重点")
    assert not requires_courseware_citation("用生活例子解释洛必达法则")

    assert normalize_source_type("courseware") == SOURCE_COURSEWARE
    assert normalize_source_type("mixed") == SOURCE_COURSEWARE_GENERAL
    assert normalize_source_type("general") == SOURCE_GENERAL
    assert normalize_source_type("none") == SOURCE_NONE
    assert normalize_source_type("not-a-source") is None

    assert normalize_answer_mode("courseware") == ANSWER_MODE_COURSEWARE
    assert normalize_answer_mode("courseware_only") == ANSWER_MODE_COURSEWARE
    assert normalize_answer_mode("hybrid") == ANSWER_MODE_HYBRID
    assert normalize_answer_mode(None) == ANSWER_MODE_HYBRID


def test_general_question_without_courseware_uses_general_knowledge():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=MISS)]
    fake = FakeLLM(_final("量子力学研究微观粒子的运动规律。", SOURCE_GENERAL))

    decision = _llm(fake).decide(
        step=2, question="量子力学怎么复习", trace=trace, toolbox=_box()
    )

    assert decision.is_final
    assert decision.source_type == SOURCE_GENERAL
    assert "通用知识补充" in decision.final_answer


def test_mislabeled_courseware_without_hit_is_downgraded_to_general():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=MISS)]
    fake = FakeLLM(_final("通用解释。", SOURCE_COURSEWARE))

    decision = _llm(fake).decide(
        step=2, question="请解释一下量子隧穿", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_GENERAL
    assert "通用知识补充" in decision.final_answer


def test_mixed_source_gets_visible_notice():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=HIT)]
    fake = FakeLLM(_final("极限的定义如课件所示。", SOURCE_COURSEWARE_GENERAL))

    decision = _llm(fake).decide(
        step=2, question="极限的定义和直观理解", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_COURSEWARE_GENERAL
    assert decision.final_answer.startswith("> 来源说明：以课件原文为主")


def test_homework_without_courseware_is_not_answered_from_general_knowledge():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=MISS)]
    fake = FakeLLM(_final("第 3 题答案是 42。", SOURCE_GENERAL))

    decision = _llm(fake).decide(
        step=2, question="作业第 3 题的答案是什么？", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_NONE
    assert "课件中未找到直接依据" in decision.final_answer
    assert "42" not in decision.final_answer


def test_homework_with_courseware_requires_citation_and_marks_courseware():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=HIT)]
    fake = FakeLLM(_final("答案是 A。", SOURCE_GENERAL))

    decision = _llm(fake).decide(
        step=2, question="这道选择题的答案是什么？", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_COURSEWARE
    assert "依据课件：《高等数学（上）》" in decision.final_answer


def test_courseware_mode_blocks_general_knowledge_on_miss():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=MISS)]
    fake = FakeLLM(_final("量子力学研究微观粒子的运动规律。", SOURCE_GENERAL))

    decision = _llm(fake, ANSWER_MODE_COURSEWARE).decide(
        step=2, question="量子力学怎么复习", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_NONE
    assert "仅课件回答" in decision.final_answer
    assert "量子力学研究微观粒子的运动规律" not in decision.final_answer


def test_courseware_mode_forces_courseware_source_and_citation():
    trace = [TraceStep(step=1, thought="检索", action="课件检索", observation=HIT)]
    fake = FakeLLM(_final("极限的定义如课件所示。", SOURCE_GENERAL))

    decision = _llm(fake, ANSWER_MODE_COURSEWARE).decide(
        step=2, question="极限的定义和直观理解", trace=trace, toolbox=_box()
    )

    assert decision.source_type == SOURCE_COURSEWARE
    assert "依据课件：《高等数学（上）》" in decision.final_answer


def test_rule_reasoner_hybrid_miss_explains_llm_unavailable():
    result = ReActAgent(
        toolbox=_box(), reasoner=RuleBasedReasoner(ANSWER_MODE_HYBRID)
    ).run("量子力学怎么复习")

    assert result.answer_source == SOURCE_NONE
    assert "未启用大模型或大模型暂不可用" in result.answer


def test_agent_exposes_answer_source_and_carries_it_on_final_trace_step():
    final = _final("量子力学研究微观粒子的运动规律。", SOURCE_GENERAL)
    fake = FakeLLM(final, final)
    agent = ReActAgent(toolbox=_box(), reasoner=_llm(fake), max_steps=8)

    result = agent.run("量子力学是什么")

    assert result.finished is True
    assert result.answer_source == SOURCE_GENERAL
    assert result.trace[-1].source_type == SOURCE_GENERAL
    assert "通用知识补充" in result.answer


def test_rule_reasoner_marks_courseware_and_none_sources():
    summary = ReActAgent(toolbox=_box(), reasoner=RuleBasedReasoner()).run(
        "帮我梳理这份课件的重点"
    )
    assert summary.answer_source == SOURCE_COURSEWARE
    assert summary.trace[-1].source_type == SOURCE_COURSEWARE

    miss = ReActAgent(toolbox=_box(), reasoner=RuleBasedReasoner()).run("量子力学怎么复习")
    assert miss.answer_source == SOURCE_NONE
    assert miss.trace[-1].source_type == SOURCE_NONE
