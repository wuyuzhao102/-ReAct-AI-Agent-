# ☕ backend · 业务服务模块（Spring Boot）

> **负责人**：黄博成 ｜ **工作分支**：`feature/backend` ｜ **状态**：🚧 基础骨架已搭建，业务模块待开发

## 技术栈

| 项 | 选型 |
| :--- | :--- |
| 框架 | Spring Boot 3.2.5（JDK 17） |
| 持久层 | MyBatis-Plus 3.5.6 + MySQL 8.0 |
| 认证 | Spring Security + JWT（JJWT 0.12.5） |
| 接口文档 | SpringDoc OpenAPI（Swagger UI） |
| 调用 Python | Spring Boot HTTP 客户端，后续在 `chat` 模块接入 |

## 当前骨架范围

- Maven 工程、启动类、`application.yml` 与本地配置示例。
- 统一响应体、分页结构与错误码；全局异常处理。
- JWT 签发/校验、安全过滤器、无状态 Security 配置、BCrypt 密码编码器。
- 当前用户上下文、资源归属校验、分页参数规整。
- MyBatis-Plus 分页与全表更新/删除拦截、CORS、OpenAPI 基础配置。
- `user`、`courseware`、`chat`、`archive` 四个业务包占位。
- 8 张业务表建表脚本与 17 个单元测试。

尚未实现的业务接口包括注册、登录、课件上传、对话转发与档案查询，后续按小功能逐个补齐。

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
    │   ├── user/               # 用户模块（待实现）
    │   ├── courseware/         # 课件模块（待实现）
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

## 当前可访问接口

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| GET | `/api/health` | 服务状态、服务标识与版本，免鉴权 |
| GET | `/swagger-ui.html` | Swagger UI，免鉴权 |
| GET | `/v3/api-docs` | OpenAPI JSON，免鉴权 |

除注册、登录占位路径与上述公开路径外，其余请求默认需要 `Authorization: Bearer <token>`。

## 验证方式

```powershell
mvn test
mvn spring-boot:run
curl.exe http://localhost:8080/api/health
```

健康检查应返回统一结构：

```json
{"code":0,"message":"ok","data":{"status":"ok","service":"coursemate-backend","version":"0.1.0"}}
```

## 数据库

建表脚本在 `sql/schema.sql`，按详细设计 v3 第八章创建 `coursemate` 库与 8 张业务表。该脚本已在本机临时 MySQL 实例执行校验；项目目标版本仍为 MySQL 8.0。

## 下一步

按「注册 → 登录 → 修改密码 → 获取当前用户」顺序实现用户模块，每完成一个小功能即补测试并运行验证。

## 开发前必读

- [团队协作规范](../docs/01-团队协作规范.md)
- [开发环境与接口约定](../docs/03-开发环境与接口约定.md)

## 提醒

- `application-local.yml` 已由根目录 `.gitignore` 屏蔽，不要提交。
- 表结构改动要同步更新 `sql/schema.sql` 并在群里通知。
