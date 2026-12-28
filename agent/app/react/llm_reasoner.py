"""大模型决策器（LLMReasoner）。

定位：Reasoner 协议的第二种实现（另一种是 RuleBasedReasoner）。
ReActAgent 只依赖 Reasoner 协议，换决策器不需要改循环与工具层。

契约来源：
- docs/06《软件详细设计说明书》5.1.3：LLMReasoner —— 调用大模型产生决策（预留，接口已固化）
- docs/第10组项目需求说明书 4.2：大模型不可用或超时 → 降级为规则引擎完成流程

实现要点：
1. 工具清单与参数 Schema 直接取自 ToolBox.registry，不在 prompt 里硬编码；
2. 要求大模型只输出一个 JSON：{thought, action, action_input} 或 {thought, final_answer}；
3. 模型给出不存在的工具名 / 错误参数时不在这里拦截：照常返回决策，由 ReActAgent
   把 ToolError 转成 Observation 反馈给下一轮，模型可自行纠正
   （借鉴 LearnHarness 的「invalid calls return errors the model can correct」）；
4. 网络错误 / 非 2xx / 超时 / 输出无法解析 → 降级到 RuleBasedReasoner，
   且同一次请求内保持降级（避免每一步都再超时一次），保证「必定返回」；
5. API Key 只出现在 Authorization 头里，不进入 prompt，不写日志。
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Any

import httpx

from app.answer_sources import (
    ANSWER_MODE_COURSEWARE,
    ANSWER_MODE_HYBRID,
    normalize_answer_mode,
    normalize_source_type,
    resolve_final_answer,
)
from app.react.reasoner import Reasoner, RuleBasedReasoner
from app.react.types import StepDecision
from app.schemas import TraceStep
from app.tools.box import ToolBox

# 单条 Observation 放进 prompt 时的上限。短课件会整份返回（≤8000 字），
# 这里要留足空间，不能把检索到的全文提前截断。
_MAX_OBSERVATION_CHARS = 12000

# 会话历史限制：只带最近 8 条（约 4 轮），单条 ≤ 500 字，全部历史 ≤ 2000 字
MAX_HISTORY_MESSAGES = 8
MAX_HISTORY_MESSAGE_CHARS = 500
MAX_HISTORY_TOTAL_CHARS = 2000

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)

SYSTEM_PROMPT_HEADER = (
    "你是 CourseMate 课程学习助手的 ReAct 决策器。"
    "你需要根据学生的提问和已经执行过的步骤，判断下一步是调用工具，还是给出最终回答。\n\n"
    "【硬性要求】\n"
    "1. 涉及课程内容时，必须先调用「课件检索」取得学生课件的原文；课件是课程内容的首选依据，"
    "引用课件内容时注明《课件名》（有小节名时一并注明）。禁止把通用知识伪装成课件出处；\n"
    "2. 课件检索在课件内容较少时会返回整份全文，较长时会返回相关小节的段落；"
    "学生要梳理整份课件的重点、总结章节或直接要练习题而未点名知识点时，"
    "检索会返回整份课件的结构总览和各小节代表段落，请据此完整整理，"
    "不要因为提问里没有出现课件中的词就判定未覆盖；请充分利用检索结果中与问题相关的全部内容，不要只看第一条或第一段；\n"
    "3. 检索未命中或信息不足时先换更具体的关键词再试一次；仍不足时按后面的【当前回答模式】处理：\n"
    "   · 作业、考试、试题、答案、证明题、计算题等必须依据课件作答的问题：无论哪种模式都只能使用课件原文，"
    "课件没有覆盖时直接说明未覆盖并列出已覆盖小节，不提供通用知识替代的题解；\n"
    "   · 概念解释、背景、直观理解、举例、拓展等非作业/考试问题：是否允许通用知识补充由当前回答模式决定；\n"
    "4. 学生要练习题时调用「习题生成」，系统会轮换小节与问法；重新出题时请换用不同小节或难度，"
    "不要照抄上一轮题目。调用时 context 留空即可，系统会自动填入最近一次「课件检索」结果；"
    "不要把检索原文复制进 action_input，避免 JSON 过长被截断；\n"
    "5. 资料已经足够回答时，直接给出 final_answer，并同时返回 source_type，不要重复调用同一个工具：\n"
    '   "courseware" = 只依据课件原文；\n'
    '   "courseware_plus_general" = 课件原文为主，未覆盖部分用通用知识补充；\n'
    '   "general_knowledge" = 课件未覆盖，回答使用通用知识补充；\n'
    '   "none" = 只说明课件未覆盖，没有提供实质答案；\n'
    "   作业/考试类问题只能使用 courseware 或 none。\n"
    "6. final_answer 使用 Markdown，直接给出整理后的重点，不要复述检索工具的“找到以下课件原文”、"
    "【编号】、小节目录或思考轨迹。使用 general_knowledge 或 courseware_plus_general 时，"
    "在回答开头加引用块说明，例如：> 来源说明：课件未覆盖此问题，以下为通用知识补充。\n"
)

_ANSWER_MODE_PROMPTS = {
    ANSWER_MODE_COURSEWARE: (
        "\n【当前回答模式：仅课件】\n"
        "本模式只能依据检索到的课件原文回答。课件未覆盖或内容不足时，直接说明课件未覆盖"
        "（source_type=\"none\"）；禁止使用通用知识补充，也不能把通用知识包装成课件原文。"
        "有课件依据时 source_type 只能为 \"courseware\"，并在正文中注明《课件名》和小节名。\n"
    ),
    ANSWER_MODE_HYBRID: (
        "\n【当前回答模式：课件+大模型知识】\n"
        "课件命中时优先依据课件原文回答；概念解释、背景、直观理解、举例、拓展等非作业/考试问题"
        "在课件未覆盖时，可以用通用知识补充，但必须在 final_answer 开头明确写“通用知识补充”，"
        "并设置 source_type 为 \"courseware_plus_general\" 或 \"general_knowledge\"。"
        "作业/考试类问题在课件没有依据时只能说明未覆盖（source_type=\"none\"）。\n"
    ),
}


def _truncate(text: str, limit: int = _MAX_OBSERVATION_CHARS) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}…（内容过长，已截断，原文共 {len(text)} 字）"


def _history_value(item: Any, key: str) -> Any:
    if isinstance(item, dict):
        return item.get(key)
    return getattr(item, key, None)


def normalize_history(history: list[Any] | None) -> list[dict[str, str]]:
    """整理历史消息：只留最近 8 条 user/assistant，逐条截断并限制总长度。

    历史由 Java 层按 userId + sessionId 查好后传入，agent 不查库；
    这里只做角色过滤与长度限制，防止把 system 消息或超长文本带进 prompt。
    """
    if not history:
        return []

    cleaned: list[dict[str, str]] = []
    for item in history:
        role = str(_history_value(item, "role") or "").strip().lower()
        if role not in ("user", "assistant"):
            continue
        content = str(_history_value(item, "content") or "").strip()
        if not content:
            continue
        if len(content) > MAX_HISTORY_MESSAGE_CHARS:
            content = content[:MAX_HISTORY_MESSAGE_CHARS]
        cleaned.append({"role": role, "content": content})

    cleaned = cleaned[-MAX_HISTORY_MESSAGES:]

    # 总长度从最新消息往前累加，优先保留最近的内容
    kept: list[dict[str, str]] = []
    used = 0
    for message in reversed(cleaned):
        remaining = MAX_HISTORY_TOTAL_CHARS - used
        if remaining <= 0:
            break
        content = message["content"]
        if len(content) > remaining:
            content = content[:remaining]
        if content:
            kept.append({"role": message["role"], "content": content})
            used += len(content)
    kept.reverse()
    return kept


def _describe_tool(tool: Any) -> str:
    """把一个工具渲染成 prompt 片段：名字、描述、参数（类型/必填/默认值/说明）。"""
    properties = tool.parameters.get("properties", {}) or {}
    required = set(tool.parameters.get("required", []) or [])
    lines = [f"- {tool.name}：{tool.description}"]
    if properties:
        lines.append("  参数：")
        for name, spec in properties.items():
            kind = spec.get("type", "string")
            need = "必填" if name in required else "可选"
            default = ""
            if "default" in spec:
                default = f"，默认 {spec['default']!r}"
            lines.append(
                f"    · {name}（{kind}，{need}{default}）：{spec.get('description', '')}"
            )
    return "\n".join(lines)


def build_system_prompt(toolbox: ToolBox, answer_mode: str = ANSWER_MODE_HYBRID) -> str:
    """生成 system prompt：工具清单全部来自注册表，不在这里写死。"""
    tools = "\n".join(_describe_tool(tool) for tool in toolbox.registry.all())
    mode = normalize_answer_mode(answer_mode)
    return (
        SYSTEM_PROMPT_HEADER
        + _ANSWER_MODE_PROMPTS[mode]
        + "\n【可用工具】\n"
        + tools
        + "\n\n【输出格式】\n"
        + "只输出一个 JSON 对象，不要输出任何额外文字，也不要用 Markdown 代码块包裹。\n"
        + '调用工具：{"thought": "本轮思考", "action": "工具名", "action_input": {参数对象}}\n'
        + '任务完成：{"thought": "本轮思考", "final_answer": "完整的 Markdown 回答", '
        + '"source_type": "courseware | courseware_plus_general | general_knowledge | none"}\n'
    )


def build_history_text(question: str, trace: list[TraceStep], step: int) -> str:
    """把学生提问 + 已有的思考轨迹整理成一条 user 消息。"""
    parts = [f"【学生提问】\n{question.strip()}"]
    if trace:
        blocks = ["【已执行的步骤】"]
        for item in trace:
            lines = [f"第 {item.step} 轮", f"思考：{item.thought or '（无）'}"]
            if item.action:
                lines.append(f"行动：{item.action}")
            if item.observation:
                lines.append("观察：" + _truncate(item.observation))
            blocks.append("\n".join(lines))
        parts.append("\n\n".join(blocks))
    parts.append(f"现在是第 {step} 轮，请输出你的决定（JSON）。")
    return "\n\n".join(parts)


_INVALID_JSON_ESCAPE = re.compile(r'\\(?!["\\/bfnrtu])')


def _loads_json_object(text: str) -> dict[str, Any]:
    """解析模型输出的对象；容忍字符串内裸换行和未转义的 Markdown/LaTeX 反斜杠。"""
    try:
        return json.loads(text, strict=False)
    except json.JSONDecodeError as first_error:
        # 合法 JSON 转义保持不变；只把 \cdot、\frac 这类非法转义补成双反斜杠后重试。
        repaired = _INVALID_JSON_ESCAPE.sub(r"\\\\", text)
        if repaired == text:
            raise first_error
        try:
            return json.loads(repaired, strict=False)
        except json.JSONDecodeError:
            raise first_error from None


def extract_json_object(text: str) -> dict[str, Any]:
    """从模型输出里取出 JSON 对象，容忍 ```json 代码块和前后多余文字。"""
    cleaned = (text or "").strip()
    fence = _FENCE_RE.search(cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        data = _loads_json_object(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("大模型输出中没有 JSON 对象") from None
        try:
            data = _loads_json_object(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError("大模型输出的 JSON 无法解析") from exc
    if not isinstance(data, dict):
        raise ValueError("大模型输出的 JSON 顶层必须是对象")
    return data


def to_decision(payload: dict[str, Any]) -> StepDecision:
    """把模型给出的 JSON 转成 StepDecision；结构不合法时抛 ValueError。"""
    thought = payload.get("thought", "")
    if not isinstance(thought, str):
        thought = str(thought)
    thought = thought.strip()

    answer = payload.get("final_answer")
    if isinstance(answer, str) and answer.strip():
        raw_source = payload.get("source_type")
        if raw_source is None:
            raw_source = payload.get("sourceType")
        return StepDecision(
            thought=thought,
            final_answer=answer.strip(),
            source_type=normalize_source_type(raw_source),
        )

    action = payload.get("action")
    if isinstance(action, str) and action.strip():
        raw_args = payload.get("action_input") or {}
        if isinstance(raw_args, str):
            # 有些模型会把 action_input 输出成 JSON 字符串，这里兼容一下
            try:
                raw_args = json.loads(raw_args)
            except json.JSONDecodeError as exc:
                raise ValueError("action_input 不是合法的 JSON 对象") from exc
        if not isinstance(raw_args, dict):
            raise ValueError("action_input 必须是 JSON 对象")
        return StepDecision(
            thought=thought, action=action.strip(), action_input=raw_args
        )

    raise ValueError("大模型输出既没有 action 也没有 final_answer")


class LLMReasoner:
    """调用 OpenAI 兼容的 Chat Completions 接口产生下一步决策。

    一个实例服务一次对话请求；一旦降级就不在同一请求里反复重试大模型。
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 30.0,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        history: list[Any] | None = None,
        answer_mode: str = ANSWER_MODE_HYBRID,
        fallback: Reasoner | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.answer_mode = normalize_answer_mode(answer_mode)
        # 预先整理并截断历史，避免每轮决策重复处理同一份历史
        self.history = normalize_history(history)
        self.fallback: Reasoner = fallback or RuleBasedReasoner(answer_mode=self.answer_mode)
        self._transport = transport
        self.degraded = False
        self.last_error = ""

    # ---------------- 对外协议 ----------------
    def decide(
        self,
        *,
        step: int,
        question: str,
        trace: list[TraceStep],
        toolbox: ToolBox,
        remaining_seconds: float | None = None,
    ) -> StepDecision:
        if self.degraded:
            return self._fallback(step, question, trace, toolbox, self.last_error)

        if not (self.api_key or "").strip():
            self.last_error = "未配置大模型 API Key"
            self.degraded = True
            return self._fallback(step, question, trace, toolbox, self.last_error)

        # 总超时剩余时间不足时不再发起大模型请求，避免本次调用把总时限拖穿
        if remaining_seconds is not None and remaining_seconds <= 0:
            self.last_error = "对话剩余时间不足，未调用大模型"
            self.degraded = True
            return self._fallback(step, question, trace, toolbox, self.last_error)

        request_timeout = self.timeout
        if remaining_seconds is not None:
            request_timeout = min(self.timeout, max(0.1, float(remaining_seconds)))

        try:
            messages = self.build_messages(
                step=step, question=question, trace=trace, toolbox=toolbox
            )
            content = self._call_model(messages, timeout=request_timeout)
            decision = to_decision(extract_json_object(content))
        except Exception as exc:  # noqa: BLE001 模型侧任何异常都必须降级，保证必定返回
            self.last_error = self._safe_reason(exc)
            self.degraded = True
            return self._fallback(step, question, trace, toolbox, self.last_error)

        # FR-AGENT-02：回答前必须先检索课件 —— 首轮强制从「课件检索」开始
        if not trace and decision.action != "课件检索":
            return StepDecision(
                thought=(decision.thought or "按流程先检索课件原文")
                + "\n（首轮必须先检索课件，已自动改为调用「课件检索」。）",
                action="课件检索",
                action_input={"keyword": question.strip()},
            )
        if decision.is_final:
            final_answer, source_type = resolve_final_answer(
                question,
                trace,
                decision.final_answer or "",
                decision.source_type,
                self.answer_mode,
            )
            return replace(decision, final_answer=final_answer, source_type=source_type)
        return decision

    # ---------------- Prompt 组装 ----------------
    def build_messages(
        self,
        *,
        step: int,
        question: str,
        trace: list[TraceStep],
        toolbox: ToolBox,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": build_system_prompt(toolbox, self.answer_mode)}
        ]
        # 顺序：系统提示词 → 历史（user/assistant）→ 本轮问题与 ReAct 轨迹
        messages.extend(self.history)
        messages.append(
            {
                "role": "user",
                "content": build_history_text(question, trace, step),
            }
        )
        return messages

    # ---------------- HTTP ----------------
    @property
    def endpoint(self) -> str:
        base = (self.base_url or "").strip().rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def _call_model(
        self, messages: list[dict[str, str]], timeout: float | None = None
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
            # 强制返回合法 JSON，避免长回答中的换行、反斜杠或引号导致解析失败后整段降级。
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=timeout or self.timeout, transport=self._transport) as client:
            response = client.post(self.endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
            finish_reason = choice.get("finish_reason")
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("大模型返回格式不符合 OpenAI 兼容协议") from exc
        if finish_reason == "length":
            raise ValueError("大模型输出达到 max_tokens 上限，JSON 被截断")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("大模型返回了空内容")
        return content

    # ---------------- 降级 ----------------
    def _fallback(
        self,
        step: int,
        question: str,
        trace: list[TraceStep],
        toolbox: ToolBox,
        reason: str,
    ) -> StepDecision:
        decision = self.fallback.decide(
            step=step, question=question, trace=trace, toolbox=toolbox
        )
        note = f"（大模型暂不可用，已降级为规则引擎：{reason or '未知原因'}）"
        thought = f"{decision.thought}\n{note}" if decision.thought else note
        return replace(decision, thought=thought)

    def _safe_reason(self, exc: Exception) -> str:
        text = f"{type(exc).__name__}: {exc}".strip()
        if self.api_key:
            text = text.replace(self.api_key, "***")
        return text[:200]
