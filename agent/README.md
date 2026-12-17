# 🐍 agent · Python 智能体模块（ReAct Agent）

> **负责人**：成员 3 ｜ **工作分支**：`feature/agent` ｜ **状态**：🚧 开发中（规则 + 大模型双决策器、课件解析已就绪）
> 🔥 **这是本项目的核心亮点模块**，也是答辩时最容易被追问的部分。

## 技术栈

| 项 | 选型 |
| :--- | :--- |
| Web 框架 | FastAPI + Uvicorn |
| Agent 框架 | LangChain（ReAct Agent） |
| 文档解析 | PyPDF（PDF）、python-docx（.docx）、olefile（旧版 .doc） |
| 大模型 | DeepSeek / 通义千问（OpenAI 兼容接口） |
| 文本检索 | 先用简单关键词 / TF-IDF，后期可升级向量检索 |
| 配置 | `.env` + python-dotenv |

## 核心：ReAct 循环

```text
用户问题
   ↓
┌──────────────────────────────────────────────┐
│ Thought：我现在还缺什么信息？下一步调用哪个工具？ │
│    ↓                                          │
│ Action：调用工具（最多 8 轮）                   │
│    ↓                                          │
│ Observation：拿到真实结果（课件原文/题目/计划）   │
└──────────────────────────────────────────────┘
   ↓ 任务完成
输出 Markdown + trace（Thought/Action/Observation 轨迹）
```

## 四个工具

| 工具函数 | 作用 | 关键参数 |
| :--- | :--- | :--- |
| `课件检索` | 在用户课件的文本索引中检索知识点 | `keyword`、`courseware_id` |
| `习题生成` | 基于课件原文生成练习题与解析 | `context`、`count`、`difficulty` |
| `备考计划` | 按考试时间与薄弱点排备考计划 | `exam_date`、`weak_points` |
| `笔记归档` | 把产出归档进学习档案 | `title`、`content` |

## 防死循环设计（必做）

1. **最大轮次上限**：默认 8 轮，超出强制收敛输出。
2. **重复调用打断**：同一「工具 + 参数」重复时**先查重、再执行**，重复的那次不会真正调用工具（避免重复归档等副作用）。
3. **工具失败重试上限**：同一工具连续失败 2 次即跳过并说明原因，让模型换其它工具或直接回答。
4. **超时保护**：单次对话总时长默认 30 秒（`AGENT_TIMEOUT_SECONDS`）；每轮决策前检查剩余时间并传给决策器，大模型调用按剩余时间收紧超时，决策返回后再复查一次——决策本身耗时过久时不再执行工具，直接带已有轨迹中止。

## 目录结构（✅ 已实现 ／ ⏳ 规划中）

```text
agent/
├── requirements.txt              # ✅ 依赖
├── .env.example                  # ✅ 环境变量示例（真 Key 放本地 .env）
├── pytest.ini                    # ✅ 测试配置
├── app/
│   ├── main.py                   # ✅ FastAPI 入口（/、/health、/agent/tools、/agent/chat、/agent/parse）
│   ├── config.py                 # ✅ 配置（环境变量 / .env）
│   ├── schemas.py                # ✅ 与 Java 层的数据契约
│   ├── parsers/
│   │   ├── cleaner.py            # ✅ 课件文本清洗
│   │   ├── extractor.py          # ✅ PDF / Word 文本提取（pypdf / python-docx / olefile）
│   │   ├── sections.py           # ✅ 小节 / 段落切分（解析与出题共用）
│   │   └── pipeline.py           # ✅ 解析流程：解析 → 清洗 → 分节 → 写入检索索引
│   ├── store/
│   │   └── memory.py             # ✅ 内存数据层（接 MySQL 后替换）
│   ├── tools/
│   │   ├── base.py               # ✅ 工具定义与注册表
│   │   ├── box.py                # ✅ 按用户绑定工具箱
│   │   ├── courseware.py         # ✅ 工具①课件检索
│   │   ├── exercise.py           # ✅ 工具②出题（规则版）
│   │   ├── plan.py               # ✅ 工具③备考计划
│   │   └── archive.py            # ✅ 工具④笔记归档
│   └── react/
│       ├── agent.py              # ✅ ReAct 循环 + 安全阀（含总超时）
│       ├── reasoner.py           # ✅ 规则决策器（无 Key / 降级时使用）
│       ├── llm_reasoner.py       # ✅ 大模型决策器（OpenAI 兼容接口 + 自动降级）
│       └── types.py              # ✅ 决策数据结构
└── tests/
    ├── test_api.py               # ✅ 接口契约
    ├── test_tools.py             # ✅ 四个工具
    ├── test_react_loop.py        # ✅ 循环与安全阀
    ├── test_llm_reasoner.py      # ✅ 大模型决策器（离线 Mock）
    ├── test_parse.py             # ✅ 课件解析接口（PDF/Word、失败原因、用户隔离）
    ├── test_sections.py          # ✅ 小节与段落切分
    └── test_cleaner.py           # ✅ 文本清洗
```

## ReAct 循环怎么跑

```
用户提问
  ↓
ReActAgent 循环（最多 max_react_steps 轮，单次对话总超时 agent_timeout_seconds）
  ├─ Reasoner.decide()  →  Thought + Action / 最终答案
  ├─ ToolBox 执行工具    →  Observation
  └─ 安全阀：轮次上限 / 重复调用打断 / 工具异常转观察 / 总超时 / 必定返回
  ↓
ChatResponse { answer(Markdown), trace[思考轨迹], finished }
```

`trace` 是答辩亮点：前端可以把每一步 Thought / Action / Observation 展开给学生看。

**两个决策器，同一套循环与工具**：

| 决策器 | 什么时候用 | 说明 |
| :--- | :--- | :--- |
| `RuleBasedReasoner` | 没配 `LLM_API_KEY`；或大模型调用失败时 | 不依赖网络，固定走 检索 → 出题 →（有日期则）排计划 → 归档 → 总结 |
| `LLMReasoner` | 配了 `LLM_API_KEY`（DeepSeek / 通义千问等 OpenAI 兼容接口） | 把工具清单与 Schema 塞进 prompt，让模型输出 `{thought, action, action_input}` 或 `{thought, final_answer}` |

`LLMReasoner` 的容错（对应需求「大模型不可用或超时 → 降级为规则引擎」）：

- 首轮强制调用「课件检索」（FR-AGENT-02），模型想直接回答也会被拉回检索；
- 模型给出不存在的工具 / 错误参数 → 照常返回给循环，由循环转成 Observation，模型下一轮自行纠正；
- 网络错误 / 非 2xx / 超时 / JSON 解析失败 → 本次请求内**永久降级**为规则引擎，并在 trace 的思考里标注原因；
- 超时：单次模型调用 `LLM_TIMEOUT_SECONDS`（默认 30s），整次对话 `AGENT_TIMEOUT_SECONDS`（默认 30s，到点带已有轨迹中止；大模型调用按剩余时间收紧超时）。
- 真实 DeepSeek 实测（5 次完整对话、平均约 2.8 次模型调用）：平均 5.16s、最大 7.38s，满足 NFR-01「单次对话 ≤ 20s」。

相关设计思路记录见 [docs/learnharness-notes.md](docs/learnharness-notes.md)（借鉴 LearnHarness，「过程可见 + 错误可纠正」）。

## 课件解析（POST /agent/parse）

上传课件后由 Java 业务层异步调用，把 PDF / Word 提取成可检索文本并写入该用户的索引。

**请求（camelCase，与 Java 一致）**

```json
{
  "coursewareId": 101,
  "userId": 7,
  "filePath": "7/9f1c...pdf",
  "fileName": "高等数学.pdf"
}
```

- `filePath` 为相对路径时以 `UPLOAD_ROOT`（默认 `uploads`）为基准；也接受绝对路径。相对路径禁止跳出根目录。
- 支持 `.pdf`（pypdf）、`.docx`（python-docx）与旧版 `.doc`（olefile 解析 Word 97-2003 片段表）；加密文档、损坏文件、Word 95 及更早版本返回可读失败原因。

**响应**（解析失败同样返回 200，用 `parseStatus` 区分）

```json
{
  "coursewareId": 101,
  "parseStatus": 1,
  "parseMessage": null,
  "charCount": 2345,
  "indexed": true,
  "finished": true,
  "sections": ["1.1 极限的定义", "1.2 两个重要极限"],
  "paragraphs": [
    {"seq": 1, "section": "1.1 极限的定义", "content": "设函数 f(x) 在点 x0 ……"}
  ]
}
```

- `parseStatus`：`1` 已完成 / `2` 解析失败（`parseMessage` 为中文原因，如「未提取到文字（疑似扫描件）」）。
- `sections`：按出现顺序去重的课件小节标题；`paragraphs`：按小节切好的段落（`seq` 从 1 开始）。
  业务层可用 `paragraphs` 写入 `t_courseware_text`、用 `sections` 生成 `t_knowledge_node` 子节点（当前后端仅写了根节点）。
- 解析成功后文本进入内存索引，`课件检索` 工具按 `userId` 隔离，只能检索到本人课件；检索结果的引用行会带上小节名。

**移除索引：`DELETE /agent/courseware/{coursewareId}?userId=7`**

课件被逻辑删除后由 Java 业务层调用，移除内存索引中的课件文本（只能移除本人的），后续检索不再命中。

```json
{"coursewareId": 130, "removed": true, "finished": true}
```

`removed=false` 表示索引里本来没有这份课件（或归属不匹配），重复调用是安全的。


## 本地运行（VS Code）

### 1. 虚拟环境（已建好，路径 `agent/.venv`）

```powershell
# 如果 .venv 被删了，重新建（注意用 --without-pip，本机 ensurepip 不可用）
D:\python\python.exe -m venv --without-pip .venv
D:\python\python.exe -m pip --python .venv\Scripts\python.exe install -r requirements.txt
```

### 2. 配 Key

```powershell
copy .env.example .env
# 然后编辑 .env，把 LLM_API_KEY 换成自己的（DeepSeek 或通义千问）
```

### 3. 启动

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

打开 http://localhost:8000/docs 能看到自动生成的接口文档。

### 4. 测试

```powershell
.venv\Scripts\python.exe -m pytest
```

### 5. VS Code 里更省事

- 仓库根目录已提交 `.vscode/settings.json`、`launch.json`、`extensions.json`
- 首次打开会提示 **安装推荐扩展**，点安装即可（Python、Pylance、Vue、Java、GitLens…）
- 按 **F5** 选 `🐍 Agent 服务 (FastAPI :8000)` 就能断点调试
- 测试面板（烧瓶图标）里可以直接点运行，不用敲命令

> ⚠️ 环境说明：本机 Python 是 **3.14**，`venv` 自带 pip 的引导（ensurepip）在这台机器上不可用，
> 所以要用上面的 `--without-pip` + 基础 pip 的方式建环境。其他同学如果是 3.11/3.12 直接用 `python -m venv .venv` 即可。


## 开发前必读

- [团队协作规范](../docs/01-团队协作规范.md)
- [开发环境与接口约定](../docs/03-开发环境与接口约定.md)

## 提醒

- `.env` 存 API Key，**已被 `.gitignore` 屏蔽，绝不提交**；仓库只提交 `.env.example`。
- 课件 PDF 不进仓库（原创课件有版权，且体积大）。
- 每次改 Prompt 后，把「输入 → trace → 输出」贴到 PR 里，方便对比效果。
