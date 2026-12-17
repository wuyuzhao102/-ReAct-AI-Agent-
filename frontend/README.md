# 🖥️ frontend · 前端模块（Vue 3）

> **负责人**：朱斌 ｜ **工作分支**：`feature/frontend` ｜ **状态**：✅ 前端第一版已完成

## 技术栈

| 项 | 选型 |
| :--- | :--- |
| 框架 | Vue 3（组合式 API `<script setup>`）+ Vite |
| UI 库 | Element Plus |
| 路由 / 状态 | Vue Router + Pinia |
| 请求 | Axios（统一 `/api` 前缀 + JWT 注入 + 401 拦截） |
| Markdown 渲染 | markdown-it + KaTeX（数学公式） |
| 测试 | Vitest + @vue/test-utils + jsdom + Playwright |

## 页面

| 页面 | 路由 | 主要功能 |
| :--- | :--- | :--- |
| 登录 / 注册 | `/login` | 表单校验、JWT 保存、登录错误提示 |
| 课件管理 | `/courseware` | 拖拽上传、解析状态轮询、分页筛选、查看/下载/删除 |
| AI 对话 | `/chat` | 消息气泡、Markdown/公式渲染、思考轨迹折叠、上下文统计、未完成态提示 |
| 学习档案 | `/archive` | 笔记 / 历史对话 / 错题本三分类、主从布局、筛选分页、Markdown 导出、错题录入 |
| 知识图谱 | `/graph` | 树形布局、节点缩放、掌握度配色、节点详情、一键提问跳转 |

## 运行与验证

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173，/api 代理到 8080
npm run build      # 生产构建
npm test           # 单元测试
```

本地没有后端服务时，可用接口桩完整走查页面（只用演示数据，不进入生产构建）：

```bash
npm run mock       # 启动 8080 端口的本地接口桩
npm run dev        # 另开终端启动前端
npm run walkthrough  # 用本机 Edge 无头浏览器走查主要流程并截图到 _share/walkthrough
```

## 目录

```text
frontend/
├── index.html
├── package.json
├── vite.config.js          # /api 代理到 8080，测试配置
├── public/favicon.svg
├── scripts/                # 本地接口桩与浏览器走查脚本
└── src/
    ├── main.js
    ├── App.vue
    ├── api/                # 接口封装与统一错误处理
    ├── components/         # 主框架、Markdown、轨迹、状态标签等
    ├── router/             # 路由与登录守卫
    ├── stores/             # 用户、会话状态
    ├── styles/             # 设计令牌与基础样式
    ├── utils/              # 渲染、归一化、图谱布局、表单整理等
    └── views/              # 五个页面
```

## 接口约定

- 前端只调用 Java 业务层的 `/api/**`，不直连 Python 智能体服务。
- 统一返回体为 `{ code, message, data }`，`code === 0` 表示成功；`1001 / 1003` 会清理本地登录态并跳回登录页。
- 对话请求只提交 `sessionId / coursewareId / question`，`userId` 由后端从 JWT 解析。
- 知识图谱接口：`GET /api/graph/nodes?coursewareId=`，响应 `data.list` 为节点数组。
- 任何 API Key、密码、Token 都不进前端源码。

## 开发前必读

- [团队协作规范](../docs/01-团队协作规范.md)
- [开发环境与接口约定](../docs/03-开发环境与接口约定.md)
