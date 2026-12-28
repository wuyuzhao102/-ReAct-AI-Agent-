"""ReAct 循环与四条安全阀的测试。

用「脚本化决策者」替代大模型，循环逻辑可以完全离线验证。
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from app.react.agent import ReActAgent
from app.react.reasoner import RuleBasedReasoner
from app.react.types import StepDecision
from app.store.memory import DEMO_COURSEWARE, store
from app.tools.box import ToolBox


class ScriptedReasoner:
    """按预设脚本依次返回决策；用完后重复最后一条。"""

    def __init__(self, decisions: list[StepDecision]) -> None:
        self.decisions = decisions
        self.calls = 0

    def decide(self, **_: object) -> StepDecision:
        idx = min(self.calls, len(self.decisions) - 1)
        self.calls += 1
        return self.decisions[idx]


@pytest.fixture(autouse=True)
def _seed():
    store.clear()
    store.add_courseware(1, "高等数学 · 极限", DEMO_COURSEWARE, user_id=1)
    yield
    store.clear()


def _agent(reasoner, max_steps: int = 8) -> ReActAgent:
    return ReActAgent(
        toolbox=ToolBox(user_id=1, session_id="sess-1"),
        reasoner=reasoner,
        max_steps=max_steps,
    )


# ---------------- 正常流程 ----------------
def test_rule_reasoner_completes_full_chain():
    result = _agent(RuleBasedReasoner()).run("高数极限怎么复习")

    assert result.finished is True
    actions = [t.action for t in result.trace if t.action]
    assert actions == ["课件检索", "习题生成", "笔记归档"]
    assert len(result.trace) == 4  # 3 次工具 + 1 次收尾
    assert "课件里的依据" in result.answer
    assert "配套练习" in result.answer
    # 智能体只提交草稿，不声称已经落库
    assert result.archive is not None
    assert result.archive.title.startswith("复习资料：")
    assert "等待业务层保存" in result.answer
    assert "已归档：" not in result.answer
    assert len(result.answer) < 2500


def test_exercise_reuses_latest_search_when_model_omits_context():
    reasoner = ScriptedReasoner(
        [
            StepDecision(thought="先检索", action="课件检索", action_input={"keyword": "极限"}),
            StepDecision(thought="出题", action="习题生成", action_input={"count": 1}),
            StepDecision(thought="完成", final_answer="已给出练习"),
        ]
    )

    result = _agent(reasoner).run("帮我梳理重点并出题")

    assert "练习题" in result.trace[1].observation
    assert "没有提供课件原文" not in result.trace[1].observation


def test_rule_reasoner_adds_plan_when_exam_date_given():
    exam = (date.today() + timedelta(days=14)).isoformat()
    result = _agent(RuleBasedReasoner()).run(f"我 {exam} 要考试，帮我安排复习计划")

    actions = [t.action for t in result.trace if t.action]
    assert "备考计划" in actions
    assert result.finished is True
    assert "备考计划" in result.answer


def test_rule_reasoner_summarizes_courseware_for_overview_question():
    """没有大模型时，“帮我梳理这份课件的重点”也要给出原文要点。"""
    result = _agent(RuleBasedReasoner()).run("帮我梳理这份课件的重点")

    actions = [t.action for t in result.trace if t.action]
    assert result.finished is True
    assert actions == ["课件检索"]
    assert "重点梳理" in result.answer
    assert "1.1 极限的定义" in result.answer
    assert "未在当前课件中找到" not in result.answer
    assert "未在课件中找到" not in result.trace[0].observation


def test_rule_reasoner_handles_generic_exercise_request():
    """“根据课件内容出 3 道练习题”不含知识点，也要基于整份课件继续出题。"""
    result = _agent(RuleBasedReasoner()).run("根据课件内容出 3 道练习题")

    actions = [t.action for t in result.trace if t.action]
    assert result.finished is True
    assert "习题生成" in actions
    assert "未在当前课件中找到" not in result.answer
    assert "未在课件中找到" not in result.trace[0].observation
    # 最终回答直接给出完整题单，三道题都展示出来
    assert result.answer.count("参考答案") == 3
    assert "第 1 题" in result.answer and "第 3 题" in result.answer
    assert result.answer_source == "courseware"


def test_rule_reasoner_exercise_request_does_not_repeat_same_question_in_answer():
    result = _agent(RuleBasedReasoner()).run("再出三道题")
    questions = [line for line in result.answer.splitlines() if line.startswith("**第 ")]
    assert len(questions) == 3
    assert len(set(questions)) == 3


def test_rule_reasoner_stops_when_courseware_not_found():
    """检索未命中时不生成空习题、不归档空笔记，直接说明课件未覆盖。"""
    store.clear()
    store.add_courseware(1, "高等数学 · 极限", DEMO_COURSEWARE, user_id=1)

    result = _agent(RuleBasedReasoner()).run("量子力学怎么复习")

    actions = [t.action for t in result.trace if t.action]
    assert actions == ["课件检索"]
    assert result.finished is True
    assert "未在当前课件中找到" in result.answer
    assert result.archive is None


# ---------------- 安全阀 1：轮次上限 ----------------
def test_stops_at_max_steps():
    reasoner = ScriptedReasoner(
        [StepDecision(thought="一直检索", action="课件检索", action_input={"keyword": "极限"})]
    )
    result = _agent(reasoner, max_steps=1).run("极限")

    assert result.finished is False
    assert len(result.trace) == 1
    assert "最大思考轮次" in result.answer


# ---------------- 安全阀 2：重复调用 ----------------
def test_aborts_on_repeated_identical_action():
    same = StepDecision(thought="重复", action="课件检索", action_input={"keyword": "极限"})
    result = _agent(ScriptedReasoner([same, same, same])).run("极限")

    assert result.finished is False
    assert "重复调用" in result.answer
    assert len(result.trace) == 2


def test_repeated_call_is_blocked_before_tool_execution():
    """FR-AGENT-09：重复的调用必须在执行前拦下，不能重复产生副作用（如重复归档）。"""
    archive = StepDecision(
        thought="归档笔记",
        action="笔记归档",
        action_input={"title": "极限笔记", "content": "极限的定义与两个重要极限"},
    )
    result = _agent(ScriptedReasoner([archive, archive])).run("整理笔记")

    assert result.finished is False
    assert "重复调用" in result.answer
    # 第二次调用没有真正执行工具，只保留了一条待业务层保存的归档草稿
    assert result.archive is not None
    assert result.archive.title == "极限笔记"
    assert "已拦截" in result.trace[1].observation


# ---------------- 安全阀 2b：连续失败跳过 ----------------
def test_skips_tool_after_two_consecutive_failures():
    reasoner = ScriptedReasoner(
        [
            StepDecision(thought="试一次", action="no_such_tool", action_input={"try": 1}),
            StepDecision(thought="再试一次", action="no_such_tool", action_input={"try": 2}),
            StepDecision(thought="第三次", action="no_such_tool", action_input={"try": 3}),
            StepDecision(thought="放弃", final_answer="工具不可用，已给出回答"),
        ]
    )
    result = _agent(reasoner).run("测试")

    assert result.finished is True
    assert "工具调用失败" in result.trace[0].observation
    assert "工具调用失败" in result.trace[1].observation
    assert "已跳过" in result.trace[2].observation
    assert "连续失败" in result.trace[2].observation


# ---------------- 安全阀 3：工具异常 ----------------
def test_unknown_tool_becomes_observation():
    reasoner = ScriptedReasoner(
        [
            StepDecision(thought="调一个不存在的工具", action="no_such_tool"),
            StepDecision(thought="收尾", final_answer="好的"),
        ]
    )
    result = _agent(reasoner).run("测试")

    assert result.finished is True
    assert "工具调用失败" in result.trace[0].observation
    assert "不存在名为 no_such_tool 的工具" in result.trace[0].observation


def test_wrong_arguments_become_observation():
    reasoner = ScriptedReasoner(
        [
            StepDecision(thought="少传参数", action="笔记归档", action_input={}),
            StepDecision(thought="收尾", final_answer="好的"),
        ]
    )
    result = _agent(reasoner).run("测试")

    assert "参数错误" in result.trace[0].observation


# ---------------- 其它 ----------------
def test_courseware_id_is_auto_injected():
    """请求里指定了课件，检索时应自动限定范围，而不是让模型自己填。"""

    class SpyReasoner:
        def decide(self, **_: object) -> StepDecision:
            return StepDecision(thought="检索", action="课件检索", action_input={"keyword": "极限"})

    box = ToolBox(user_id=1, session_id="s", courseware_id=999)
    agent = ReActAgent(toolbox=box, reasoner=SpyReasoner(), max_steps=1)
    result = agent.run("极限")

    # 课件 999 不存在 → 检索不到，说明 courseware_id 确实被带进参数了
    assert "未在课件中找到" in result.trace[0].observation


def test_trace_steps_are_numbered_from_one():
    result = _agent(RuleBasedReasoner()).run("高数极限怎么复习")
    assert [t.step for t in result.trace] == list(range(1, len(result.trace) + 1))


# ---------------- 安全阀 4：单次对话总超时 ----------------
class _FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_aborts_when_timeout_reached():
    """每一步决策消耗 0.6s，时限 1s：第三轮开始前发现超时，带着已有轨迹中止。"""
    clock = _FakeClock()

    class SlowReasoner:
        def __init__(self) -> None:
            self.turn = 0

        def decide(self, **_: object) -> StepDecision:
            clock.now += 0.6
            self.turn += 1
            # 每一轮参数都不同，避免先触发「重复调用」安全阀
            return StepDecision(
                thought=f"第 {self.turn} 轮",
                action="课件检索",
                action_input={"keyword": f"极限{self.turn}"},
            )

    agent = ReActAgent(
        toolbox=ToolBox(user_id=1, session_id="sess-1"),
        reasoner=SlowReasoner(),
        max_steps=8,
        timeout_seconds=1,
        clock=clock,
    )
    result = agent.run("极限")

    assert result.finished is False
    assert "超时" in result.answer
    assert len(result.trace) == 2


def test_timeout_disabled_by_default():
    result = _agent(RuleBasedReasoner()).run("高数极限怎么复习")
    assert result.finished is True
    assert len(result.trace) == 4


def test_slow_decision_times_out_without_executing_tool():
    """决策本身消耗掉全部时限时，不再执行工具，立即带已有轨迹中止。"""
    clock = _FakeClock()

    class SlowReasoner:
        def decide(self, **_: object) -> StepDecision:
            clock.now += 2.0
            return StepDecision(
                thought="归档",
                action="笔记归档",
                action_input={"title": "标题", "content": "内容"},
            )

    agent = ReActAgent(
        toolbox=ToolBox(user_id=1, session_id="sess-1"),
        reasoner=SlowReasoner(),
        max_steps=8,
        timeout_seconds=1,
        clock=clock,
    )
    result = agent.run("整理")

    assert result.finished is False
    assert "超时" in result.answer
    assert len(result.trace) == 1
    assert result.archive is None


def test_passes_remaining_time_to_reasoner():
    clock = _FakeClock()
    seen: list[float | None] = []

    class SpyReasoner:
        def decide(self, **kwargs: object) -> StepDecision:
            seen.append(kwargs.get("remaining_seconds"))
            return StepDecision(thought="直接回答", final_answer="好的")

    agent = ReActAgent(
        toolbox=ToolBox(user_id=1, session_id="sess-1"),
        reasoner=SpyReasoner(),
        max_steps=2,
        timeout_seconds=5,
        clock=clock,
    )
    agent.run("问题")

    assert seen == [5.0]
