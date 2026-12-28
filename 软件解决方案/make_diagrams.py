# -*- coding: utf-8 -*-
"""生成「学程」软件解决方案的三张草图（PNG）。"""
import math
from PIL import Image, ImageDraw, ImageFont

OUT = r"F:\agent\软件解决方案"
FB = r"C:\Windows\Fonts\msyhbd.ttc"
FR = r"C:\Windows\Fonts\msyh.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FB if bold else FR, size)


def wrap(d, text, ft, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            if d.textlength(cur + ch, font=ft) <= max_w or cur == "":
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines


def cbox(d, xy, title, sub="", fill="#EFF6FF", outline="#60A5FA", tsize=21, ssize=15,
         tcolor="#12305B", scolor="#3F4A5A", radius=12, width=2, pad=14):
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)
    tf, sf = font(tsize, True), font(ssize)
    tl = wrap(d, title, tf, x1 - x0 - 2 * pad)
    sl = wrap(d, sub, sf, x1 - x0 - 2 * pad) if sub else []
    th, sh = tsize + 9, ssize + 8
    total = len(tl) * th + (6 + len(sl) * sh if sl else 0)
    y = y0 + ((y1 - y0) - total) // 2
    for line in tl:
        w = d.textlength(line, font=tf)
        d.text((x0 + (x1 - x0 - w) / 2, y), line, font=tf, fill=tcolor)
        y += th
    if sl:
        y += 6
    for line in sl:
        w = d.textlength(line, font=sf)
        d.text((x0 + (x1 - x0 - w) / 2, y), line, font=sf, fill=scolor)
        y += sh


def headline(d, W, title, subtitle):
    tf, sf = font(34, True), font(19)
    w = d.textlength(title, font=tf)
    d.text(((W - w) / 2, 24), title, font=tf, fill="#0F172A")
    w = d.textlength(subtitle, font=sf)
    d.text(((W - w) / 2, 78), subtitle, font=sf, fill="#64748B")


def band(d, y0, y1, label, strip="#1E3A8A", fill="#F8FAFC"):
    x0, x1 = 40, 1760
    d.rounded_rectangle((x0, y0, x1, y1), radius=16, fill=fill, outline="#CBD5E1", width=2)
    d.rounded_rectangle((x0, y0, 152, y1), radius=16, fill=strip)
    d.rectangle((132, y0 + 2, 152, y1 - 2), fill=strip)
    ft = font(21, True)
    chars = [c for c in label if c != " "]
    step = 27
    yy = y0 + ((y1 - y0) - len(chars) * step) // 2
    for c in chars:
        w = d.textlength(c, font=ft)
        d.text((x0 + (112 - w) / 2, yy), c, font=ft, fill="#FFFFFF")
        yy += step


def arrow(d, p0, p1, color="#475569", width=3, dash=False, head=10):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    ex, ey = x1 - ux * head, y1 - uy * head
    if dash:
        segL = math.hypot(ex - x0, ey - y0)
        pos = 0.0
        while pos < segL:
            a, b = pos, min(pos + 12, segL)
            d.line([(x0 + ux * a, y0 + uy * a), (x0 + ux * b, y0 + uy * b)], fill=color, width=width)
            pos += 18
    else:
        d.line([(x0, y0), (ex, ey)], fill=color, width=width)
    px, py = -uy, ux
    hw = head * 0.55
    d.polygon([(x1, y1),
               (x1 - ux * head + px * hw, y1 - uy * head + py * hw),
               (x1 - ux * head - px * hw, y1 - uy * head - py * hw)], fill=color)


def col_x(start, width, gap, i):
    return start + i * (width + gap)


# ============ 图 1：整体架构 ============
def fig_arch():
    W, H = 1800, 1260
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    headline(d, W, "「学程」软件整体架构与外部系统交互草图",
             "分层架构 · 技术组件 · 第三方系统（实线：内部请求/数据流；说明见文档第 3、6 章）")

    # 终端层
    band(d, 110, 240, "终端层", strip="#4F46E5", fill="#F5F7FF")
    for i, (t, s) in enumerate([
        ("PC Web 浏览器", "Vue3 响应式页面（主操作端）\n上传资料 · 检索 · 问答 · 任务管理"),
        ("手机 H5 浏览器", "同一套响应式页面（免安装）\n查看任务 · 快速提问 · 勾选完成"),
        ("手机系统日历", "订阅 ICS 链接\n接收 DDL 提醒，无需打开软件"),
    ]):
        x = col_x(170, 510, 20, i)
        cbox(d, (x, 122, x + 510, 228), t, s, fill="#FFFFFF", outline="#818CF8", tsize=20, ssize=15,
             tcolor="#312E81")

    # 接入层
    band(d, 270, 372, "接入层", strip="#4338CA", fill="#F5F7FF")
    cbox(d, (170, 282, 945, 360), "Nginx（HTTPS / 反向代理 / 静态资源）",
         "TLS 终止 · 前端静态文件 · 转发到后端服务", fill="#FFFFFF", outline="#818CF8", tsize=20, ssize=15,
         tcolor="#312E81")
    cbox(d, (965, 282, 1740, 360), "API 网关（Spring Cloud Gateway）",
         "JWT 鉴权 · 限流 60 req/min/用户 · 统一错误码 · 请求日志脱敏", fill="#FFFFFF", outline="#818CF8",
         tsize=20, ssize=15, tcolor="#312E81")
    arrow(d, (945, 321), (965, 321), color="#4F46E5")

    # 应用服务层
    band(d, 402, 602, "应用服务层", strip="#0E7490", fill="#F0FDFA")
    mods = [
        ("课表与任务服务", "课表导入 · 统一任务模型\nDDL 计算 · 状态流转"),
        ("资料中心服务", "上传 · 解析任务调度\n目录 · 检索 · 原文定位"),
        ("可信答疑服务", "RAG 编排 · 引用校验\n未命中提示 · 反馈记录"),
        ("学习档案服务", "问答/检索历史 · 错题\n复习计划（间隔重复）"),
        ("提醒与日历服务", "提醒规则 · 邮件通知\nICS 订阅 · 应用内消息"),
        ("身份与账户服务", "CAS/OIDC 登录 · 学号绑定\nJWT 会话 · 隐私与注销"),
    ]
    cx_app = []
    for i, (t, s) in enumerate(mods):
        x = col_x(170, 250, 14, i)
        cx_app.append(x + 125)
        cbox(d, (x, 416, x + 250, 588), t, s, fill="#FFFFFF", outline="#2DD4BF", tsize=19, ssize=14,
             tcolor="#134E4A", pad=10)

    # AI 与数据层
    band(d, 632, 1000, "AI与数据层", strip="#15803D", fill="#F0FDF4")
    d.text((170, 642), "资料入库与问答链路（AI 处理）", font=font(16, True), fill="#166534")
    ai = [
        ("文档解析", "PyMuPDF · python-docx/pptx\n提取文本、目录与页码"),
        ("切片与向量化", "按章节 + 页切 500~800 token\nbge-m3 生成向量"),
        ("混合检索", "向量 Top-20 + BM25 Top-20\n去重 + 重排取 Top-5"),
        ("RAG 生成", "仅依据检索片段作答\n引用校验 · 未命中提示"),
    ]
    ai_x = []
    for i, (t, s) in enumerate(ai):
        x = col_x(170, 379, 18, i)
        ai_x.append((x, x + 379))
        cbox(d, (x, 678, x + 379, 800), t, s, fill="#FFFFFF", outline="#4ADE80", tsize=20, ssize=14,
             tcolor="#14532D")
        if i < 3:
            arrow(d, (x + 379, 739), (x + 379 + 18, 739), color="#16A34A")
    d.text((170, 822), "数据存储层", font=font(16, True), fill="#166534")
    store = [
        ("PostgreSQL 16 + pgvector", "业务数据：用户 · 课程 · 任务 · 切片 · 问答记录\n向量索引：knowledge_chunk.embedding"),
        ("Redis 7", "会话与热点缓存 · 解析任务队列\n提醒待发队列 · 接口限流计数"),
        ("MinIO 对象存储（S3 协议）", "课件原文件（PDF/PPT/DOCX）\n私有桶，签名 URL 临时访问"),
    ]
    for i, (t, s) in enumerate(store):
        x = col_x(170, 511, 18, i)
        cbox(d, (x, 858, x + 511, 978), t, s, fill="#FFFFFF", outline="#86EFAC", tsize=19, ssize=14,
             tcolor="#14532D")

    # 外部系统层
    band(d, 1020, 1160, "外部系统", strip="#C2410C", fill="#FFF7ED")
    ext = [
        ("学校统一身份认证", "CAS 2.0 / OIDC\n由「身份与账户服务」调用"),
        ("教务系统", "开放 API 优先\n无接口则 ICS / Excel 导入"),
        ("大模型服务 API", "DeepSeek / 通义千问\n仅发送问题与检索片段"),
        ("邮件服务", "SMTP（教育邮箱）\n由「提醒服务」调用"),
        ("学习平台（学习通/雨课堂）", "仅手动上传 / 导出\n不爬取、不模拟登录"),
    ]
    for i, (t, s) in enumerate(ext):
        x = col_x(170, 302, 14, i)
        cbox(d, (x, 1032, x + 302, 1148), t, s, fill="#FFFFFF", outline="#FDBA74", tsize=18, ssize=13,
             tcolor="#7C2D12", pad=10)

    # 右侧虚线：应用服务层按需调用外部系统
    y_top, y_bot = 500, 1090
    d.line([(1760, y_bot), (1780, y_bot)], fill="#475569", width=3)
    pos = y_bot
    while pos > y_top:
        a, b = pos, max(pos - 12, y_top)
        d.line([(1780, a), (1780, b)], fill="#475569", width=3)
        pos -= 18
    arrow(d, (1780, y_top), (1762, y_top), color="#475569", width=3)

    # 层间箭头
    arrow(d, (955, 240), (955, 270), color="#475569")
    d.text((968, 243), "HTTPS / REST / JSON", font=font(14), fill="#64748B")
    arrow(d, (955, 372), (955, 402), color="#475569")
    arrow(d, (955, 602), (955, 632), color="#475569")

    # 图例
    ly = 1188
    d.line([(60, ly + 10), (120, ly + 10)], fill="#475569", width=3)
    d.text((132, ly), "内部请求 / 数据流", font=font(16), fill="#334155")
    arrow(d, (360, ly + 10), (440, ly + 10), color="#475569", dash=True)
    d.text((452, ly), "对外 HTTPS 调用（右侧虚线：应用服务层按需调用外部系统，失败均有降级路径）", font=font(16), fill="#334155")

    img.save(OUT + r"\01-软件解决方案构思草图-整体架构.png")
    print("saved 01")


# ============ 图 2：功能模块 ============
def fig_modules():
    W, H = 1800, 980
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    headline(d, W, "「学程」核心功能模块草图",
             "六个一级模块 · 标注一期 MVP 与二期扩展 · 底部为共享支撑与数据/外部依赖")

    # 根节点
    cbox(d, (530, 112, 1270, 190), "学程 · 高校学习任务与课程资料助手",
         "PC Web + 手机 H5 + ICS 日历订阅", fill="#1E3A8A", outline="#1E3A8A", tsize=26, ssize=16,
         tcolor="#FFFFFF", scolor="#DBEAFE")

    # 总线
    bus_y = 214
    d.line([(900, 190), (900, bus_y)], fill="#94A3B8", width=3)
    centers = [50 + i * (270 + 16) + 135 for i in range(6)]
    d.line([(centers[0], bus_y), (centers[-1], bus_y)], fill="#94A3B8", width=3)
    for cx in centers:
        arrow(d, (cx, bus_y), (cx, 234), color="#94A3B8", width=3)

    mods = [
        ("身份与账户", "一期 MVP", True, [
            "统一身份认证（CAS/OIDC）",
            "学号与角色绑定",
            "隐私设置与数据导出",
            "注销账号与数据删除",
        ]),
        ("课表与任务中心", "一期 MVP", True, [
            "课表导入（教务/ICS/Excel）",
            "作业·考试·通知录入",
            "DDL 倒计时与优先级",
            "本周视图与任务状态",
        ]),
        ("资料中心", "一期 MVP", True, [
            "PDF/PPT/DOCX 上传",
            "目录与知识点自动解析",
            "关键词 + 语义混合检索",
            "检索结果原文定位",
        ]),
        ("可信答疑", "一期 MVP", True, [
            "仅基于课程资料作答",
            "每条答案附引用卡片",
            "材料未覆盖时明确提示",
            "追问与有用/无用反馈",
        ]),
        ("学习档案", "二期扩展", False, [
            "提问与检索记录",
            "错题与收藏夹",
            "掌握度参考（非评分）",
            "间隔重复复习计划",
        ]),
        ("提醒与日历", "一期基础 / 二期完善", False, [
            "应用内通知中心",
            "教育邮箱提醒",
            "ICS 日历订阅链接",
            "提醒时间与免打扰",
        ]),
    ]
    for i, (name, tag, mvp, items) in enumerate(mods):
        x = col_x(50, 270, 16, i)
        if mvp:
            hfill, hout, tcol, subcol = "#DBEAFE", "#2563EB", "#1E3A8A", "#1D4ED8"
            ifill, iout = "#FFFFFF", "#93C5FD"
        else:
            hfill, hout, tcol, subcol = "#DCFCE7", "#16A34A", "#14532D", "#15803D"
            ifill, iout = "#FFFFFF", "#86EFAC"
        cbox(d, (x, 236, x + 270, 326), name, tag, fill=hfill, outline=hout, tsize=22, ssize=14,
             tcolor=tcol, scolor=subcol)
        for j, it in enumerate(items):
            y = 338 + j * 66
            cbox(d, (x, y, x + 270, y + 56), it, "", fill=ifill, outline=iout, tsize=17, ssize=13,
                 tcolor="#1E293B")

    # 共享支撑
    d.text((50, 618), "共享支撑（一期具备基本能力，二期完善）", font=font(17, True), fill="#334155")
    sup = ["文档解析任务队列", "定时提醒调度", "日志 · 监控 · 告警", "数据备份与恢复", "内容安全与日志脱敏"]
    for i, s in enumerate(sup):
        x = col_x(50, 327, 16, i)
        cbox(d, (x, 652, x + 327, 726), s, "", fill="#F1F5F9", outline="#94A3B8", tsize=18, ssize=13,
             tcolor="#334155")

    # 数据与外部依赖
    cbox(d, (50, 752, 1750, 846),
         "数据与外部依赖",
         "PostgreSQL 16 + pgvector（业务数据 / 向量索引）  ·  Redis 7（缓存 / 提醒队列）  ·  MinIO 对象存储（课件原文件）\n"
         "学校统一身份认证（CAS/OIDC）  ·  教务系统（开放 API / ICS / Excel）  ·  大模型 API  ·  邮件 SMTP  ·  学习平台（手动导入）",
         fill="#FFFFFF", outline="#94A3B8", tsize=20, ssize=15, tcolor="#0F172A")

    d.text((50, 880),
           "图例：蓝色=一期 MVP 落地范围；绿色=二期扩展；所有模块以“低录入成本、输出可溯源、外部依赖可降级”为设计前提。",
           font=font(16), fill="#475569")

    img.save(OUT + r"\02-软件解决方案构思草图-核心功能模块.png")
    print("saved 02")


# ============ 图 3：主流程交互 ============
def fig_flow():
    W, H = 1800, 1000
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    headline(d, W, "「学程」主流程交互草图",
             "三条主线：首次使用（约 5 分钟） / 日常任务提醒 / 资料检索与可信答疑")

    lanes = [
        ("首次使用", "#4F46E5", "#F5F7FF", [
            ("① 打开网页", "PC 或手机浏览器\n无需安装"),
            ("② 学校统一认证登录", "CAS/OIDC 跳转\n或试点期邮箱验证码"),
            ("③ 绑定学号与当前学期", "确认姓名、学期、周次"),
            ("④ 导入课表", "教务接口 / ICS 文件\n或 Excel 模板"),
            ("⑤ 核对并保存", "预览课程、节次、周次\n可手工修正"),
        ]),
        ("日常任务", "#0E7490", "#F0FDFA", [
            ("① 首页「本周视图」", "今日任务置顶\nDDL 倒计时"),
            ("② 查看任务详情", "来源、备注、所属课程"),
            ("③ 收到提醒", "DDL 前 24h / 2h\n邮件 + 日历 + 应用内"),
            ("④ 完成任务并勾选", "状态：待办→进行中→已完成"),
            ("⑤ 每周回顾", "完成率、下周 DDL 预览"),
        ]),
        ("资料与答疑", "#15803D", "#F0FDF4", [
            ("① 上传课件", "PDF / PPT / DOCX\n≤50MB，按课程归档"),
            ("② 自动解析", "生成知识点目录\n显示解析进度"),
            ("③ 提问或检索", "选课程范围\n关键词或自然语言"),
            ("④ 答案 + 引用卡片", "文件、页码、原文片段\n未命中则提示“材料未覆盖”"),
            ("⑤ 点击引用定位原文", "PDF 跳到对应页\n并高亮片段"),
            ("⑥ 收藏 / 加入复习", "进入错题与复习计划\n（二期）"),
        ]),
    ]
    y = 120
    for name, color, fill, steps in lanes:
        d.rounded_rectangle((40, y, 1760, y + 220), radius=16, fill=fill, outline="#CBD5E1", width=2)
        d.rounded_rectangle((40, y, 152, y + 220), radius=16, fill=color)
        d.rectangle((132, y + 2, 152, y + 218), fill=color)
        ft = font(20, True)
        chars = [c for c in name if c != " "]
        step = 30
        yy = y + (220 - len(chars) * step) // 2
        for c in chars:
            w = d.textlength(c, font=ft)
            d.text((40 + (112 - w) / 2, yy), c, font=ft, fill="#FFFFFF")
            yy += step

        n = len(steps)
        bw = (1590 - (n - 1) * 20) / n
        for i, (t, s) in enumerate(steps):
            x = 170 + round(i * (bw + 20))
            cbox(d, (x, y + 58, x + int(bw), y + 168), t, s, fill="#FFFFFF", outline=color, tsize=19, ssize=14,
                 tcolor="#0F172A", scolor="#475569", pad=10)
            if i < n - 1:
                arrow(d, (x + int(bw), y + 113), (x + int(bw) + 20, y + 113), color=color, width=3)
        y += 250

    d.text((60, 890),
           "设计原则：能自动导入就不手动填（课表导入、ICS）；能给出处就不空口生成（引用卡片、未命中提示）；能检索就不强行调用大模型（检索降级）。",
           font=font(17), fill="#334155")

    img.save(OUT + r"\03-软件解决方案构思草图-主流程交互.png")
    print("saved 03")


if __name__ == "__main__":
    fig_arch()
    fig_modules()
    fig_flow()
