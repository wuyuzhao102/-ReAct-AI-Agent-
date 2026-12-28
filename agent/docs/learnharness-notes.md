# LearnHarness 研读笔记（面向 agent 模块）

> 来源：https://github.com/amosblomqvist/learnharness（AGPL-3.0）
> 阅读材料：仓库 `README.md`、`docs/architecture.md`、`docs/teaching-methodology.md`（提纲）
> 用途：为「校园课程学习助手」的智能体模块提供设计思路参考。
> ⚠️ 只借鉴**理念与架构思路**，不复制其源码（其许可证为 AGPL-3.0，复制会带来传染性授权义务）。

## 1. 它是什么

LearnHarness 自称 **"An agent harness for learning"**，是一个「用 agent 来学习」的应用：

- **Measure → Plan → Teach → Practice** 四步：先探出你的理解边界，再排一条依赖图，一步步教，最后用变式题练到能脱口而出；
- **Think out loud**：学习者写下的思考/困惑，是 agent 判断下一步的依据，而不只是对错记录；
- **持久知识图谱**：学到的内容沉淀为「命题（proposition）+ 推理链（reasoning chain）」，每条都链接回来源会话，下一次教/练时直接读图，不用从零开始；
- **会话检索工具**：`query_sessions` / `grep_sessions` 只读地检索历史会话，供 agent 当上下文。

## 2. 与本项目（UI 设计文档已借鉴的部分）的对应

docx《05-软件用户界面设计文档》4.1 节已经把 LearnHarness 的四项思路本地化：

| LearnHarness | 本项目的改造 |
| :--- | :--- |
| 通用知识图谱（命题 + 推理链） | 「课件小节 → 知识点」树形图谱，节点可溯源到 PDF 段落 |
| Think out loud（学生写推理） | 展示 **AI 的思考轨迹**（Thought / Action / Observation） |
| Measure → Plan → Teach → Practice | 映射为「检索 → 提纲 → 练习 → 计划 → 归档」的 ReAct 循环 |
| 自备 API Key、本地存储 | 保留密钥本地化（服务端 `.env`）原则 |

## 3. 本次 agent 开发落地了什么

1. **`LLMReasoner`（大模型决策器）**：真正让大模型参与 ReAct 决策，而不是只有规则脚本。
   工具清单与参数 Schema 全部来自 `ToolBox.registry`，模型输出 `{thought, action, action_input}` 或 `{thought, final_answer}`。
2. **"invalid calls return errors the model can correct"**：LearnHarness 在工具体系里的这条原则，
   我们沿用既有循环设计来承载 —— 模型给出不存在的工具名 / 错误参数时，`ToolBox` 抛 `ToolError`，
   循环把它转成 Observation 反馈给下一轮，模型可自行纠正（新增了对应测试）。
3. **永远给得出结果**：对照 LearnHarness「失败的写入要显式暴露、不能假装成功」的思路，
   本项目需求文档 4.2 节要求「大模型不可用或超时 → 降级为规则引擎」。
   `LLMReasoner` 在网络错误 / 超时 / 输出无法解析时，于**本次请求内**永久降级到 `RuleBasedReasoner`，
   并在思考轨迹中注明原因；`ReActAgent` 增加了总超时安全阀（`AGENT_TIMEOUT_SECONDS`）。
4. **可解释轨迹**：`trace` 依然完整保留每一步 Thought / Action / Observation，对应 LearnHarness「过程可见」的目标。

## 4. 尚未借鉴 / 后续可做

| LearnHarness 的做法 | 在本项目里的价值 | 现状 |
| :--- | :--- | :--- |
| 持久知识图谱（`t_knowledge_node`） | 知识点树 + 掌握度回写 + 溯源 | 数据库设计已有表，UI 文档已有图谱页；agent 侧未开发 |
| 会话记忆检索（只读查询历史会话/笔记） | 追问时引用上次的学习产出 | 未开发（`store.memory` 目前只有课件与笔记） |
| 结构化出题 / 判分（Problem / Conclude） | 掌握度由练习结果回写，而非 AI 自评 | 现有「习题生成」仍是规则版简答题 |
| 「答案之前先探测理解边界」 | 个性化建议更有依据 | 未开发 |

> 结论：LearnHarness 对当前阶段最有用的两点是 **把推理过程显式暴露**（trace）与
> **让错误成为模型可以纠正的输入**（ToolError → Observation）。更重的图谱与会话记忆，
> 等前端「知识图谱页」进入开发时再一起设计和联调。

## 5. 回答来源策略（补充，参考 15-accuracy）

LearnHarness 的准确性片段（`src/agent/prompts/shared/15-accuracy.md`）要求的是
「不确定就核实，仍不确定就明确说明」，并没有把上传文件当成回答边界；
研究、网页搜索、模型自身的通用知识都可以参与教学，但要保证可信、可追溯，
不能把猜测包装成课件原文。

本项目据此落地了来源策略（`agent/app/answer_sources.py`）：

| 来源 `answerSource` | 含义 | 使用场景 |
| :--- | :--- | :--- |
| `courseware` | 仅依据课件原文 | 课件命中的课程问题；作业、考试、题目类问题 |
| `courseware_plus_general` | 课件原文为主，未覆盖部分用通用知识补充 | 课件部分覆盖的概念解释、直观理解 |
| `general_knowledge` | 课件未覆盖，回答为通用知识补充 | 非作业/考试类问题的背景、举例、拓展 |
| `none` | 只说明课件未覆盖，没有实质回答 | 作业/考试类无课件依据；规则引擎无法回答时 |

作业、考试、题目类问题仍要求引用课件，没有课件原文时不生成通用知识替代答案。
来源类型随最终思考步骤（`sourceType`）一起持久化，前端徽章与思考轨迹使用同一字段；
规则引擎没有通用知识源，因此未命中时仍只返回 `none` 的覆盖说明。
