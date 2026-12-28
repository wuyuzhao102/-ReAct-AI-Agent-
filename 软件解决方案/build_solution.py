# -*- coding: utf-8 -*-
"""生成《行业和领域问题软件解决方案文档》（学程）Word 文件。"""
import os
import re

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"F:\agent\软件解决方案"
DOCX = os.path.join(OUT, "00-行业和领域问题软件解决方案文档-学程.docx")
IMG_ARCH = os.path.join(OUT, "01-软件解决方案构思草图-整体架构.png")
IMG_MOD = os.path.join(OUT, "02-软件解决方案构思草图-核心功能模块.png")
IMG_FLOW = os.path.join(OUT, "03-软件解决方案构思草图-主流程交互.png")

C = WD_ALIGN_PARAGRAPH.CENTER
L = WD_ALIGN_PARAGRAPH.LEFT


# ---------------- 样式辅助 ----------------
def set_run(run, cn="宋体", en="Times New Roman", size=12, bold=False, color="000000"):
    run.font.name = en
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def rich(doc, parts, indent=True, size=12, after=5, line=1.5, align=None, left_cm=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if left_cm is not None:
        pf.left_indent = Cm(left_cm)
    if align is not None:
        p.alignment = align
    if isinstance(parts, str):
        parts = [(parts, False)]
    for text, bold in parts:
        r = p.add_run(text)
        set_run(r, "宋体", "Times New Roman", size, bold, "1A1A1A")
    return p


def heading(doc, text, level):
    p = doc.add_paragraph(style=f"Heading {level}")
    pf = p.paragraph_format
    pf.line_spacing = 1.25
    pf.space_before = Pt(16 if level == 1 else 10)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    r = p.add_run(text)
    if level == 1:
        set_run(r, "微软雅黑", "微软雅黑", 16, True, "1F3864")
    elif level == 2:
        set_run(r, "微软雅黑", "微软雅黑", 13.5, True, "1F3864")
    else:
        set_run(r, "微软雅黑", "微软雅黑", 12, True, "2E3B4E")
    return p


def figure(doc, path, caption, width_cm=16.0):
    p = doc.add_paragraph()
    p.alignment = C
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    cp = doc.add_paragraph()
    cp.alignment = C
    cp.paragraph_format.space_after = Pt(9)
    r = cp.add_run(caption)
    set_run(r, "楷体", "Times New Roman", 10.5, False, "595959")


def fill_cell(cell, text, size=10.5, bold=False, color="1F2937", align=L, cn="宋体"):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    lines = str(text).split("\n")
    for i, ln in enumerate(lines):
        if i > 0:
            p.add_run().add_break()
        r = p.add_run(ln)
        set_run(r, cn, "Times New Roman", size, bold, color)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def add_table(doc, caption, headers, rows, widths, size=10.5):
    cp = doc.add_paragraph()
    cp.paragraph_format.space_before = Pt(8)
    cp.paragraph_format.space_after = Pt(3)
    cp.paragraph_format.keep_with_next = True
    r = cp.add_run(caption)
    set_run(r, "微软雅黑", "微软雅黑", 10.5, True, "1F3864")

    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        fill_cell(c, h, size=size, bold=True, color="FFFFFF", align=C, cn="微软雅黑")
        shade(c, "1F3864")

    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]
            c.width = Cm(widths[i])
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            fill_cell(c, val, size=size, bold=(i == 0), color="1A1A1A")
            if ri % 2 == 1:
                shade(c, "F3F6FB")
    for col, w in zip(t.columns, widths):
        col.width = Cm(w)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.line_spacing = 1.0
    r = sp.add_run("")
    set_run(r, size=4)
    return t


def mono_block(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(4)
    pf.space_after = Pt(2)
    pf.left_indent = Cm(0.5)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F5F7FA")
    pPr.append(shd)
    for i, line in enumerate(text.split("\n")):
        if i > 0:
            p.add_run().add_break()
        r = p.add_run(line)
        set_run(r, "宋体", "Consolas", 8.5, False, "334155")
    return p


def note_caption(doc, text):
    cp = doc.add_paragraph()
    cp.alignment = C
    cp.paragraph_format.space_after = Pt(9)
    r = cp.add_run(text)
    set_run(r, "楷体", "Times New Roman", 10.5, False, "595959")


def add_field(par, instr, size=9):
    run = par.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    r_el = run._r
    r_el.append(fld1)
    r_el.append(it)
    r_el.append(fld2)
    r_el.append(t)
    r_el.append(fld3)
    set_run(run, "宋体", "Times New Roman", size, False, "808080")


# ---------------- 文档构建 ----------------
doc = Document()
doc.core_properties.title = "行业和领域问题软件解决方案文档——学程（StudyFlow）"
doc.core_properties.author = "伍宇钊"
doc.core_properties.subject = "校园服务 / 高校学生在线学习与学业管理"

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)

sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.2)
sec.header_distance = Cm(1.2)
sec.footer_distance = Cm(1.0)

hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("行业和领域问题软件解决方案文档 · 学程（StudyFlow）")
set_run(r, "宋体", "Times New Roman", 9, False, "8C8C8C")

fp = sec.footer.paragraphs[0]
fp.alignment = C
r = fp.add_run("第 ")
set_run(r, "宋体", "Times New Roman", 9, False, "808080")
add_field(fp, "PAGE")
r = fp.add_run(" 页 / 共 ")
set_run(r, "宋体", "Times New Roman", 9, False, "808080")
add_field(fp, "NUMPAGES")
r = fp.add_run(" 页")
set_run(r, "宋体", "Times New Roman", 9, False, "808080")

# 标题区
p = doc.add_paragraph()
p.alignment = C
p.paragraph_format.space_before = Pt(26)
p.paragraph_format.space_after = Pt(8)
r = p.add_run("行业和领域问题软件解决方案文档")
set_run(r, "微软雅黑", "微软雅黑", 24, True, "1F3864")

p = doc.add_paragraph()
p.alignment = C
p.paragraph_format.space_after = Pt(14)
r = p.add_run("——面向高校学生的「学程」学习任务与课程资料助手")
set_run(r, "微软雅黑", "微软雅黑", 14.5, False, "44546A")

for line in [
    "调研领域：校园服务——高校学生在线学习与学业管理",
    "软件名称：学程（StudyFlow）",
    "终端形态：PC Web + 手机 H5 + 手机日历（ICS 订阅）",
    "编写人：伍宇钊        日期：2026 年 12 月",
]:
    p = doc.add_paragraph()
    p.alignment = C
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(line)
    set_run(r, "宋体", "Times New Roman", 11, False, "44546A")

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
pPr = p._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "12")
bottom.set(qn("w:space"), "1")
bottom.set(qn("w:color"), "1F3864")
pbdr.append(bottom)
pPr.append(pbdr)

# 摘要
p = doc.add_paragraph()
p.alignment = C
p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(4)
r = p.add_run("摘  要")
set_run(r, "微软雅黑", "微软雅黑", 13, True, "1F3864")

rich(doc, "本方案承接上一份对高校在线学习与学业管理的调研，把报告中七类问题收敛为两个可由软件直接解决的核心问题：一是学习任务与通知碎片化、学生缺乏统一任务视图；二是课程资料非结构化、检索与答疑缺乏课程上下文。围绕这两个问题，设计面向学生个人的轻量网页软件「学程」（StudyFlow），定位为“个人的任务台 + 课程资料库 + 可信答疑入口”，采用 PC Web、手机 H5 与手机系统日历（ICS 订阅）三种触达方式。软件按终端层、接入层、应用服务层、AI 与数据层、外部系统层分层设计，六个一级功能模块覆盖身份账户、课表与任务、资料中心、可信答疑、学习档案与提醒日历；课件经解析、切片、向量化后支持混合检索，问答仅依据检索到的课程片段生成并强制附带“文件 + 页码 + 片段”的引用，材料未覆盖时明确提示。方案与学校统一身份认证、教务系统、大模型服务、邮件服务等外部系统交互，均设计了降级路径；并从技术、功能适配、成本与合规四个角度论证可行性，剔除了爬取学习平台、自动签到、AI 代写、人脸识别与支付等不可落地或不宜做的设计。一期 MVP 计划 4 人团队 8 周完成，在一个自然班、2 门课程中试点验证。", size=11, after=6)
rich(doc, [("关键词：", True), ("校园服务；在线学习；任务聚合；检索增强生成（RAG）；可信答疑；软件解决方案", False)], size=11, indent=False, after=10)

# ================= 一、问题聚焦与解决目标 =================
heading(doc, "一、问题聚焦与解决目标", 1)
heading(doc, "1.1 调研结论回顾", 2)
rich(doc, "在上一份《行业和领域软件调研分析报告》中，我们围绕校园服务方向对高校学生在线学习与学业管理进行了调查。调查显示，截至 2025 年 12 月我国在线教育用户规模已达 3.27 亿；教育部数据显示我国上线慕课超过 7.68 万门，国家智慧教育平台用户超过 1.64 亿；学生人均同时使用 2～3 个学习平台（中国大学 MOOC、学习通、雨课堂、智慧树以及课程群）已成常态。平台繁荣的背后，“入口多、数据散、资料乱、答疑难”的问题随之放大：一门课程的通知可能同时出现在课堂口头布置、群聊、学习平台公告和教务系统四个地方；课件、讲义、作业在群文件中反复覆盖；学生遇到不懂的知识点，往往只能求助通用 AI，而通用 AI 并不了解老师课上讲过什么，容易“答得对却不对题”，甚至编出不存在的公式编号。报告据此列出七类问题，并将“任务聚合与提醒”“课程资料结构化检索”“基于课程材料的可信答疑”三项列为优先级最高的事项。")

heading(doc, "1.2 聚焦的两个核心问题", 2)
rich(doc, "一个软件方案无法同时解决全部七类问题。按照“高频、刚需、可由软件独立解决、不依赖学校大规模改造”四条标准，本方案进一步收敛为两个核心问题，并把“可信答疑”作为第二个问题的价值出口。")

rich(doc, [("问题 1：学习任务与通知碎片化，学生缺乏统一的任务视图。", True)], after=2)
rich(doc, "学生在一学期中要面对作业、实验报告、课程设计、期中考试、期末考试、讲座通知、小组任务等十余类事项。这些事项时间分布不均（期中、期末集中爆发），来源分散，格式不一——有的只在课堂上口头说“下周二交”，有的写在第 3 章 PPT 的最后一页。学生目前普遍用备忘录、截图、群置顶和记忆来管理，结果是：任务遗漏率高，临近截止才想起；DDL 前 24 小时才发现还有一项作业没开始；复习计划被任务追着跑。")
rich(doc, "根因有三点：其一，各教学平台与教务系统之间没有统一的任务数据出口，提醒各自为政；其二，学生自建工具（备忘录、日历）录入成本高，一条任务要填四五个字段，难以坚持；其三，通知类信息量大且混杂，重要通知被群聊消息淹没。")
rich(doc, [("软件目标 O1：", True), ("为个人提供学期级的统一任务池，把课表、作业、考试与通知归并到同一套时间线上，用“今天 / 本周 / 即将到期”三个视图呈现，并在 DDL 前自动提醒，使学生不再漏交、不再靠记忆。", False)])

rich(doc, [("问题 2：课程资料非结构化，检索与答疑缺乏课程上下文。", True)], after=2)
rich(doc, "一学期十几门课、几十份 PDF/PPT，电子版课件多为“幻灯片式”而非“文章式”，文字零散，缺少可检索的目录与知识点索引；学生复习时想找“第三章那个公式的推导”，只能逐份打开、逐页查找。同时，通用 AI 助手虽然能给出流畅的答案，但它的知识并不来自本课程的材料——教材版本不同、老师强调的重点不同，答案往往“看起来对，但对不上考点”，学生也无法验证。")
rich(doc, "根因同样有三点：一是课件是二进制文件，缺少文本层与结构信息，不像网页那样天然可索引；二是缺少带出处的检索增强问答能力，即“先在这门课的资料里找证据，再组织答案，并标注来源页码”；三是通用大模型存在幻觉，且不了解课程边界。")
rich(doc, [("软件目标 O2：", True), ("把用户上传的课件转为可浏览的知识点目录与可检索的索引；任何提问在 30 秒内给出答案，并附带“文件名 + 页码 + 原文片段”的引用卡片；当材料没有覆盖时明确提示“课程材料未覆盖”，而不是编造。调研中列为高优先级的“基于课程材料的可信答疑”，由此被纳入问题 2，成为“资料结构化”的最终价值出口。", False)])

add_table(
    doc,
    "表 1-1 核心问题——软件目标——衡量指标对照表",
    ["核心问题", "软件目标", "衡量指标（试点验收）"],
    [
        ("问题 1：任务与通知碎片化", "O1：统一任务池 + 自动提醒 + 本周视图", "试点班 DDL 漏交次数为 0；90% 以上任务一周内被查看；提醒按时送达率 ≥ 98%"),
        ("问题 2：课程资料非结构化、答疑缺课程上下文", "O2：知识点目录 + 混合检索 + 带引用问答 + 未命中提示", "电子版课件解析成功率 ≥ 95%；检索平均定位时间 < 30 秒；抽样 100 条回答引用准确率 ≥ 90%；未命中问题明确提示率 100%"),
    ],
    [4.6, 5.2, 6.2],
)

heading(doc, "1.3 产品定位与边界", 2)
rich(doc, "「学程」是一款面向高校学生的轻量学习助手，定位为“个人的任务台 + 课程资料库 + 可信答疑入口”。它以网页形态提供，不替代学校的教务系统、学习平台和课堂教学，也不改变成绩与学分；它只做三件事：把任务收拢、把资料理顺、把答案落到出处。")
rich(doc, "方案明确不做以下事情：不提供代写作业、代刷课、自动签到；不做考试类违规服务；不接入支付与人脸识别；不爬取第三方学习平台数据；一期不追求多学校多租户的“校级平台”，而是单校小范围可部署。这些边界既是产品聚焦的需要，也是后文“剔除不可落地设计”的依据。")

# ================= 二、软件方案概述 =================
heading(doc, "二、软件方案概述", 1)
heading(doc, "2.1 软件名称、定位与设计原则", 2)
rich(doc, "软件名称「学程」（StudyFlow），一句话表述为：“把一学期的任务和资料收进一个入口，回答问题必给出处。”方案遵循三条设计原则：")
rich(doc, [("（1）低录入成本。", True), ("能自动导入的绝不手填——课表通过教务接口或 ICS/Excel 导入，资料就是原本要下载的课件文件，提醒通过手机系统日历到达。", False)], indent=True)
rich(doc, [("（2）输出可溯源。", True), ("所有 AI 答案都能点回原文，定位到具体文件与页码；找不到依据时明确说“材料未覆盖”。", False)], indent=True)
rich(doc, [("（3）外部依赖可降级。", True), ("任何第三方系统不可用时，核心功能仍能工作：没有教务接口可导入 ICS/Excel，没有大模型可只做检索，没有统一认证可用邮箱验证码登录（试点期）。", False)], indent=True)

heading(doc, "2.2 目标用户与典型场景", 2)
rich(doc, "主要用户是全日制本科生（独立学习者），次要用户是课程助教与任课教师（二期仅提供“班级共性问题查看”，不做完整教师端），系统管理员负责部署与运维。三个典型场景如下：")
rich(doc, [("场景 A（任务管理）：", True), ("周一早上，学生打开首页“本周视图”，看到本周三份作业和一场实验考试；周四晚上手机日历弹出提醒“高数作业 3 明天 23:59 截止”，点击进入后勾选完成。", False)])
rich(doc, [("场景 B（资料查找）：", True), ("复习时在资料页输入“特征值与特征向量 定义”，系统返回 3 个片段，均标注“线性代数第 5 章.pdf · 第 12 页”，点击即跳到原文并高亮。", False)])
rich(doc, [("场景 C（可信答疑）：", True), ("学生问“第三章讲过的中值定理条件是什么”，系统仅在本课程材料内检索并给出两条引用；若材料未提及某条推论，答案末尾显示“课程材料未覆盖此内容”，并附上最相关的片段供人工判断。", False)])

heading(doc, "2.3 应用终端选择", 2)
rich(doc, "本方案选择“PC Web 为主、手机 H5 为辅、手机系统日历负责提醒”的组合，不开发原生 App，原因见表 2-1。核心考虑是：学生不需要为了一个学习助手再安装一个应用，而任务提醒可以借助手机自带的日历与通知系统完成，既可靠又节省开发成本。")
add_table(
    doc,
    "表 2-1 应用终端选择与理由",
    ["终端", "形态与定位", "主要用途", "选择理由"],
    [
        ("PC Web 浏览器", "主终端；Vue3 响应式网页", "上传课件、浏览知识点目录、检索、问答、管理任务与课表", "大屏体验好；开发迭代成本低；不受应用商店审核限制"),
        ("手机 H5 浏览器", "辅终端；与 PC 共用一套代码库", "查看本周任务、快速文字提问、勾选完成、查看提醒", "免安装、随时可用，学生使用门槛低"),
        ("手机系统日历", "提醒终端；ICS 订阅", "接收作业 / 考试 DDL 提醒", "复用手机自带日历与通知，零推送通道开发成本"),
        ("原生 App（未采用）", "—", "—", "需双端开发与上架审核，MVP 阶段成本高，三期再评估"),
    ],
    [2.6, 3.6, 5.0, 4.8],
)

heading(doc, "2.4 方案总体思路", 2)
rich(doc, "图 2-1 给出软件的整体架构与外部系统位置。方案采用“四层 + 外部系统”：终端层负责交互；接入层负责 HTTPS、鉴权与限流；应用服务层按业务域划分为六个服务；AI 与数据层承担课件解析、切片、检索与生成，以及业务数据与文件存储；外部系统层包括学校统一身份认证、教务系统、大模型服务、邮件服务和学习平台（仅手动导入）。整体为模块化单体部署，边界清晰，便于后续按需拆分。")
figure(doc, IMG_ARCH, "图 2-1 「学程」整体架构与外部系统交互草图")

# ================= 三、总体架构设计 =================
heading(doc, "三、总体架构设计", 1)
heading(doc, "3.1 分层架构与组件职责", 2)
rich(doc, "各层的部署组件、职责与关键约束见表 3-1。总体约束有四条：所有数据访问必须带当前用户条件；解析等耗时操作异步化；外部调用全部设置超时并可降级；对外接口统一返回结构，便于前端与运维处理。")
add_table(
    doc,
    "表 3-1 分层架构与组件职责",
    ["层次", "部署组件", "职责", "关键约束"],
    [
        ("终端层", "PC Web、手机 H5、手机日历", "展示与交互；不保存业务数据", "所有请求经 HTTPS；首屏 < 2 秒；适配 375～1920px 宽度"),
        ("接入层", "Nginx、API 网关", "TLS 终止、静态资源、反向代理；JWT 校验、限流 60 req/min/用户、统一错误码、日志脱敏", "统一返回 {code,msg,data}；未登录请求直接拒绝"),
        ("应用服务层", "课表与任务、资料中心、可信答疑、学习档案、提醒与日历、身份与账户 六个服务", "业务逻辑与数据访问；Spring Boot 3.2 模块化单体部署，边界清晰，后续可拆分", "查询强制带 user_id；写操作幂等；解析异步化"),
        ("AI 与数据层", "FastAPI 文档处理与 RAG 服务；PostgreSQL 16 + pgvector、Redis 7、MinIO", "解析、切片、向量化、检索、生成与引用校验；业务数据、向量与文件存储", "上传立即返回，队列消费；失败重试 3 次并记录原因"),
        ("外部系统层", "学校统一身份认证、教务系统、大模型 API、邮件 SMTP、学习平台（手动）", "按需出站调用，详见第六章", "超时 3～10 秒；失败降级，不阻塞主流程"),
    ],
    [2.2, 4.4, 5.0, 4.4],
)

heading(doc, "3.2 技术选型说明", 2)
rich(doc, "技术选型遵循“团队已熟悉、社区成熟、单机可部署”的原则，具体见表 3-2。需要说明的是，选 PostgreSQL 而不是 MySQL，是因为 pgvector 扩展可以让业务数据与向量索引位于同一数据库，减少一个独立向量库的运维成本；选 MinIO 而不是直接依赖某一家云存储，是为了让方案既能在校内服务器上自建，也能平滑切换到云对象存储。")
add_table(
    doc,
    "表 3-2 主要技术选型",
    ["部分", "选型", "理由"],
    [
        ("前端", "Vue 3.3 + Vite 5 + TypeScript 5；Element Plus（PC）/ Vant 4（移动端）", "组件齐全、开发效率高；同一工程按路由适配两套布局"),
        ("业务后端", "Spring Boot 3.2 + Java 17；Spring Security + JWT；Spring Scheduler", "生态成熟，便于与学校系统集成；承担定时提醒与调度"),
        ("AI 服务", "FastAPI + Python 3.11；PyMuPDF、python-docx、python-pptx；bge-m3、bge-reranker、jieba + rank_bm25", "文档处理与模型生态集中在 Python；支持向量与关键词双路检索"),
        ("数据存储", "PostgreSQL 16 + pgvector 0.7；Redis 7；MinIO（S3 兼容）", "业务数据与向量同库，减少组件；Redis 承担缓存与队列；对象存储可切换云 OSS"),
        ("大模型", "DeepSeek（deepseek-chat）或通义千问（qwen-plus），统一 Model Adapter 抽象", "可切换、可限流；温度 0.2；仅发送问题与检索片段"),
        ("部署运维", "Docker Compose + Nginx，单台 4C8G 云服务器", "一键部署与备份；后续可迁移 Kubernetes"),
    ],
    [2.2, 7.6, 6.2],
)

heading(doc, "3.3 核心数据模型", 2)
rich(doc, "核心数据表见表 3-3，共十张。设计要点有三个：第一，所有业务表都带 user_id，查询必须带当前用户条件，防止越权访问；第二，task 表是唯一的“任务”实体，无论来源是教务接口、ICS、Excel 还是手工录入，都归一化为同一条记录，这是“任务聚合”的落点；第三，资料—切片—问答引用构成 material → knowledge_chunk → qa_ref 三级结构，qa_ref 保存切片编号与页码，这是“引用可溯源”的落点。")
add_table(
    doc,
    "表 3-3 核心数据表设计",
    ["数据表", "关键字段", "说明"],
    [
        ("user", "id, cas_uid, student_no, name, email, role, status, created_at", "用户；student_no 唯一；role 为 student / teacher / admin"),
        ("course", "id, user_id, name, teacher, term, color, created_at", "学生维度的课程"),
        ("schedule_item", "id, course_id, weekday, start_section, end_section, week_from, week_to, location", "课表节次，按周次范围生效"),
        ("task", "id, user_id, course_id, title, type, due_at, priority, status, source, note", "统一任务；type=作业/考试/实验/通知/自定义；status=todo/doing/done；source=manual/import/ics/extract"),
        ("material", "id, user_id, course_id, file_name, file_type, object_key, parse_status, page_count", "课件；parse_status=pending/parsing/done/failed"),
        ("knowledge_chunk", "id, material_id, page_no, section_path, content, token_count, embedding vector(1024), tsv tsvector", "切片与向量、全文索引；向量维度以所选 embedding 模型为准"),
        ("qa_record", "id, user_id, course_id, question, answer, model, feedback, created_at", "问答记录与用户反馈"),
        ("qa_ref", "id, qa_id, chunk_id, page_no, snippet", "问答引用，支持点击定位原文"),
        ("reminder", "id, task_id, channel, send_at, status, retry_count", "提醒任务；channel=inapp/email；status=pending/sent/failed"),
        ("review_item", "id, user_id, ref_type, ref_id, title, due_date, interval_days, ease", "复习项（二期）；ref_type=qa/chunk/task"),
    ],
    [2.8, 7.4, 5.8],
)

heading(doc, "3.4 资料入库与可信问答链路", 2)
rich(doc, "这条链路是软件的技术核心，决定了“资料能不能查、答案能不能信”。对应图 2-1 的 AI 处理层，具体分为八步：")
steps = [
    ("（1）上传与校验。", "只接受 PDF、PPT、PPTX、DOCX，单文件不超过 50MB；校验文件类型与大小后存入 MinIO 私有桶，material 记录状态为 pending，接口立即返回，不阻塞前端。"),
    ("（2）解析。", "电子版 PDF 由 PyMuPDF 提取文本与页码；PPT/PPTX/DOCX 先经 LibreOffice 转 PDF 再解析；识别标题层级作为 section_path。扫描件（图片型 PDF）一期标记“需 OCR”，二期接入 OCR 并允许用户校对。"),
    ("（3）切片。", "按“章节标题 + 页”切分，单块 500～800 token，相邻块重叠 80 token，保留 page_no 与 section_path，写入 knowledge_chunk。"),
    ("（4）向量化与索引。", "本地 bge-m3（CPU 量化模型）或云端 embedding 生成向量，写入 pgvector 并建 HNSW 索引；同时生成 tsvector 全文索引，供关键词检索使用。"),
    ("（5）检索。", "用户问题向量化后，向量检索取 Top-20，BM25 关键词检索取 Top-20，合并去重后用 bge-reranker 重排，取 Top-5 作为上下文；可按课程过滤。"),
    ("（6）生成。", "提示词明确约束：只依据给定片段回答，每个论断后标注 [1]、[2]；若片段不足以回答，输出“根据当前课程材料，这个问题没有明确答案”，并返回相关片段供用户判断。温度 0.2，流式输出。"),
    ("（7）引用校验。", "解析模型输出中的引用编号，逐一映射到检索片段；编号越界、映射缺失或片段与论断明显无关的，删除该引用并把该句标为“未核实”；校验后的结果连同 qa_ref 落库。前端以引用卡片展示“文件名 · 第 N 页 · 原文片段 · 定位原文按钮”。"),
    ("（8）记录与反馈。", "保存问题、答案、模型版本、引用与用户反馈（有用/无用），作为后续评估和提示词迭代的依据；日志中不保存学号与邮箱。"),
]
for lead, body in steps:
    rich(doc, [(lead, True), (body, False)])
rich(doc, "性能目标：检索 P95 延迟小于 1.5 秒；问答首字返回小于 3 秒（流式）；单份 100 页电子版 PDF 解析小于 60 秒，且异步执行、不占用请求线程。")

# ================= 四、核心功能模块设计 =================
heading(doc, "四、核心功能模块设计", 1)
heading(doc, "4.1 模块总览", 2)
rich(doc, "软件共设六个一级功能模块（图 4-1）：身份与账户、课表与任务中心、资料中心、可信答疑、学习档案、提醒与日历；另有一组共享支撑能力（解析队列、调度、监控、备份、内容安全）。一期 MVP 落地前四个模块与提醒、导入的基础能力，二期补齐学习档案、复习计划与运维后台。各模块的功能与验收要点汇总于表 4-1。")
figure(doc, IMG_MOD, "图 4-1 「学程」核心功能模块草图")
add_table(
    doc,
    "表 4-1 核心功能模块总览",
    ["模块", "期次", "核心功能", "验收要点"],
    [
        ("M1 身份与账户", "一期", "CAS/OIDC 登录、学号绑定、JWT 会话、隐私设置、数据导出与注销", "未登录不可访问数据接口；登录后 2 步内到首页；注销 30 天内彻底删除"),
        ("M2 课表与任务中心", "一期", "课表导入（教务/ICS/Excel）、统一任务模型、今天/本周视图、DDL 倒计时、优先级与状态、每周回顾", "30 条课表 1 分钟内导入完成；新增任务不超过 3 次点击；提醒误差小于 1 分钟"),
        ("M3 资料中心", "一期", "课件上传、解析、知识点目录、混合检索、原文定位、收藏", "电子版解析成功率 ≥ 95%；检索平均定位小于 30 秒；失败可重试并给出原因"),
        ("M4 可信答疑", "一期", "基于课程资料的问答、引用卡片、未命中提示、追问、有用/无用反馈", "抽样引用准确率 ≥ 90%；越界引用为 0；材料未覆盖 100% 提示"),
        ("M5 学习档案", "二期", "历史记录、错题与收藏、掌握度参考、间隔重复复习计划", "到期复习提醒准确；掌握度明确标注“参考，不作评价”"),
        ("M6 提醒与日历", "一期基础 / 二期完善", "提醒规则、应用内通知、邮件、ICS 订阅、免打扰", "提醒按时送达 ≥ 98%；ICS 可被主流手机日历订阅"),
        ("共享支撑", "一期基础 / 二期完善", "解析任务队列、提醒调度、日志与监控、备份、内容安全过滤", "解析失败可重试；核心接口有监控与告警"),
    ],
    [2.3, 2.2, 6.5, 5.0],
)

heading(doc, "4.2 身份与账户模块（M1）", 2)
rich(doc, "登录走学校统一身份认证（CAS 2.0 或 OIDC）：点击登录 → 跳转学校认证页 → 回调携带 ticket / code → 后端校验并读取学号、姓名 → 首次登录补填常用邮箱并同意隐私声明 → 建立本地账户并签发 JWT（访问令牌 2 小时，刷新令牌 7 天，存于 HttpOnly Cookie）。试点期若学校尚未开放集成，提供“邮箱验证码 + 学号人工审核”的本地登录兜底，不阻塞试点。隐私设置页提供数据导出（JSON/CSV）、注销账号（30 天冷静期后彻底删除）、第三方授权记录与撤销。")

heading(doc, "4.3 课表与任务模块（M2）", 2)
rich(doc, "课表优先通过教务系统的开放接口拉取；无接口时提供两种导入：ICS 日历文件导入（解析 VEVENT 的 SUMMARY、DTSTART、LOCATION、RRULE）和 Excel 模板导入（课程名、星期、节次、周次、地点、教师）。所有来源的任务统一为：标题、所属课程、类型、截止时间、优先级、状态、来源、备注。首页“本周视图”按天排列、今天置顶，DDL 倒计时以天或小时显示，24 小时内标红。核心操作保持在三次点击内：新增（标题与截止时间必填，其余可省）、完成（单击勾选）、查看（点击卡片）。每周日晚生成“每周回顾”：完成率、未完成任务顺延、下周 DDL 预览。")

heading(doc, "4.4 资料中心模块（M3）", 2)
rich(doc, "上传页支持拖拽多文件、按课程归类；解析过程中显示进度与状态；完成后展示“知识点目录”（按章节层级展开，点击章节跳到对应页）。检索支持关键词与自然语言，结果以片段卡片展示（文件名、页码、片段、相关度，可点击定位原文）；PDF 预览使用 PDF.js 跳页并高亮对应片段。“资料仅本人可见”是硬约束：对象存储使用私有桶与短时签名 URL，检索与下载查询均强制带 user_id。")

heading(doc, "4.5 可信答疑模块（M4）", 2)
rich(doc, "入口位于资料页与导航“问答”。默认范围是当前课程，可切换为全部课程；问题框下方提供 3 个推荐问题（来自解析出的章节标题），降低冷启动门槛。答案区左侧为流式正文，右侧为引用卡片；每条引用可点击回到原文；回答底部固定标注“由 AI 基于课程材料生成，仅供参考”。当检索结果的最高相关性低于阈值 τ（初始 0.55，可调）时，系统不调用大模型生成，直接显示“课程材料中未找到相关内容”，并附上最相似的 3 个片段与关键词建议——这既避免幻觉，也节省 token。追问保留最近 3 轮会话上下文，但仍只基于课程材料。用户可对每条回答标记“有用 / 无用”，作为后续评估依据。")

heading(doc, "4.6 学习档案与复习（M5，二期）", 2)
rich(doc, "自动沉淀问答与检索历史，支持收藏与错题本。复习计划采用 1/3/7/15 天的间隔重复：用户把某个问答、片段或任务标记为“需复习”后，系统生成复习项，到期出现在首页“今日复习”。掌握度依据提问次数、复习完成情况与标记情况给出低/中/高三个粗略档位，并在界面注明“参考值，不做评价”。")

heading(doc, "4.7 提醒与日历模块（M6）", 2)
rich(doc, "提醒规则默认“DDL 前 24 小时 + 前 2 小时”，可按任务关闭或修改。渠道有三个：应用内通知中心、教育邮箱（每用户每天最多 10 封，避免打扰）、ICS 日历订阅。ICS 是一个只读订阅地址，包含课程名、任务标题、截止时间与提醒触发条件（VALARM）；在设置页可一键重置 token，旧链接随即失效。二期增加免打扰时段（如 23:00—07:00）与按任务的提醒规则模板。")

heading(doc, "4.8 导入与轻量录入（M7）", 2)
rich(doc, "除文件导入外，提供“一句话录入”：用户在任务新增框输入“高数 作业3 周五23:59 截止”，后端按规则（课程词典匹配 + 日期时间解析）得到候选字段，展示确认卡片后再保存；解析不确定时保留原文并提供下拉选择，不做黑盒自动填充。这一设计直接针对“录入成本高”的根因——即便没有教务接口，学生也只输入一句话就能完成录入。")

heading(doc, "4.9 共享支撑与运维", 2)
rich(doc, "共享支撑包括：解析任务队列（Redis Stream）、定时提醒调度（Spring Scheduler 每分钟扫描到期的 reminder）、日志与监控（错误率、解析失败率、模型调用量与费用）、每日数据库与对象存储备份（保留 7 天）、内容安全过滤（对模型输出做敏感词与个人信息检查）。这些能力在一期只做必需部分，二期补齐运维后台。")

# ================= 五、交互设计 =================
heading(doc, "五、交互设计", 1)
heading(doc, "5.1 信息架构", 2)
rich(doc, "一级入口共五个：首页、任务、资料、问答、我的。“课程”不再单设一级入口，而是作为筛选维度置于任务页与资料页顶部，以减少层级。PC 端采用左侧竖向导航加顶部课程切换，手机端采用底部 5 个 Tab；两套布局共用同一套路由与数据层，页面宽度适配 375～1920px。")

heading(doc, "5.2 主流程与首次使用", 2)
rich(doc, "图 5-1 给出首次使用、日常任务、资料与答疑三条主线。首次使用的目标是在 5 分钟内产生第一次价值——导入课表后立即看到本周任务。具体步骤与异常处理见表 5-1。")
figure(doc, IMG_FLOW, "图 5-1 「学程」主流程交互草图")
add_table(
    doc,
    "表 5-1 首次使用流程与异常处理",
    ["步骤", "用户动作", "系统响应", "失败处理"],
    [
        ("1", "打开网页", "未登录显示登录入口；已登录直接进入首页", "网络异常给出“重试”按钮"),
        ("2", "点击登录", "跳转学校 CAS/OIDC 认证页", "认证失败提示错误码；超时降级到邮箱验证码"),
        ("3", "首次登录补填邮箱、同意隐私声明", "创建本地账户，签发 JWT，进入引导", "邮箱格式校验；未同意声明不创建账户"),
        ("4", "导入课表（教务接口 / ICS / Excel）", "解析并给出预览；同一时段两门课给出冲突提示", "解析失败给出行号与原因，提供模板下载"),
        ("5", "核对并保存", "写入课程与节次，跳转“本周视图”", "可返回修改；空课表时提供示例数据体验"),
    ],
    [1.2, 4.4, 5.6, 4.8],
)

heading(doc, "5.3 关键页面线框描述", 2)
rich(doc, "下面用文字线框描述首页与问答页的核心布局，其余页面（任务详情、资料库、我的）遵循相同的布局规范：顶部筛选、左侧列表、右侧详情、底部操作。")
mono_block(doc, """+--------------------------------------------------------------+
| 学程     首页   任务   资料   问答   我的        [课程: 全部] |
+------------------------------+-------------------------------+
| 今天 · 周三 12月24日          | 本周 3 个 DDL                 |
|  [高数] 作业3                |  [分布式系统] 实验报告         |
|  明天 23:59 截止              |  明天 23:59 截止               |
|  优先级 高   [勾选完成]       |  [定位资料]  [标记完成]        |
| 今日复习（二期） 0 项         | 下周预告：2 场考试             |
+------------------------------+-------------------------------+""")
note_caption(doc, "图 5-2 首页文字线框示意")
mono_block(doc, """+--------------------------------------------------------------+
| 问答    课程范围: [线性代数 v]    仅基于课程资料 [x]          |
+--------------------------------+-----------------------------+
| 问: 第三章中值定理的条件是什么? | 引用 [1] 线性代数第3章.pdf  |
| 答: 设 f(x) 在 [a,b] 闭区间    | 第 12 页                    |
|     连续, 在 (a,b) 内可导……    | “若 f(x) 在闭区间 [a,b] ... |
| [有用] [无用] [加入复习]        | [定位原文]                   |
+--------------------------------+-----------------------------+""")
note_caption(doc, "图 5-3 可信答疑页文字线框示意")

heading(doc, "5.4 交互设计原则", 2)
rich(doc, "（1）低录入成本：能导入不手填，能一句话不填表单；（2）三步到达：查任务、传资料、提问从首页出发不超过 3 次点击；（3）状态可见：上传、解析、问答都有明确进度与失败原因；（4）输出可溯源：所有 AI 答案带引用，引用可点击；（5）空状态可行动：没有数据时给出“导入课表”“上传第一份课件”的按钮，而不是空白页。")

heading(doc, "5.5 接口设计", 2)
rich(doc, "前后端通过 REST/JSON 交互，问答使用 SSE 流式返回。主要接口见表 5-2。所有接口统一返回 {code, msg, data}；除登录与 ICS 订阅（token 校验）外均需 JWT；所有查询强制以当前用户过滤；文件上传限制 50MB 并校验类型。")
add_table(
    doc,
    "表 5-2 主要接口设计",
    ["方法与路径", "用途", "主要参数与返回"],
    [
        ("POST /api/auth/cas/ticket", "校验 CAS ticket / OIDC code，建立会话", "入：ticket 或 code；出：JWT + 用户信息"),
        ("GET /api/me", "当前用户与设置", "出：学号、姓名、邮箱、学期设置"),
        ("GET /api/courses", "我的课程列表", "入：term；出：课程数组"),
        ("POST /api/import/schedule", "导入课表", "入：ICS 文本 / Excel 文件 / 教务数据；出：课程与节次、冲突列表"),
        ("GET /api/tasks", "任务列表（周视图）", "入：from、to、courseId、status；出：任务数组"),
        ("POST /api/tasks", "新建任务（支持一句话解析）", "入：title、courseId、type、dueAt、priority、rawText；出：任务"),
        ("PATCH /api/tasks/{id}", "修改、完成或删除任务", "入：status 等字段；出：更新后的任务"),
        ("POST /api/courses/{id}/materials", "上传课件", "入：multipart 文件；出：materialId、parseStatus"),
        ("GET /api/materials/{id}/outline", "课件知识点目录", "出：章节树（含页码）"),
        ("GET /api/search", "混合检索", "入：q、courseId、topK；出：片段数组（文件、页码、片段、分数）"),
        ("POST /api/qa/ask", "可信答疑（SSE 流式）", "入：question、courseId、scope、sessionId；出：流式文本与引用列表"),
        ("GET /api/qa/{id}/refs", "获取某次问答的引用", "出：qa_ref 数组（文件、页码、片段）"),
        ("PUT /api/reminders/{taskId}", "设置提醒规则", "入：offsets（如 [1440, 120] 分钟）、channels；出：reminder 列表"),
        ("GET /api/calendar/ics?token=", "ICS 日历订阅（只读）", "出：text/calendar"),
    ],
    [5.0, 3.9, 7.1],
)

# ================= 六、外部系统交互 =================
heading(doc, "六、与外部系统/设备的交互", 1)
heading(doc, "6.1 外部系统交互设计", 2)
rich(doc, "软件与外部系统的交互关系见表 6-1。总原则是：只读、最小必要、超时降级、凭证不入库不入日志。学习平台被明确列为“不直接对接”，这是基于可行性考虑的主动取舍，详见 7.5 节。")
add_table(
    doc,
    "表 6-1 外部系统交互设计",
    ["系统", "用途", "交互方式与协议", "认证方式", "数据流向与失败降级"],
    [
        ("学校统一身份认证", "登录、学号姓名绑定", "浏览器重定向到 CAS 2.0 / OIDC；后端回调校验 ticket / code", "学校分配的 clientId + secret（服务端配置）", "学校→本系统：学号、姓名；失败时试点期可用邮箱验证码登录"),
        ("教务系统", "课表、考试安排", "优先调用 REST 开放 API（按学期查询）；无接口则 ICS / Excel 导入", "学校分配的 AppKey / Token，仅读权限", "教务→本系统：课程名、节次、周次、地点、考试时间；失败时导入，不阻塞"),
        ("学习平台（学习通 / 雨课堂等）", "课件与通知", "不直接对接；用户手动下载 / 导出后上传", "无", "用户主动上传；平台改版不影响软件"),
        ("大模型服务 API", "答案生成与引用校验", "HTTPS POST，SSE 流式返回", "API Key（环境变量，不入库不入日志）", "本系统→模型：问题 + 检索片段（不含学号、姓名、邮箱）；失败时只返回检索片段"),
        ("邮件服务", "DDL 提醒", "SMTP over TLS", "授权码存环境变量", "本系统→用户邮箱：任务标题、截止时间；失败时由应用内通知与 ICS 补位"),
    ],
    [2.4, 2.2, 5.0, 2.8, 3.6],
)

heading(doc, "6.2 关键交互时序", 2)
rich(doc, "登录时序：① 用户点击“学校统一身份认证登录”；② 浏览器跳转学校 CAS 登录页（携带 service 参数）；③ 认证通过后学校重定向到 /api/auth/cas/ticket?ticket=…；④ 后端向学校 CAS 发起服务端校验，获得学号与姓名；⑤ 查找或创建本地账户并签发 JWT；⑥ 浏览器跳转首页。若学校使用 OIDC，则以 code 换取 id_token，校验签名、iss、aud 与 nonce。")
rich(doc, "答疑时序：① 前端调用 POST /api/qa/ask；② 后端鉴权并校验参数（问题不超过 500 字，courseId 属于当前用户）；③ 问题向量化、混合检索、重排取 Top-5；④ 若最高相关性低于阈值，直接返回“未命中”结果，不调用模型；⑤ 否则组装提示词调用模型，SSE 流式返回；⑥ 引用校验与落库；⑦ 前端渲染正文与引用卡片，并记录用户反馈。")

heading(doc, "6.3 硬件设备与可选能力", 2)
rich(doc, "本方案不依赖专门硬件，不需要人脸识别、门禁、支付终端等设备。这是主动取舍：它们与两个核心问题无关，却会引入采购、集成和合规成本。唯一可选利用的硬件是学生手机摄像头：二期可提供“拍照上传讲义 / 板书”入口，经 OCR 转文本后进入资料库，并明确提示“识别可能有误，请校对”。为控制费用与滥用，每人每日限 20 张。")

heading(doc, "6.4 安全与数据保护设计", 2)
rich(doc, "传输全程 HTTPS/TLS；CAS secret、模型 API Key、邮箱授权码、对象存储 AK/SK 只放在环境变量或密钥管理中，不入代码仓库、不入日志；数据库与备份加密；所有业务查询强制带 user_id；课件存放于私有桶，通过有效期 5 分钟的签名 URL 访问；ICS 链接使用随机 token、只读、可重置；向大模型只发送问题与检索片段，不做用户画像；日志脱敏（学号中间位打码、不记录邮箱）；生成内容加“AI 生成，仅供参考”标识；提供数据导出与账号注销。")

# ================= 七、可行性分析 =================
heading(doc, "七、可行性分析", 1)
heading(doc, "7.1 技术可行性", 2)
rich(doc, "方案所用技术全部为成熟开源组件，不需要自研底层算法：Vue3、Spring Boot、FastAPI、PostgreSQL + pgvector、Redis、MinIO 均有大量生产案例，4 人团队（前端、后端、AI、测试兼产品）在课程周期内可以掌握。真正的技术风险集中在“解析质量”与“模型幻觉”两点，均已给出对策：")
rich(doc, [("（1）解析质量：", True), ("电子版 PDF 用 PyMuPDF 提取文本与页码，成功率可稳定在 95% 以上；公式、图表无法完整还原的部分，保留原文页面定位，让学生一键回到原文，而不是依赖文本还原；扫描版与手写资料一期不承诺，二期 OCR 加人工校对。", False)])
rich(doc, [("（2）模型幻觉：", True), ("用“仅片段作答 + 引用校验 + 阈值兜底 + 低温度”四道约束，把开放式生成限定在材料范围内；所有引用必须能映射到具体切片与页码，映射失败即删除；以抽样 100 问人工核查引用准确率作为验收依据。", False)])
rich(doc, [("（3）性能与并发：", True), ("解析走异步队列，不占请求线程；课表与任务列表使用 Redis 缓存（60 秒过期）；模型调用设置 30 秒超时与 2 次重试；接口限流 60 次/分钟/用户；按试点 200 人估算，单台 4C8G 服务器可支撑考试周峰值。", False)])

heading(doc, "7.2 功能适配与用户可行性", 2)
rich(doc, "方案针对的痛点来自调研中的真实反馈（平台多、入口散、资料找不到、答疑不可信），功能与之逐条对应（见附录 B）。学生侧最关键的是“用起来不麻烦”：本方案用三条路径降低录入成本——课表通过教务接口 / ICS / Excel 导入，课件就是原本要下载的文件，提醒通过手机系统日历到达；首次使用 5 分钟内即可看到本周任务，不需要长期适应新的工具习惯。另一个容易被忽视的问题是冷启动：试点由班委在一个班内推广，配合“上传一份课件即可提问”的模板与示例问题，降低首次使用门槛。")

heading(doc, "7.3 实际应用可行性（成本与人力）", 2)
rich(doc, "部署成本：MVP 使用一台 4C8G 云服务器（约 300 元/月）承载全部服务；对象存储 100GB 约 10～20 元/月；域名与证书可使用学校资源或免费证书。模型费用：按每名用户每天 3 次问答、每次约 2500 token 估算，200 名用户约 150 万 token/天；以低价对话模型（输入约 1～4 元/百万 token，具体以实际定价复核）计约 2～6 元/天，试点期总成本可控；同时设置每人每日 30 次问答上限，防止异常消耗。人力：4 人团队、每周约 12 小时投入，8 周可完成一期 MVP（见第八章）。试点方案：选 1 个自然班、2 门课程、1 个学期，先邀请 20～30 人内测，用问卷与埋点收集使用数据。")

heading(doc, "7.4 合规与安全可行性", 2)
rich(doc, "本方案处理的数据包括学号、姓名、邮箱与课程资料，属于《个人信息保护法》下的个人信息，按“最小必要”原则收集；课件由用户上传并默认仅本人可见，不建立全校共享库，降低版权与隐私风险；大模型调用仅发送问题与检索片段，不发送身份信息；生成内容做标识与审核；提供数据导出与注销。试点在校内小范围开展；若未来扩大规模，再按学校信息化部门要求进行安全评估与等保备案。方案不提供任何代写、代刷、作弊功能，不触碰学术诚信红线。")

heading(doc, "7.5 剔除的不可落地或不宜做的设计", 2)
rich(doc, "在方案构思阶段，我们曾考虑过“自动同步学习平台”“自动提醒到微信”“人脸识别签到”等设计。逐一评估后认为它们要么缺乏合法稳定的接口、要么与核心问题无关、要么违反教学管理规定，因此予以剔除，并给出替代方案（表 7-1）。")
add_table(
    doc,
    "表 7-1 剔除的设计与替代方案",
    ["被剔除的设计", "剔除原因", "替代方案"],
    [
        ("自动抓取学习通 / 雨课堂数据并模拟登录", "无官方开放接口，违反平台协议；需保存学生平台密码，泄露风险高；页面改版即失效", "用户手动上传 / 导出；支持 ICS 订阅与文件导入"),
        ("自动签到、代刷课、自动完成作业", "违反教学管理规定与学术诚信，且与两个核心问题无关", "不做；只做任务提醒与课程资料辅助"),
        ("AI 代写整篇作业 / 论文", "学术诚信风险；答案质量也无法保证", "只做基于课程材料的答疑，所有输出带引用与标识"),
        ("人脸识别考勤、支付、门禁", "与目标无关；需要硬件采购与集成，增加合规与成本", "不做；用手机日历、邮件完成提醒触达"),
        ("原生 iOS / Android App", "双端开发与上架审核成本高，MVP 阶段回报不确定", "响应式 Web（PC + H5）+ 系统日历；三期视留存再评估"),
        ("多学校多租户“校级平台”", "需与各校教务深度对接、等保备案与长期运维，超出课程项目能力", "单校小范围部署试点；接口按学校适配层设计"),
        ("全自动解析扫描件与手写讲义", "OCR 识别质量不稳定，错误会误导复习", "一期标记“需 OCR”；二期 OCR + 用户校对，保留原文"),
        ("微信小程序订阅消息强提醒", "订阅消息受授权次数与类目限制，触达不稳定", "应用内通知 + 教育邮箱 + ICS 系统日历"),
    ],
    [4.3, 6.2, 5.5],
)

heading(doc, "7.6 可行性结论", 2)
rich(doc, "从技术、用户、成本、合规四个维度看，方案可行：核心能力均基于成熟组件；用户在 5 分钟内可感知价值；一期成本在数百元/月量级；数据与合规风险有明确控制措施。需要重点验证的假设只有两个：学生是否愿意持续上传课件、带引用的问答是否真的减少复习时间。这两点通过 8 周内测的埋点与问卷验证；若假设被证伪，则收缩为“任务中心 + 资料检索”两个模块，产品仍可独立成立。")

# ================= 八、MVP 范围与实施路线 =================
heading(doc, "八、MVP 范围与实施路线", 1)
rich(doc, "为避免“一次做全、最后做不完”，按三期推进，一期只做能形成完整闭环的最小范围，见表 8-1。")
add_table(
    doc,
    "表 8-1 实施路线与阶段范围",
    ["阶段", "周期", "范围", "交付与验收"],
    [
        ("一期（MVP）", "第 1～8 周", "M1 身份与账户、M2 课表与任务、M3 资料中心、M4 可信答疑、M6 基础提醒（应用内 + 邮件 + ICS）、M7 导入", "试点班可用：登录、导入课表、上传 2 门课课件、带引用提问、DDL 提醒；解析成功率 ≥ 95%、引用准确率 ≥ 90%"),
        ("二期", "第 9～16 周", "M5 学习档案与复习、M6 完善（免打扰、多规则）、M7 一句话录入增强、运维后台、OCR 可选", "复习闭环可用；运维可观测；OCR 结果可校对"),
        ("三期", "第 17～24 周", "教师 / 助教“班级共性问题”视角（匿名统计）、PWA 移动端体验优化、多学校部署评估", "依据试点留存与学校意愿决定是否启动"),
    ],
    [2.3, 2.1, 6.2, 5.4],
)
rich(doc, "一期里程碑：第 1～2 周完成原型、登录与数据模型；第 3～4 周完成任务中心；第 5～6 周完成资料解析与检索；第 7 周完成可信答疑与引用校验；第 8 周内测、修复与验收。验收指标见表 8-2。")
add_table(
    doc,
    "表 8-2 试点验收指标",
    ["指标类别", "指标", "目标值"],
    [
        ("功能指标", "电子版课件解析成功率 / 检索 P95 延迟 / 问答首字返回 / 越界引用 / 提醒送达率", "≥ 95% / < 1.5 秒 / < 3 秒 / 0 / ≥ 98%"),
        ("效果指标", "试点班 DDL 漏交次数 / 资料平均定位时间 / 内测周活跃 / 满意度", "0 / < 30 秒 / ≥ 70% / ≥ 4 分（5 分制）"),
    ],
    [2.6, 7.2, 6.2],
)

# ================= 九、风险与对策 =================
heading(doc, "九、风险与对策", 1)
rich(doc, "项目实施中的主要风险及应对措施见表 9-1。其中“用户不愿持续上传课件”是冷启动阶段发生概率最高的风险，应对的关键是把首次价值时间压缩到 5 分钟，并借助班级内的组织推动。")
add_table(
    doc,
    "表 9-1 主要风险与对策",
    ["风险", "影响", "可能性", "应对措施"],
    [
        ("课件解析失败或公式丢失", "检索与问答质量下降", "中", "电子版优先；失败列表 + 重试 + 原因提示；保留原文跳页；二期 OCR 校对"),
        ("模型产生幻觉给出错误答案", "误导复习", "中", "仅片段作答、低温度、引用校验、阈值兜底、AI 生成标识、抽样评估"),
        ("模型或认证服务不可用", "功能不可用", "中", "检索降级；邮箱验证码登录；超时重试与熔断"),
        ("用户不愿持续上传课件", "冷启动失败", "高", "5 分钟价值路径；班委推广；示例课件与推荐问题；支持只检索已上传材料"),
        ("考试周并发与费用超支", "响应变慢、成本上升", "中", "异步队列、缓存、限流、每日配额、模型可切换、按量计费告警"),
        ("隐私或版权投诉", "合规风险", "低", "仅本人可见、私有桶、删除权、上传者确认有权使用"),
        ("依赖学习平台接口而失效", "功能中断", "已规避", "方案不爬取，全部手动导入，不存在接口依赖"),
    ],
    [4.2, 3.2, 1.6, 7.0],
)

# ================= 十、结论 =================
heading(doc, "十、结论", 1)
rich(doc, "本方案承接上一次对高校在线学习与学业管理的调研，把七类问题收敛为“任务与通知碎片化”和“课程资料非结构化、答疑缺课程上下文”两个核心问题，设计了面向学生个人的轻量网页软件「学程」。方案采用“终端—接入—应用服务—AI 与数据—外部系统”的分层架构，六个一级功能模块覆盖任务聚合、资料结构化、带引用的可信答疑、学习档案与提醒日历；所有 AI 输出可回溯到文件与页码，所有外部依赖均有降级路径；同时主动剔除了爬取学习平台、自动签到、AI 代写、人脸识别与支付等高成本或不合规的设计。技术上以成熟开源组件为主，成本在数百元/月量级，4 人团队 8 周可完成 MVP 并在一个班内试点验证。")
rich(doc, "下一步工作：按第八章里程碑完成一期开发，在第 8 周以本班 2 门课程为样本进行内测，重点验证“学生是否持续上传课件”和“带引用问答是否减少复习时间”两个假设，并据此决定二期是否按计划扩展学习档案与复习功能。")

# ================= 附录 =================
heading(doc, "附录 A 术语表", 1)
add_table(
    doc,
    "表 A-1 术语解释",
    ["术语", "解释"],
    [
        ("RAG（检索增强生成）", "先从资料库检索相关片段，再让大模型依据片段组织答案，并标注来源，以降低幻觉"),
        ("向量检索 / BM25", "前者按语义相似度召回，后者按关键词匹配召回；两者合并后重排，可兼顾“意思相近”和“关键词精确”"),
        ("pgvector", "PostgreSQL 的向量扩展，用于存储和检索 embedding"),
        ("ICS（iCalendar）", "通用的日历订阅格式，手机系统日历可直接订阅，实现 DDL 提醒"),
        ("CAS / OIDC", "两种常见的统一身份认证协议，用于对接学校账号体系"),
        ("JWT", "带签名的访问令牌，用于前后端之间的登录态校验"),
        ("MVP", "最小可行产品，即能形成完整闭环的最小功能集合"),
    ],
    [4.2, 11.8],
)

heading(doc, "附录 B 本方案与上一份调研的对应关系", 1)
add_table(
    doc,
    "表 B-1 调研发现的问题与本方案对应设计",
    ["调研发现的问题", "本方案对应设计", "期次"],
    [
        ("平台分散、入口割裂", "首页五个一级入口（首页 / 任务 / 资料 / 问答 / 我的）；课程作为筛选维度", "一期"),
        ("任务与通知碎片化", "M2 统一任务池、本周视图、DDL 提醒与 ICS 订阅", "一期"),
        ("课程资源非结构化、检索难", "M3 解析目录 + 混合检索 + 原文定位", "一期"),
        ("答疑不个性化、可信度不足", "M4 仅基于课程资料 + 引用卡片 + 未命中提示", "一期"),
        ("学习过程数据不可见", "M5 学习档案、错题与复习（掌握度仅作参考）", "二期"),
        ("高峰稳定性与移动端体验", "异步队列、缓存、限流；响应式 H5", "一期基础"),
        ("形式化管理与隐私边界", "仅个人使用、数据最小化、导出与注销、非强制打卡", "一期"),
    ],
    [5.4, 6.8, 3.8],
)

heading(doc, "附录 C 主要参考依据", 1)
refs = [
    "[1] 中国互联网络信息中心（CNNIC）. 第 57 次中国互联网络发展状况统计报告[R]. 2026（数据引自上一份调研报告）.",
    "[2] 教育部. 关于国家智慧教育平台与慕课建设的数据（2024，引自上一份调研报告）.",
    "[3] 伍宇钊. 行业和领域软件调研分析报告——高校学生在线学习与学业管理[R]. 2026.",
    "[4] Lewis P, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
    "[5] pgvector 官方文档[EB/OL]. https://github.com/pgvector/pgvector.",
]
for ref in refs:
    rich(doc, ref, indent=False, size=10.5, after=2)

doc.save(DOCX)

# 字数统计
text_parts = [p.text for p in doc.paragraphs]
body_chars = len(re.findall(r"[\u4e00-\u9fff]", "\n".join(text_parts)))
table_chars = 0
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            table_chars += len(re.findall(r"[\u4e00-\u9fff]", c.text))
print("docx saved:", DOCX)
print("paragraph CJK chars:", body_chars)
print("table CJK chars:", table_chars)
print("total CJK chars:", body_chars + table_chars)
print("images:", len(doc.inline_shapes))
