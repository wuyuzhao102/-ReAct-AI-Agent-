# ☕ backend · 业务服务模块（Spring Boot）

> **负责人**：黄博成 ｜ **工作分支**：`feature/backend` ｜ **状态**：🚧 基础骨架、用户模块与课件管理已完成

## 技术栈

| 项 | 选型 |
| :--- | :--- |
| 框架 | Spring Boot 3.2.5（JDK 17） |
| 持久层 | MyBatis-Plus 3.5.6 + MySQL 8.0 |
| 认证 | Spring Security + JWT（JJWT 0.12.5） |
| 接口文档 | SpringDoc OpenAPI（Swagger UI） |
| 调用 Python | Spring Boot HTTP 客户端，后续在 `chat` 模块接入 |

## 当前已完成

- Maven 工程、启动类、`application.yml` 与本地配置示例。
- 统一响应体、分页结构与错误码；全局异常处理。
- JWT 签发/校验、安全过滤器、无状态 Security 配置、BCrypt 密码编码器。
- 当前用户上下文、资源归属校验、分页参数规整。
- MyBatis-Plus 分页与全表更新/删除拦截、CORS、OpenAPI 基础配置。
- 用户模块：注册、登录、修改密码、获取当前用户。
- 课件管理模块：上传校验与落盘（`uploads/{userId}/UUID.ext`）、按用户隔离的分页列表（课程名/解析状态/文件名筛选）、详情、逻辑删除、原件下载。
- 8 张业务表建表脚本与 62 个单元测试。

课件解析触发（智能体 `/agent/parse` 回写解析状态）、对话转发与学习档案尚未实现，后续按小功能逐个补齐。

## 目录结构

```text
backend/
├── pom.xml
├── sql/
│   ├── schema.sql              # 8 张业务表 DDL（依据详细设计 v3 第八章）
│   └── .gitignore              # 允许 schema.sql 入库
└── src/
    ├── main/java/com/coursemate/
    │   ├── CoursemateApplication.java
    │   ├── common/             # 响应、异常、上下文、安全工具、健康检查
    │   ├── config/             # Security、JWT、MyBatis-Plus、OpenAPI
    │   ├── user/               # 用户模块：注册、登录、改密、当前用户
    │   ├── courseware/         # 课件模块：上传校验、列表、详情、删除、下载
    │   ├── chat/               # 对话网关（待实现）
    │   └── archive/            # 学习档案（待实现）
    ├── main/resources/
    │   ├── application.yml
    │   └── application-local.yml.example
    └── test/java/com/coursemate/
```

## 启动方式

1. 确认 JDK 17、Maven 3.9+ 可用，并准备 MySQL 8.0。
2. 如使用本地数据库，复制 `src/main/resources/application-local.yml.example` 为 `application-local.yml`，填写数据库密码和 JWT 密钥。
3. 环境变量方式（PowerShell 示例）：

```powershell
$env:DB_URL = "jdbc:mysql://localhost:3306/coursemate?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true"
$env:DB_USERNAME = "root"
$env:DB_PASSWORD = "你的数据库密码"
$env:JWT_SECRET = "至少32个字节的随机密钥"
mvn spring-boot:run
```

`JWT_SECRET` 至少 32 个字节；骨架在未配置时会生成本次进程临时密钥并在日志中提醒，重启后旧令牌失效。真实密钥不要提交到仓库。

## 接口清单

| 方法 | 路径 | 鉴权 | 说明 |
| :--- | :--- | :--- | :--- |
| POST | `/api/auth/register` | 公开 | 注册：`username`、`password`、`displayName`，返回 userId |
| POST | `/api/auth/login` | 公开 | 登录：返回 `token`、`displayName`、`userId`、`username` |
| POST | `/api/auth/password` | JWT | 修改密码：`oldPassword`、`newPassword` |
| GET | `/api/auth/me` | JWT | 当前用户：`id`、`username`、`displayName` |
| POST | `/api/courseware/upload` | JWT | multipart 上传课件：`file`、`courseName`（可选），返回课件元数据（初始 `parseStatus=0`） |
| GET | `/api/courseware/list` | JWT | 分页列表：`page`、`size`、`courseName`、`parseStatus`、`keyword`，按上传时间倒序 |
| GET | `/api/courseware/{id}` | JWT | 课件详情（校验归属） |
| DELETE | `/api/courseware/{id}` | JWT | 逻辑删除本人课件 |
| GET | `/api/courseware/{id}/download` | JWT | 以附件形式下载本人课件原件 |
| GET | `/api/health` | 公开 | 服务状态、服务标识与版本 |
| GET | `/swagger-ui.html` | 公开 | Swagger UI |
| GET | `/v3/api-docs` | 公开 | OpenAPI JSON |

除注册、登录与上述公开路径外，其余请求默认需要 `Authorization: Bearer <token>`。

## 验证方式

```powershell
mvn test
mvn spring-boot:run
curl.exe http://localhost:8080/api/health
```

当前 62 个单元测试全部通过；用户模块另外在临时 MySQL 实例上完成注册、重复注册、登录、错误密码、修改密码、令牌校验与当前用户等 25 项联调检查。

课件上传默认保存在项目运行目录下的 `uploads/{userId}/`，可通过环境变量 `UPLOAD_ROOT` 或 `app.upload.root` 调整；该目录已被 `.gitignore` 忽略。

## 数据库

建表脚本在 `sql/schema.sql`，按详细设计 v3 第八章创建 `coursemate` 库与 8 张业务表。本机联调使用临时 MySQL 5.7 实例执行；项目目标版本为 MySQL 8.0，部署前需在 8.0 环境复验建表与接口。

## 下一步

1. 接入智能体解析服务：上传后异步调用 `/agent/parse`，由解析服务回写 `parse_status`、`parse_message`、`char_count`。
2. 实现对话网关（`/api/chat` 转发 `/agent/chat`，会话与消息落库）。
3. 实现学习档案模块（笔记、历史对话、错题）。

## 开发前必读

- [团队协作规范](../docs/01-团队协作规范.md)
- [开发环境与接口约定](../docs/03-开发环境与接口约定.md)

## 提醒

- `application-local.yml` 已由根目录 `.gitignore` 屏蔽，不要提交。
- 表结构改动要同步更新 `sql/schema.sql` 并在群里通知。
