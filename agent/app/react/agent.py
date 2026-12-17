"""ReAct 循环本体：Thought → Action → Observation，直到给出最终答案。

安全阀（对应项目文档「难点 2：Agent 无限循环」与需求 FR-AGENT-08~11）：
1. 最大轮次上限 max_steps，超出强制收敛；
2. 相同「工具 + 参数」重复调用即打断 —— 先查重再执行，重复的那次不会真正调用工具；
2b. 同一工具连续失败 2 次后跳过该工具并说明原因，让模型换其它工具或直接回答；
3. 工具异常转为 Observation，不让整个请求 500；
4. 单次对话总超时 timeout_seconds（默认由配置传入，可关闭），超时即中止并返回已完成部分；
   - 每轮决策前检查剩余时间，并把剩余时间传给决策器（大模型调用按剩余时间收紧超时）；
   - 决策返回后再次检查，决策本身耗尽时间时不再执行工具；
5. 任何分支都返回 ChatResponse，用 finished 标记是否完成。
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable

from app.react.reasoner import Reasoner
from app.react.types import StepDecision
from app.schemas import ChatResponse, TraceStep
from app.tools.base import ToolError
from app.tools.box import ToolBox

# 同一工具连续失败达到该次数后，后续调用直接跳过（与 README 中的约定一致）
MAX_CONSECUTIVE_TOOL_FAILURES = 2


class ReActAgent:
    def __init__(
        self,
        toolbox: ToolBox,
        reasoner: Reasoner,
        max_steps: int = 8,
        timeout_seconds: float | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.toolbox = toolbox
        self.reasoner = reasoner
        self.max_steps = max(1, int(max_steps))
        self.timeout_seconds = timeout_seconds
        # 时钟可注入，测试里不用真的 sleep
        self._clock = clock

    def run(self, question: str) -> ChatResponse:
        trace: list[TraceStep] = []
        seen: set[str] = set()
        failures: dict[str, int] = {}
        deadline = (
            self._clock() + float(self.timeout_seconds)
            if self.timeout_seconds and self.timeout_seconds > 0
            else None
        )

        for step in range(1, self.max_steps + 1):
            remaining = self._remaining(deadline)
            # 安全阀 4：单次对话总超时（决策前）
            if remaining is not None and remaining <= 0:
                return self._abort(self._timeout_message(), trace)

            decision = self.reasoner.decide(
                step=step,
                question=question,
                trace=trace,
                toolbox=self.toolbox,
                remaining_seconds=remaining,
            )

            # 安全阀 4：决策（例如一次很慢的大模型调用）本身也可能耗尽总时限，超时后不再执行工具
            remaining = self._remaining(deadline)
            if remaining is not None and remaining <= 0:
                trace.append(TraceStep(step=step, thought=decision.thought))
                return self._abort(self._timeout_message(), trace)

            # 结束：模型给出了最终答案
            if decision.is_final:
                trace.append(TraceStep(step=step, thought=decision.thought))
                return ChatResponse(
                    answer=decision.final_answer or "",
                    trace=trace,
                    finished=True,
                    archive=self.toolbox.archive_draft,
                )

            # 安全阀 2：先查重再执行，重复的那次不真正调用工具（避免重复归档等副作用）
            key = self._signature(decision)
            if key in seen:
                trace.append(
                    TraceStep(
                        step=step,
                        thought=decision.thought,
                        action=decision.action,
                        observation="（已拦截：与之前完全相同的工具调用，本次不再执行）",
                    )
                )
                return self._abort(
                    "检测到重复调用同一个工具，已中止以避免死循环。", trace
                )

            action = decision.action
            # 安全阀 2b：同一工具连续失败 2 次后跳过，并明确告诉模型原因
            if action and failures.get(action, 0) >= MAX_CONSECUTIVE_TOOL_FAILURES:
                observation = (
                    f"（已跳过：工具「{action}」已连续失败 {failures[action]} 次，"
                    "本轮不再调用该工具，请换用其它工具或直接给出回答）"
                )
                trace.append(
                    TraceStep(
                        step=step,
                        thought=decision.thought,
                        action=action,
                        observation=observation,
                    )
                )
                seen.add(key)
                continue

            observation, failed = self._execute(decision)
            trace.append(
                TraceStep(
                    step=step,
                    thought=decision.thought,
                    action=action,
                    observation=observation,
                )
            )
            if action:
                failures[action] = failures.get(action, 0) + 1 if failed else 0
            seen.add(key)

        # 安全阀 1：轮次用尽
        return self._abort(f"已达到最大思考轮次（{self.max_steps} 轮）。", trace)

    # ---------------- 内部方法 ----------------
    def _execute(self, decision: StepDecision) -> tuple[str, bool]:
        """执行工具，返回 (observation, 是否失败)；失败作为观察结果反馈给模型，不抛异常。"""
        if not decision.action:
            return "（本步没有选择任何工具）", False

        payload = dict(decision.action_input or {})
        # 请求里指定了课件时，自动补进检索参数（模型不需要知道这件事）
        if (
            decision.action == "课件检索"
            and self.toolbox.courseware_id is not None
            and payload.get("courseware_id") is None
        ):
            payload["courseware_id"] = self.toolbox.courseware_id

        try:
            tool = self.toolbox.registry.get(decision.action)
            return tool.run(**payload), False
        except ToolError as exc:  # 安全阀 3：错误也作为观察结果反馈
            return f"工具调用失败：{exc}", True

    def _remaining(self, deadline: float | None) -> float | None:
        if deadline is None:
            return None
        return deadline - self._clock()

    def _timeout_message(self) -> str:
        return f"已达到单次对话超时上限（{self.timeout_seconds:g} 秒），已中止。"

    @staticmethod
    def _signature(decision: StepDecision) -> str:
        body = json.dumps(decision.action_input or {}, ensure_ascii=False, sort_keys=True)
        return f"{decision.action}::{body}"

    def _abort(self, reason: str, trace: list[TraceStep]) -> ChatResponse:
        collected = [t.observation for t in trace if t.observation and len(t.observation) > 20]
        body = "\n\n---\n\n".join(collected) if collected else "（没有可用的中间结果）"
        answer = f"### ⚠️ 本次回答未完成\n\n{reason}\n\n以下是已经拿到的内容：\n\n{body}"
        return ChatResponse(
            answer=answer,
            trace=trace,
            finished=False,
            archive=self.toolbox.archive_draft,
        )
