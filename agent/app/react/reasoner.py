"""ReAct 的"决策者"。

接口只有一个方法：根据问题 + 已有轨迹，决定下一步是「调工具」还是「给最终答案」。

两种实现：
· RuleBasedReasoner —— 不依赖大模型，按固定脚本推进；开发期兜底、也用于测试。
· (下一步) LLMReasoner —— 把工具清单塞进 prompt，让大模型输出 Thought/Action。

这样拆分的好处：循环逻辑与模型调用解耦，测试不需要网络和 API Key。
"""

from __future__ import annotations

import re
from typing import Protocol

from app.answer_sources import (
    ANSWER_MODE_COURSEWARE,
    ANSWER_MODE_HYBRID,
    SOURCE_COURSEWARE,
    SOURCE_NONE,
    normalize_answer_mode,
)
from app.react.types import StepDecision
from app.schemas import TraceStep
from app.tools.box import ToolBox
from app.tools.courseware import is_summary_request
from app.tools.exercise import is_exercise_request, parse_exercise_count

_DATE_RE = re.compile(r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})")
# 检索结果里的段落块：首行是 【编号】《课件名》· 课件 N[ · 小节：xxx]
_RESULT_BLOCK_HEAD_RE = re.compile(
    r"^【\d+】《(?P<title>.+?)》· 课件 (?P<id>\d+)(?: · 小节：(?P<section>.+))?$"
)
SUMMARY_ENTRY_CHARS = 180
SUMMARY_MAX_CHARS = 3600


class Reasoner(Protocol):
    def decide(
        self,
        *,
        step: int,
        question: str,
        trace: list[TraceStep],
        toolbox: ToolBox,
        remaining_seconds: float | None = None,
    ) -> StepDecision: ...


def _last_observation(trace: list[TraceStep]) -> str:
    for item in reversed(trace):
        if item.observation:
            return item.observation
    return ""


class RuleBasedReasoner:
    """规则兜底：检索 → 出题 →（有日期则）排计划 → 归档 → 总结。

    它不做真正的"推理"，但把 ReAct 的每一环都走一遍，
    保证 Java 层/前端在不配 API Key 的情况下也能联调。
    """

    def __init__(self, answer_mode: str = ANSWER_MODE_HYBRID) -> None:
        # 规则引擎没有通用知识能力；保留 answer_mode 只用于在混合模式下如实提示用户
        self.answer_mode = normalize_answer_mode(answer_mode)

    def decide(
        self,
        *,
        step: int,
        question: str,
        trace: list[TraceStep],
        toolbox: ToolBox,
        remaining_seconds: float | None = None,
    ) -> StepDecision:
        # 规则引擎不访问网络，remaining_seconds 仅用于满足 Reasoner 协议
        done = {t.action for t in trace if t.action}
        observation = _last_observation(trace)

        if "课件检索" not in done:
            return StepDecision(
                thought="用户问的是课程内容，先检索他自己的课件，拿到原文再作答。",
                action="课件检索",
                action_input={"keyword": question},
            )

        search_obs = next((t.observation or "" for t in trace if t.action == "课件检索"), "")
        search_missed = search_obs.lstrip().startswith("未在课件中找到")
        exam_date = self._extract_date(question)

        # 检索未命中：不生成空习题、不归档空笔记；如果用户明确给了考试日期，
        # 仍按需求生成一份学习计划，并在结尾说明课件范围。
        if search_missed and "习题生成" not in done:
            if exam_date is not None and "备考计划" not in done:
                return StepDecision(
                    thought=f"课件未命中该知识点，但用户提到了考试时间 {exam_date}，先生成倒排复习计划。",
                    action="备考计划",
                    action_input={"exam_date": exam_date, "weak_points": question},
                )
            plan_obs = next((t.observation or "" for t in trace if t.action == "备考计划"), "")
            return StepDecision(
                thought="检索没有命中课件内容，不能继续生成习题或归档，先如实告诉学生课件未覆盖。",
                final_answer=self._no_hit_answer(question, search_obs, plan_obs),
                source_type=SOURCE_NONE,
            )

        # 用户要“梳理这份课件的重点/总结/提纲”时直接按小节整理，不硬塞习题和归档。
        # 没有大模型也能给出基于原文的要点，不会只回一句“未找到”。
        if is_summary_request(question):
            return StepDecision(
                thought="已拿到课件原文，用户要梳理整份课件的重点，直接按小节整理成回答。",
                final_answer=self._summary_answer(question, search_obs),
                source_type=SOURCE_COURSEWARE,
            )

        if "习题生成" not in done:
            return StepDecision(
                thought="已拿到课件原文，基于它出一组配套练习。",
                action="习题生成",
                action_input={
                    "context": observation,
                    "count": parse_exercise_count(question) if is_exercise_request(question) else 3,
                    "difficulty": "medium",
                },
            )

        # 学生明确要练习题时，直接把完整的题单作为回答，避免最终答案被
        # “简要摘录”截断成只有一两题，也避免三题看起来一模一样。
        if is_exercise_request(question):
            exercise_obs = next(
                (t.observation for t in trace if t.action == "习题生成"), ""
            )
            if exercise_obs:
                return StepDecision(
                    thought="用户要练习题，直接把生成的完整题单作为最终回答。",
                    final_answer=exercise_obs,
                    source_type=SOURCE_COURSEWARE,
                )

        # 只要提到考试日期，就补一份倒排计划
        if exam_date is not None and "备考计划" not in done:
            return StepDecision(
                thought=f"用户提到了考试时间 {exam_date}，补一份倒排复习计划。",
                action="备考计划",
                action_input={"exam_date": exam_date, "weak_points": question},
            )

        if "笔记归档" not in done:
            return StepDecision(
                thought="资料齐了，存进个人学习档案，方便考前回看。",
                action="笔记归档",
                action_input={
                    "title": f"复习资料：{question[:20]}",
                    "content": self._collect_content(trace),
                },
            )

        return StepDecision(
            thought="检索、出题、归档都完成了，整理成最终回答。",
            final_answer=self._final_answer(question, trace),
            source_type=SOURCE_COURSEWARE,
        )

    # ---------------- 内部工具 ----------------
    @staticmethod
    def _extract_date(text: str) -> str | None:
        m = _DATE_RE.search(text)
        if not m:
            return None
        y, mo, d = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"

    @staticmethod
    def _collect_content(trace: list[TraceStep]) -> str:
        parts = [t.observation for t in trace if t.observation and len(t.observation) > 20]
        return "\n\n---\n\n".join(parts)

    @staticmethod
    def _shorten(text: str, limit: int) -> str:
        value = (text or "").strip()
        return value if len(value) <= limit else value[:limit].rstrip() + "…"

    @classmethod
    def _summary_answer(cls, question: str, observation: str) -> str:
        """把检索结果里的原文段落按小节整理成“重点梳理”，不编造课件外内容。"""
        grouped: dict[tuple[str, str], list[str]] = {}
        order: list[tuple[str, str]] = []
        for block in (observation or "").split("\n\n"):
            block = block.strip()
            if not block:
                continue
            head, _, body = block.partition("\n")
            match = _RESULT_BLOCK_HEAD_RE.match(head.strip())
            if not match or not body.strip():
                continue
            key = (match.group("title"), (match.group("section") or "").strip())
            if key not in grouped:
                grouped[key] = []
                order.append(key)
            grouped[key].append(body.strip())

        lines = [f"## 重点梳理：{question.strip()[:40]}", ""]
        if not order:
            # 观察结果不是标准段落块时兜底展示原文，至少保留可用信息
            detail = (observation or "").strip()
            detail = detail[:SUMMARY_MAX_CHARS] + ("…" if len(detail) > SUMMARY_MAX_CHARS else "")
            return "\n".join(lines + [detail or "当前课件没有可展示的原文内容。"])

        lines += [
            "> 以下要点按课件小节顺序整理，内容摘自你上传的课件原文。",
            "",
        ]
        used = sum(len(line) for line in lines)
        for title, section in order:
            heading = f"### {section} · 《{title}》" if section else f"### 《{title}》"
            body = cls._shorten(" ".join(grouped[(title, section)]), SUMMARY_ENTRY_CHARS)
            entry = f"- {body}"
            if used + len(heading) + len(entry) > SUMMARY_MAX_CHARS:
                lines += ["", "> 内容较长，以上为前面的主要小节；需要其余小节时可直接追问小节名称。"]
                break
            lines += [heading, entry, ""]
            used += len(heading) + len(entry)

        lines.append("> 来源：以上均为课件原文摘录，未使用课件之外的知识补充。")
        return "\n".join(lines)

    def _no_hit_answer(self, question: str, observation: str, plan_observation: str = "") -> str:
        detail = (observation or "").strip()
        if len(detail) > 1200:
            detail = detail[:1200] + "…"
        blocks = [
            f"## 关于「{question[:40]}」的说明",
            "",
            "未在当前课件中找到与该问题直接匹配的内容，暂时无法依据课件回答。",
            "",
            detail,
        ]
        if plan_observation:
            blocks += ["", "### 备考计划（按你提供的考试日期生成）", plan_observation]
        if self.answer_mode == ANSWER_MODE_HYBRID:
            blocks += [
                "",
                "> 说明：当前智能体未启用大模型或大模型暂不可用，无法补充通用知识；以上仅依据课件检索结果回答。",
            ]
        blocks += [
            "",
            "### 建议",
            "- 换一个更具体的知识点名称再问一次；",
            "- 如果课件确实没有这部分内容，请补充上传对应章节的课件。",
        ]
        return "\n".join(blocks)

    def _final_answer(self, question: str, trace: list[TraceStep]) -> str:
        search_obs = next(
            (t.observation for t in trace if t.action == "课件检索"), ""
        )
        exercise_obs = next(
            (t.observation for t in trace if t.action == "习题生成"), ""
        )
        plan_obs = next(
            (t.observation for t in trace if t.action == "备考计划"), ""
        )
        archive_obs = next(
            (t.observation for t in trace if t.action == "笔记归档"), ""
        )

        blocks = [f"## 关于「{question[:40]}」的复习资料", ""]

        if search_obs:
            blocks += ["### 一、课件里的依据", self._shorten(search_obs, 700), ""]
        if exercise_obs:
            blocks += ["### 二、配套练习", self._shorten(exercise_obs, 400), ""]
        if plan_obs:
            blocks += ["### 三、备考计划", self._shorten(plan_obs, 400), ""]
        if archive_obs:
            blocks += ["### 四、归档", f"> {archive_obs}", ""]

        blocks.append(
            "> 当前由规则引擎兜底，以上为课件检索与练习的简要摘录；"
            "完整整理请稍后重试，或检查大模型配置与服务状态。"
        )
        return "\n".join(blocks)
