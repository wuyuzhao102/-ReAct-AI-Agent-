# ☕ backend · 业务服务模块（Spring Boot）

> **负责人**：黄博成 ｜ **工作分支**：`feature/backend` ｜ **状态**：✅ 后端接口已全部实现

## 技术栈

| 项 | 选型 |
| :--- | :--- |
| 框架 | Spring Boot 3.2.5（JDK 17） |
| 持久层 | MyBatis-Plus 3.5.6 + MySQL 8.0 |
| 认证 | Spring Security + JWT（JJWT 0.12.5） |
| 接口文档 | SpringDoc OpenAPI（Swagger UI） |
| 调用 Python | Spring `RestClient`，对接 `/agent/chat` 与 `/agent/parse` |

## 已实现能力

- 用户：注册、登录、修改密码、获取当前用户，BCrypt 存储密码、JWT 鉴权。
- 课件：上传校验与落盘（`uploads/{userId}/UUID.ext`）、分页列表与筛选、详情、逻辑删除、原件下载。
- 解析：上传事务提交后异步入队调用 `/agent/parse`，回写状态后在事务内写入 `t_courseware_text` 段落，并按 `sections` 生成“课件根节点 → 小节节点”知识点树。
- 对话网关：校验 JWT、课件与历史会话归属，读取当前用户会话最近 10 条消息作为 `history` 转发 `/agent/chat`，同一事务保存用户消息、助手消息、`trace_json` 与归档笔记。
- 归档写入：Java 是笔记唯一写入方；智能体只回传归档草稿和“等待业务层保存”的观察，Java 写入 `t_note` 后把真实笔记编号回填 trace 与回答，失败时明确写“归档失败”。
- 索引恢复：提供内部只读接口 `/api/internal/agent/courseware-index`，把 `t_courseware_text` 段落交给智能体在重启后重建内存索引；支持内部令牌，本机回环可免令牌。
- 学习档案：笔记列表/详情/逻辑删除/筛选、历史会话列表/详情（支持主键、sessionId）、错题列表与手动录入；错题支持显式指定知识点或按题目自动匹配知识点，并沿父链更新 `mastery_level`、`accuracy`。
- 知识图谱：返回真实 `parentId` 树结构、`section` 来源小节、每个节点及祖先汇总的 `wrongCount`、`questionCount`、`wrongQuestions` 与掌握度；当前只有错题记录，有错题节点为薄弱（1）、正确率 0，未涉及节点为 0。
- 公共能力：统一响应、错误码、异常处理、分页、当前用户上下文、归属校验、CORS、OpenAPI、MyBatis-Plus 分页与防全表更新插件。
- 8 张业务表建表脚本与 130 个单元测试。

## 目录结构

```text
backend/
├── pom.xml
├── sql/
│   ├── schema.sql              # 8 张业务表 DDL
│   └── .gitignore              # 允许 schema.sql 入库
└── src/
    ├── main/java/com/coursemate/
    │   ├── CoursemateApplication.java
    │   ├── common/             # 响应、异常、上下文、安全工具、健康检查
    │   ├── config/             # Security、JWT、异步、MyBatis-Plus、OpenAPI
    │   ├── integration/agent/  # 智能体 HTTP 客户端与契约 DTO
    │   ├── user/               # 注册、登录、改密、当前用户
    │   ├── courseware/         # 课件管理、异步解析回写
    │   ├── chat/               # 对话网关、会话与消息
    │   ├── archive/            # 笔记、会话、错题
    │   └── graph/              # 知识图谱节点
    ├── main/resources/
    │   ├── application.yml
    │   └── application-local.yml.example
    └── test/java/com/coursemate/
```

## 启动方式

1. 确认 JDK 17、Maven 3.9+、MySQL 8.0 可用；智能体服务默认地址为 `http://localhost:8000`。
2. 如使用本地配置，复制 `src/main/resources/application-local.yml.example` 为 `application-local.yml`，填写数据库密码与 JWT 密钥。
3. 环境变量方式（PowerShell 示例）：

```powershell
$env:DB_URL = "jdbc:mysql://localhost:3306/coursemate?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true"
$env:DB_USERNAME = "root"
$env:DB_PASSWORD = "你的数据库密码"
$env:JWT_SECRET = "至少32个字节的随机密钥"
$env:AGENT_BASE_URL = "http://localhost:8000"
$env:UPLOAD_ROOT = "uploads"
$env:INTERNAL_API_TOKEN = "与 agent/.env 相同的内部令牌"
mvn spring-boot:run
```

`JWT_SECRET` 至少 32 个字节；未配置时生成本次进程临时密钥并在日志中提醒，重启后旧令牌失效。真实密钥不要提交到仓库。

## 接口清单

| 方法 | 路径 | 鉴权 | 说明 |
| :--- | :--- | :--- | :--- |
| POST | `/api/auth/register` | 公开 | 注册，返回 userId |
| POST | `/api/auth/login` | 公开 | 登录，返回 `token`、`displayName`、`userId`、`username` |
| POST | `/api/auth/password` | JWT | 修改密码 |
| GET | `/api/auth/me` | JWT | 当前用户信息 |
| POST | `/api/courseware/upload` | JWT | multipart 上传课件，返回解析中元数据 |
| GET | `/api/courseware/list` | JWT | 分页列表，支持 `courseName`、`parseStatus`、`keyword` |
| GET | `/api/courseware/{id}` | JWT | 课件详情与解析状态 |
| DELETE | `/api/courseware/{id}` | JWT | 逻辑删除本人课件 |
| GET | `/api/courseware/{id}/download` | JWT | 下载本人课件原件 |
| POST | `/api/chat/send` | JWT | 转发智能体，保存会话消息并返回回答与 trace |
| GET | `/api/archive/notes` | JWT | 笔记分页列表，支持关键词、课件、时间范围 |
| GET | `/api/archive/notes/{id}` | JWT | 笔记详情与来源溯源 |
| DELETE | `/api/archive/notes/{id}` | JWT | 逻辑删除笔记 |
| GET | `/api/archive/sessions` | JWT | 历史会话分页列表 |
| GET | `/api/archive/sessions/{id}` | JWT | 会话详情，支持数据库主键或 sessionId |
| GET | `/api/archive/wrong-questions` | JWT | 错题分页列表与筛选 |
| POST | `/api/archive/wrong-questions` | JWT | 手动录入错题 |
| GET | `/api/graph/nodes` | JWT | 知识点节点列表，可带 `coursewareId` |
| GET | `/api/internal/agent/courseware-index` | 内部 | 智能体只读索引快照，按 `userId` 返回已解析段落 |
| GET | `/api/health` | 公开 | 健康检查 |
| GET | `/swagger-ui.html` | 公开 | Swagger UI |
| GET | `/v3/api-docs` | 公开 | OpenAPI JSON |

除注册、登录与公开路径外，其余请求均需 `Authorization: Bearer <token>`；请求体中的 `userId` 不作为身份依据，统一取自 JWT。

## 验证方式

```powershell
mvn test
mvn spring-boot:run
curl.exe http://localhost:8080/api/health
```

当前 130 个单元测试全部通过。临时 MySQL + 智能体桩完成 71 项后端链路检查；另用真实 FastAPI 智能体完成 20 项联合检查，覆盖上传解析、段落落库、归档真实编号回填以及“重启智能体后从业务层恢复索引并继续检索”。

## 数据库

- 建表脚本在 `sql/schema.sql`，创建 `coursemate` 库与 8 张业务表。
- `t_conversation` 增加 `session_id` 唯一字段，用于承接前端会话编号（UUID）并与数据库主键对应；历史会话仍可通过主键继续对话。
- 解析成功时用 `paragraphs` 重建 `t_courseware_text`，并按 `sections` 维护 `t_knowledge_node` 的课件根节点与小节子节点；重复解析复用已存在节点，保留错题关联和掌握度。
- `t_wrong_question` 增加 `knowledge_node_id` 外键；错题录入后关联小节（匹配不到时挂根节点），节点和祖先节点更新为薄弱、正确率 0。已有数据库执行一次 `sql/migration_knowledge_graph.sql`，全新数据库直接用 `sql/schema.sql`；后端启动时也会检查该列并在缺失时自动补齐，避免旧库漏迁移导致图谱/错题接口报 `Unknown column 'knowledge_node_id'`。
- 当前只有错题数据源，因此掌握度只区分“未涉及 / 薄弱”；“已掌握”需要后续答对记录来源，后端字段与图谱返回已预留支持。
- 本机联调使用临时 MySQL 5.7 实例；项目目标版本为 MySQL 8.0，部署前需在 8.0 环境复验建表与接口。

## 后续联调

- 真实 FastAPI 智能体已完成 `/agent/parse`、`/agent/chat`、索引恢复与归档回填联调。
- 在 MySQL 8.0 环境复验 DDL 与全部接口。
- 前后端走查与最终验收。

## 开发前必读

- [团队协作规范](../docs/01-团队协作规范.md)
- [开发环境与接口约定](../docs/03-开发环境与接口约定.md)

## 提醒

- `application-local.yml` 已由根目录 `.gitignore` 屏蔽，不要提交。
- 表结构改动要同步更新 `sql/schema.sql` 并在群里通知。
