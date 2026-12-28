# -*- coding: utf-8 -*-
"""生成实验报告册「四．主要问题和解决方案」章节文档。"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"F:\agent\软件解决方案"
DOCX = os.path.join(OUT, "04-主要问题和解决方案.docx")
C = WD_ALIGN_PARAGRAPH.CENTER
L = WD_ALIGN_PARAGRAPH.LEFT


def set_run(run, cn="宋体", en="Times New Roman", size=12, bold=False, color="1A1A1A"):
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


def para(doc, parts, indent=True, size=12, after=5, line=1.5, bold=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if isinstance(parts, str):
        parts = [(parts, bold)]
    for text, b in parts:
        r = p.add_run(text)
        set_run(r, "宋体", "Times New Roman", size, b, "1A1A1A")
    return p


def subhead(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    pf.line_spacing = 1.3
    r = p.add_run(text)
    set_run(r, "微软雅黑", "微软雅黑", 12.5, True, "1F3864")
    return p


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def fill(cell, text, size=10.5, bold=False, color="1A1A1A", align=L, cn="宋体"):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    for i, ln in enumerate(str(text).split("\n")):
        if i > 0:
            p.add_run().add_break()
        r = p.add_run(ln)
        set_run(r, cn, "Times New Roman", size, bold, color)


def table(doc, caption, headers, rows, widths, size=10.5):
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
        fill(c, h, size=size, bold=True, color="FFFFFF", align=C, cn="微软雅黑")
        shade(c, "1F3864")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]
            c.width = Cm(widths[i])
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            fill(c, val, size=size, bold=(i == 0), align=(C if i == 0 else L))
            if ri % 2 == 1:
                shade(c, "F3F6FB")
    for col, w in zip(t.columns, widths):
        col.width = Cm(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.line_spacing = 1.0
    set_run(sp.add_run(""), size=4)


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
    for e in (fld1, it, fld2, t, fld3):
        run._r.append(e)
    set_run(run, "宋体", "Times New Roman", size, False, "808080")


doc = Document()
doc.core_properties.title = "四．主要问题和解决方案"
doc.core_properties.author = "伍宇钊"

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
set_run(hp.add_run("行业和领域问题软件解决方案 · 学程（StudyFlow）"), "宋体", "Times New Roman", 9, False, "8C8C8C")

fp = sec.footer.paragraphs[0]
fp.alignment = C
set_run(fp.add_run("第 "), "宋体", "Times New Roman", 9, False, "808080")
add_field(fp, "PAGE")
set_run(fp.add_run(" 页 / 共 "), "宋体", "Times New Roman", 9, False, "808080")
add_field(fp, "NUMPAGES")
set_run(fp.add_run(" 页"), "宋体", "Times New Roman", 9, False, "808080")

# 章标题
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(8)
r = p.add_run("四．主要问题和解决方案")
set_run(r, "微软雅黑", "微软雅黑", 16, True, "1F3864")

para(doc, "围绕「学程」软件方案，我们从上一份调研中收敛出两个核心问题（任务与通知碎片化、课程资料非结构化与答疑缺上下文），实施层面又面临外部接口不开放、提醒触达不稳定、成本与合规等约束。归纳起来共有六个关键问题，逐一给出解决思路，汇总见表 4-1。")

subhead(doc, "（一）问题一：学习任务与通知碎片化，学生录入成本高")
para(doc, [("问题表现：", True), ("任务来源分散在课堂口头布置、群聊、学习平台公告和教务系统，格式不统一；学生靠备忘录、截图和记忆管理，容易漏交；自建工具因一条任务要填四五个字段而难以坚持。", False)])
para(doc, [("解决方案：", True), ("建立统一的 task 任务模型，无论来源是教务接口、ICS、Excel、手工录入还是“一句话”解析，都归一化为同一条记录。课表优先从教务开放接口导入，无接口时用 ICS 订阅文件或 Excel 模板导入；任务新增支持一句话录入（如“高数 作业3 周五23:59 截止”），解析出候选字段后由用户确认再保存。首页用“今天 / 本周 / 即将到期”三个视图呈现，DDL 倒计时在 24 小时内标红；提醒默认在截止前 24 小时与 2 小时触发，渠道为应用内通知、教育邮箱与 ICS 系统日历。", False)])
para(doc, [("对应模块与效果：", True), ("M2 课表与任务中心、M6 提醒与日历、M7 导入与轻量录入；试点班 DDL 漏交为 0，提醒按时送达率不低于 98%。", False)])

subhead(doc, "（二）问题二：课程资料非结构化，检索定位慢")
para(doc, [("问题表现：", True), ("课件多为“幻灯片式”PDF/PPT，缺少目录和文本索引，章节信息零散；复习时想找某个公式或定理，只能逐份打开、逐页翻找，耗时且容易遗漏。", False)])
para(doc, [("解决方案：", True), ("上传后异步解析（PyMuPDF 提取 PDF 文本与页码，Office 文件先转 PDF 再解析），按“章节标题 + 页”切分为 500～800 token 的片段并保留页码与章节路径；同时建立关键词（BM25 + tsvector）与向量（bge-m3 + pgvector HNSW）两路索引。检索时两路各取前 20 条，合并去重后用 bge-reranker 重排取前 5 条，结果以片段卡片展示；点击卡片可跳转到 PDF 对应页并高亮片段，实现“答案看得见出处”。", False)])
para(doc, [("对应模块与效果：", True), ("M3 资料中心；电子版课件解析成功率不低于 95%，资料平均定位时间少于 30 秒。", False)])

subhead(doc, "（三）问题三：通用 AI 答疑缺课程上下文、答案不可信")
para(doc, [("问题表现：", True), ("通用大模型不了解本课程使用的教材版本和老师强调的重点，容易“答得对却不对题”，甚至编造不存在的公式编号；学生无法验证答案，反而增加复习风险。", False)])
para(doc, [("解决方案：", True), ("采用检索增强生成（RAG），只把检索到的课程片段交给模型，提示词要求“仅依据给定片段回答，每个论断标注引用编号”；生成后执行引用校验——编号越界、映射缺失或片段与论断无关的引用一律删除，并将该句标注“未核实”。当检索结果最高相关性低于阈值（初始 0.55，可调）时不调用大模型，直接提示“课程材料未覆盖”，并附上最相近的 3 个片段供用户判断。生成温度设为 0.2，答案固定标注“由 AI 基于课程材料生成，仅供参考”，并保留“有用 / 无用”反馈用于迭代。", False)])
para(doc, [("对应模块与效果：", True), ("M4 可信答疑；抽样 100 条回答引用准确率不低于 90%，越界引用为 0，材料未覆盖时 100% 明确提示。", False)])

subhead(doc, "（四）问题四：外部系统接口不开放，集成难以落地")
para(doc, [("问题表现：", True), ("学校教务系统、学习平台通常不提供面向学生的开放接口，平台协议也不允许自动爬取；若把方案建立在“自动同步”上，一旦无接口或平台改版，功能即失效，还存在账号密码泄露风险。", False)])
para(doc, [("解决方案：", True), ("采取“能对接就对接、不能对接就导入、始终留有降级路径”的策略：统一身份认证走 CAS 2.0 / OIDC，试点期尚未完成集成时用邮箱验证码登录兜底；教务优先调用学校开放 API，否则用 ICS / Excel 导入；学习平台不爬取、不保存平台密码，由用户手动上传或导出课件；大模型通过统一 Model Adapter 封装，可切换服务商；所有外部调用设置 3～10 秒超时并降级，没有大模型时仍可返回检索片段。", False)])
para(doc, [("对应模块与效果：", True), ("M1 身份与账户、M7 导入与轻量录入、共享支撑；任一外部系统不可用时，任务管理、资料检索等核心功能仍可使用。", False)])

subhead(doc, "（五）问题五：提醒触达渠道不稳定、推送成本高")
para(doc, [("问题表现：", True), ("原生 App 推送需要 iOS/Android 双端开发与上架审核；微信小程序订阅消息受授权次数与类目限制，触达不稳定；短信有费用。对一个以“提醒”为核心价值的工具来说，触达不可靠等于核心功能失效。", False)])
para(doc, [("解决方案：", True), ("不自建推送通道，改用“应用内通知中心 + 教育邮箱 SMTP + ICS 日历订阅”三个渠道。ICS 是只读订阅链接，包含任务标题、截止时间与 VALARM 提醒触发条件，写入手机系统日历后由系统在 DDL 前 24 小时与 2 小时提醒，免费、稳定且用户无需安装额外应用。为减少打扰，每用户每天邮件最多 10 封；ICS 链接使用随机只读 token，可在设置页一键重置；二期增加免打扰时段。", False)])
para(doc, [("对应模块与效果：", True), ("M6 提醒与日历；提醒按时送达率不低于 98%。", False)])

subhead(doc, "（六）问题六：成本、性能与合规约束")
para(doc, [("问题表现：", True), ("考试周问答并发集中；大模型调用按 token 计费，用量失控会带来费用风险；课件、学号、邮箱属于个人信息，课件还可能涉及版权，必须防止越权访问与泄露。", False)])
para(doc, [("解决方案：", True), ("性能方面：解析走异步队列不占请求线程，课表与任务列表用 Redis 缓存（60 秒过期），接口限流 60 次/分钟/用户，单台 4C8G 服务器起步。成本方面：用相关性阈值兜底使低相关问题不调用模型，设置每人每日 30 次问答、20 张 OCR 上限，模型可切换并按量计费告警。合规方面：按最小必要原则收集信息；所有业务查询强制带 user_id；课件存私有桶并用 5 分钟签名 URL 访问；向大模型只发送问题与检索片段，不发送学号、姓名、邮箱；日志脱敏（学号中间位打码）；提供数据导出与账号注销；生成内容加“AI 生成”标识并做敏感词过滤。", False)])
para(doc, [("对应模块与效果：", True), ("共享支撑、M1 身份与账户、M8 运维后台（二期）；单机可支撑 200 人试点，月成本控制在数百元量级，无越权访问与明文敏感信息。", False)])

subhead(doc, "（七）解决思路的总体原则")
para(doc, "六个问题的解决思路可以归纳为三句话：低录入成本——能自动导入就不手动填，能一句话录入就不填表单；输出可溯源——能给出处就不空口生成，所有答案可点回原文；外部依赖可降级——没有大模型就只做检索，没有教务接口就导入文件。同时，方案主动剔除了自动爬取学习平台、自动签到、AI 代写整篇作业、人脸识别与支付、原生 App、多学校多租户平台等不可落地或不宜做的设计，使方案在课程项目周期内真正可实施。")

table(
    doc,
    "表 4-1 主要问题与解决方案对照",
    ["序号", "关键问题", "解决思路（要点）", "对应模块"],
    [
        ("1", "学习任务与通知碎片化、录入成本高", "统一任务模型；教务 / ICS / Excel / 一句话多路径导入；今天·本周视图；DDL 前三渠道提醒", "M2、M6、M7"),
        ("2", "课程资料非结构化、检索定位慢", "异步解析；按章节 + 页切片；向量 + BM25 混合检索 + 重排；原文定位与高亮", "M3"),
        ("3", "通用 AI 答疑缺课程上下文、不可信", "仅基于课程资料 RAG；引用校验；阈值兜底；未命中提示；低温度与 AI 标识", "M4"),
        ("4", "外部系统接口不开放、集成难落地", "优先对接、其次导入、统一降级；不爬取学习平台；模型可切换", "M1、M7、共享支撑"),
        ("5", "提醒触达渠道不稳定、推送成本高", "应用内通知 + 教育邮箱 + ICS 系统日历；免打扰与只读 token", "M6"),
        ("6", "成本、性能与合规约束", "异步队列、缓存、限流、每日配额；数据最小化、私有桶、脱敏、导出与注销", "共享支撑、M1、M8"),
    ],
    [1.0, 4.2, 8.0, 2.8],
)

doc.save(DOCX)
import re
txt = "\n".join(p.text for p in doc.paragraphs)
print("saved:", DOCX)
print("paragraph CJK:", len(re.findall(r"[\u4e00-\u9fff]", txt)))
print("tables:", len(doc.tables))
