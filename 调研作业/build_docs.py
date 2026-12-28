# -*- coding: utf-8 -*-
"""生成《行业领域调研记录表》与《行业和领域软件调研分析报告》两份 Word 文档。"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RECORD_PATH = os.path.join(OUT_DIR, "01-行业领域调研记录表-高校在线学习与学业管理.docx")
REPORT_PATH = os.path.join(OUT_DIR, "02-行业和领域软件调研分析报告-高校在线学习与学业管理.docx")


def set_run_font(run, east="宋体", ascii_font="Times New Roman", size=12, bold=False):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), east)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)


def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(0)

    for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_before = Pt(12 if name == "Heading 1" else 6)
        st.paragraph_format.space_after = Pt(6)
    add_page_number_footer(doc)
    return doc


def add_page_number_footer(doc):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9)


def add_doc_title(doc, title, subtitle=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(title)
    set_run_font(r, east="黑体", size=18, bold=True)
    if subtitle:
        sp = doc.add_paragraph()
        sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sp.paragraph_format.space_after = Pt(12)
        sr = sp.add_run(subtitle)
        set_run_font(sr, east="楷体", size=13)


def add_heading(doc, text, level):
    p = doc.add_heading(level=level)
    r = p.add_run(text)
    set_run_font(r, east="黑体", size={1: 16, 2: 14, 3: 12}[level], bold=True)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_para(doc, text, indent=True, bold_prefix=None, size=12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(0)
    if indent:
        pf.first_line_indent = Pt(24)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        set_run_font(r0, size=size, bold=True)
    r = p.add_run(text)
    set_run_font(r, size=size)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.left_indent = Pt(24 + level * 18)
    r = p.add_run(text)
    set_run_font(r, size=12)
    return p


def shade_cell(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def mark_header_row(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def add_table(doc, headers, rows, widths=None, font_size=10):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    header_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        cell = header_cells[i]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(str(h))
        set_run_font(r, east="黑体", size=font_size, bold=True)
        shade_cell(cell, "D9E2F3")
    mark_header_row(table.rows[0])
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            p = cells[i].paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(val))
            set_run_font(r, size=font_size)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
        for i, w in enumerate(widths):
            table.columns[i].width = Cm(w)
    # 表格后留一点空白
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 0.6
    return table


# ---------------------------------------------------------------------------
# 文档一：行业领域调研记录表
# ---------------------------------------------------------------------------
def build_record():
    doc = new_document()
    doc.core_properties.title = "行业领域调研记录表——高校在线学习与学业管理"
    doc.core_properties.author = "伍宇钊"
    add_doc_title(doc, "行业领域调研记录表", "调研领域：校园服务——高校学生在线学习与学业管理")

    add_heading(doc, "一、调研基本信息", 1)
    add_table(
        doc,
        ["项目", "内容"],
        [
            ["调研领域", "校园服务——高校学生在线学习与学业管理"],
            ["调研主题", "高校学生在线学习与学业管理类软件的现状、核心痛点与需求调研"],
            ["调研时间", "2026 年 12 月"],
            ["调研人员", "伍宇钊"],
            ["调研对象", "本科在校生；学习通、雨课堂、中国大学MOOC、学堂在线等教学平台，以及学生常用的群聊、网盘、笔记和通用 AI 工具"],
            ["调研方式", "文献查阅、线上资料搜集、实际体验、开放式交流"],
        ],
        widths=[3.0, 13.0],
        font_size=10.5,
    )

    add_heading(doc, "二、调研方式与实施情况", 1)
    add_table(
        doc,
        ["序号", "调研方式", "时间", "对象/来源", "获取内容"],
        [
            ["1", "文献查阅", "2026-12",
             "CNNIC 第 56、57 次《中国互联网络发展状况统计报告》；教育部公开的慕课数据；PLOS ONE、中北大学学报等学术论文",
             "在线教育用户规模、慕课建设规模、多平台学习的认知负荷、大学生生成式 AI 使用特征"],
            ["2", "线上资料搜集", "2026-12",
             "高校采购公示、平台官网与官方介绍",
             "学习通、雨课堂、中国大学MOOC、学堂在线的覆盖规模、功能列表与产品定位"],
            ["3", "实际体验", "2026-12",
             "学习通、雨课堂、中国大学MOOC 移动端与网页端",
             "签到、作业提交、在线测验、课件浏览、资料检索、讨论答疑等操作流程与体验"],
            ["4", "开放式交流", "2026-12",
             "同班同学若干",
             "常用平台数量、任务提醒方式、答疑习惯、对通用 AI 工具的使用与顾虑"],
        ],
        widths=[1.0, 2.2, 1.8, 5.0, 6.0],
        font_size=9.5,
    )

    add_heading(doc, "三、调研数据汇总", 1)
    add_table(
        doc,
        ["序号", "数据项", "数据/结论", "来源"],
        [
            ["1", "在线教育用户规模",
             "截至 2025 年 12 月，我国在线教育用户规模达 3.27 亿人。",
             "CNNIC 第 57 次《中国互联网络发展状况统计报告》（媒体转引）"],
            ["2", "在线教育用户规模",
             "截至 2025 年 6 月，在线教育用户规模 2.93 亿人；国家智慧教育平台注册用户 1.64 亿人。",
             "CNNIC 第 56 次《中国互联网络发展状况统计报告》"],
            ["3", "慕课建设规模",
             "上线慕课超 7.68 万门，注册用户 4.54 亿，学习人次 12.77 亿，在校生获得慕课学分认定 4.15 亿人次。",
             "教育部数据（人民日报 2024-05-15）"],
            ["4", "学习通高校覆盖",
             "超星“一平三端”全国正式高校用户近 1400 所，公办本科覆盖率超 55%，已在全国近 50 所双一流高校部署。",
             "浙江工商大学超星单一来源采购公示（2024-10-13）"],
            ["5", "尔雅通识课覆盖",
             "全国 1700 多所学校选用，累计 4000 万人次修读。",
             "南京信息工程大学单一来源采购公示（2024-07-04）"],
            ["6", "学堂在线规模",
             "截至 2024 年底汇聚万门慕课，全球学习者累计超 1.44 亿人，选课人次 11.4 亿。",
             "中国教育报（2025-01-13）"],
            ["7", "中国大学MOOC 规模",
             "上线 1.3 万余门在线课程，注册用户超 5000 万，选课人次超 2 亿，已为 1200 多所高校和机构提供平台服务。",
             "山东财经大学采购公示（2024-05-20）"],
            ["8", "多平台学习体验",
             "对 8616 名中国大学生的调查发现：学生认可平台的学习价值，但多平台环境带来认知负荷与教学张力。",
             "PLOS ONE（2026）"],
            ["9", "大学生生成式 AI 使用",
             "927 名大学生的调查显示 GenAI 普及率高，使用频率从高到低为：科研活动、课程学习、日常生活、升学求职。",
             "中北大学学报（社会科学版），2025"],
            ["10", "高职学生 AI 使用",
             "8 个省份 2000 余名高职学生中，日均使用 AI 工具者占比超过 70%；豆包、DeepSeek 使用占比分别为 87.5%、76.3%。",
             "教育部职业教育发展中心调查（2025-09，媒体转引）"],
            ["11", "实际体验（定性）",
             "一学期通常同时使用 3 个以上平台；作业、考试和临时通知分散在平台公告与群聊；课件以 PPT/PDF 长文档为主，只能按文件名或关键词检索；集中签到、统一考试时段存在加载缓慢；通用 AI 助手常被用来解释概念、总结课件，但回答与课程材料未必一致。",
             "实际体验与同学交流"],
        ],
        widths=[0.9, 2.3, 8.6, 4.2],
        font_size=9.5,
    )

    add_heading(doc, "四、核心问题梳理", 1)
    add_table(
        doc,
        ["编号", "核心问题", "具体表现/调研依据", "现有软件应对", "软件介入必要性"],
        [
            ["P1", "平台分散、入口割裂",
             "一学期多平台并用，账号、通知、数据不互通；多平台环境增加认知负荷。",
             "各平台独立，少数支持课表导入",
             "高：需要统一的学习工作台"],
            ["P2", "任务与通知碎片化",
             "作业 DDL、考试安排、临时调整分散在平台公告、群聊与邮件中，容易被淹没，学生靠截图和备忘录记忆。",
             "仅有平台内提醒，无法跨平台聚合",
             "高：需要任务聚合与提醒"],
            ["P3", "课程资源非结构化",
             "课件为 PPT/PDF 长文档，按文件组织，目录、知识点、概念、例题无法直接检索定位。",
             "文件列表与关键词搜索",
             "高：需要解析、结构化与检索"],
            ["P4", "答疑不个性化、可信度不足",
             "课堂答疑时间有限，讨论区回复慢；学生转向通用 AI，但通用 AI 缺少课程上下文，回答可能出错。",
             "讨论区、题库、通用 AI 助手",
             "高：需要基于课程材料的可信答疑"],
            ["P5", "学习过程数据不可见",
             "学习行为数据主要用于教师端学情统计，学生本人看不到掌握度变化与薄弱知识点。",
             "教师端统计报表",
             "中高：需要对学生开放的学习档案"],
            ["P6", "高峰稳定性与移动端体验",
             "集中签到、统一考试时段加载缓慢；部分功能仅在电脑端可用。",
             "平台优化与扩容",
             "中：需要轻量化、稳定的交互"],
            ["P7", "形式化管理与隐私边界",
             "签到、观看时长等指标易催生代签、刷课；学习行为采集范围对学生不透明。",
             "平台有防作弊规则，但争议较大",
             "中：需要平衡教学管理与隐私保护"],
        ],
        widths=[0.9, 2.4, 6.3, 3.2, 3.2],
        font_size=9.5,
    )

    add_heading(doc, "五、现存软件清单", 1)
    add_table(
        doc,
        ["序号", "软件/平台", "类型", "主要功能", "功能实现程度", "使用体验（优点/问题）", "技术特点", "主要不足"],
        [
            ["1", "学习通（超星）", "综合 LMS",
             "课程建设、资料、签到、作业、考试、直播、通识课、学情统计",
             "教学全流程覆盖度高，高校采用广",
             "功能齐全、入口集中；但层级较深、页面偏重、高峰时段偏慢",
             "集中式 SaaS + 移动端；数字资源与题库；大数据学情统计",
             "重管理轻学习；资源按文件存储；与外部平台数据不互通"],
            ["2", "雨课堂", "课堂互动工具",
             "PPT 插入、课前推送、随堂测验、弹幕投稿、直播回放、克隆班",
             "课堂实时互动实现度高",
             "依托 PPT 与微信，教师和学生上手快；课后学习管理较弱",
             "PPT 插件 + 微信服务号 + 实时音视频",
             "主要服务 45 分钟课堂，难以支撑学期级学习管理"],
            ["3", "中国大学MOOC", "MOOC / SPOC",
             "体系化视频课程、章节测验、讨论区、认证证书、SPOC",
             "课程资源体系建设成熟，课程数量与质量优势明显",
             "课程系统、可自学；与本校教学进度和教师要求脱节，讨论区答疑慢",
             "视频分发 + SPOC 开班 + 学习行为记录",
             "课程相对孤立，与校内课程衔接弱"],
            ["4", "学堂在线", "MOOC 平台",
             "慕课、雨课堂生态、克隆班",
             "规模大、学习者多，亚洲领先",
             "资源优质；同样存在与校内课程脱节的问题",
             "平台与工具一体化",
             "以课程供给为主，个性化学习支持有限"],
            ["5", "智慧树", "学分课 / 翻转课",
             "翻转课堂、见面课、学分课程",
             "在高校学分课中使用较多",
             "可获学分、流程规范；互动与个性化支持较弱",
             "在线课程平台",
             "以课程供给为主，学习支持有限"],
            ["6", "微信群/QQ 群 + 网盘", "通用沟通与存储",
             "通知、讨论、文件分享、资料存储",
             "使用普遍，但非教学专用",
             "即时、方便；信息淹没、文件过期重复、难以检索",
             "即时通讯 + 云存储",
             "无课程语义，无法沉淀结构化学习数据"],
            ["7", "Notion / Obsidian / Anki", "笔记与记忆工具",
             "笔记、知识库、间隔重复卡片",
             "个人知识管理灵活",
             "自由度高；需手动整理维护，与课程不同步",
             "知识管理 + 间隔重复算法",
             "不感知课程结构，卡片制作成本高"],
            ["8", "豆包 / DeepSeek / Kimi", "通用 AI 助手",
             "问答、总结、解释、生成",
             "对话与生成能力强，学生使用普遍",
             "即时、表达清晰；缺少课程上下文，可能产生幻觉",
             "大语言模型（部分带检索增强）",
             "无课程材料与出处，无学习档案，回答难以验证"],
            ["9", "教务系统", "教务管理",
             "选课、课表、成绩、学籍",
             "数据权威准确",
             "查询方便；只提供查询，不提供学习支持",
             "校内信息系统",
             "与学习平台数据脱节"],
        ],
        widths=[0.7, 1.9, 1.4, 2.4, 2.0, 2.9, 2.0, 2.7],
        font_size=9,
    )

    add_heading(doc, "六、调研结论：需要软件介入解决的核心问题", 1)
    add_para(doc, "综合文献数据、平台资料与实际体验，高校在线学习与学业管理的基础功能覆盖已较充分，行业的主要矛盾正从“有没有平台”转向“平台之间是否协同、能否真正支持学生学懂”。需要软件介入的核心问题按优先级排序如下：", indent=True)
    items = [
        ("【P0】学习任务聚合与提醒：", "把课表、作业、考试、通知、DDL 聚合到统一的任务视图，支持自动提取、倒计时与提醒，降低漏交风险。"),
        ("【P0】课程资料的结构化与检索：", "对 PPT/PDF 课件自动解析，抽取目录、知识点与关键概念，支持按知识点检索并定位原文。"),
        ("【P0】基于课程材料的可信答疑：", "以课程资料为知识来源，提供带出处引用的问答，明确区分“课程材料内容”与“通用知识”，控制幻觉。"),
        ("【P1】个人学习档案与复习闭环：", "记录提问、错题、测验结果与学习进度，形成学生可见的掌握度画像，并结合间隔重复生成复习计划。"),
        ("【P1】跨平台数据互通与轻量化课堂互动：", "支持课表导入、日历订阅与通知接入；课堂互动保持低门槛，不增加师生操作负担。"),
        ("【P2】数据隐私与知情可控：", "学生可见自己的学习数据，明确采集范围与用途；管理指标应服务于教学改进而非形式化考核。"),
    ]
    for prefix, text in items:
        add_para(doc, text, indent=True, bold_prefix=prefix)

    add_heading(doc, "七、备注", 1)
    add_para(doc, "1. 本表公开数据来自网页检索，访问时间为 2026 年 12 月 24 日；采购公示中的覆盖数据由采购单位或供应商提供，仅作参考。", indent=True)
    add_para(doc, "2. “实际体验”与“开放式交流”部分为定性结论，用于补充说明问题场景，不作统计推断。", indent=True)
    add_para(doc, "3. 详细分析见《行业和领域软件调研分析报告——以高校学生在线学习与学业管理服务为例》。", indent=True)

    doc.save(RECORD_PATH)
    return RECORD_PATH


# ---------------------------------------------------------------------------
# 文档二：行业和领域软件调研分析报告
# ---------------------------------------------------------------------------
def build_report():
    doc = new_document()
    doc.core_properties.title = "行业和领域软件调研分析报告——以高校学生在线学习与学业管理服务为例"
    doc.core_properties.author = "伍宇钊"
    add_doc_title(doc, "行业和领域软件调研分析报告", "——以高校学生在线学习与学业管理服务为例")

    add_para(doc, "伍宇钊    2026 年 12 月", indent=False).alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(doc, "摘要", 1)
    add_para(doc, "在线学习已成为高校教学的重要组成部分，但学生面对的是多个平台并存的碎片化学习环境。本报告综合 CNNIC 统计报告、公开采购公示、学术论文与实际使用体验，对高校在线学习与学业管理类软件进行调研。研究发现，现有软件在课程管理、资源供给和课堂互动方面已较为成熟，但普遍存在“重管理轻学习、多平台数据割裂、课程资源非结构化、答疑缺乏课程上下文、学习过程数据不向学生开放”等问题。报告据此梳理出学习任务聚合、课程资料结构化、基于课程材料的可信答疑、个人学习档案与复习闭环、跨平台数据互通五个需由软件介入解决的核心问题，并给出分析与建议。", indent=True)
    add_para(doc, "关键词：在线学习；学业管理；学习通；雨课堂；学习分析；生成式人工智能", indent=True)

    add_heading(doc, "一、调研背景与目的", 1)
    add_para(doc, "随着教育数字化战略的推进，高校教学的各个环节——选课、签到、作业、考试、资料分发、答疑、成绩管理——越来越多地依赖软件平台。与此同时，学生的学习并不局限在单一平台：一门课可能同时使用学习通的作业、雨课堂的随堂测验、中国大学MOOC 的补充视频和班级微信群里的临时通知。多平台并存本意是提供更丰富的教学手段，却也可能给学生带来额外的认知负担。", indent=True)
    add_para(doc, "本次调研的目的有三：其一，了解高校在线学习与学业管理服务的行业发展状况；其二，识别学生在真实使用中的核心痛点与实际需求；其三，分析现有软件的功能实现程度、使用体验与技术特点，归纳共性不足，明确需要软件介入解决的核心问题，为后续的软件设计提供依据。", indent=True)

    add_heading(doc, "二、调研对象与方法", 1)
    add_para(doc, "调研时间为 2026 年 12 月，调研对象为高校学生在线学习与学业管理类软件。重点覆盖学习通（超星）、雨课堂、中国大学MOOC、学堂在线、智慧树等教学平台，以及微信/QQ 群、网盘、笔记软件、通用 AI 助手等被学生广泛用于学业管理的通用工具。", indent=True)
    add_para(doc, "调研方法包括四类：一是文献查阅，包括 CNNIC《中国互联网络发展状况统计报告》、教育部公开的慕课数据以及多篇关于大学生在线学习和生成式 AI 使用的学术论文；二是线上资料搜集，包括平台官网的功能说明和高校采购公示中披露的使用数据；三是实际体验，调研人使用学习通、雨课堂、中国大学MOOC 完成课件学习、签到、作业提交、在线测验等操作；四是与同班同学进行开放式交流，获得关于使用习惯与困扰的定性反馈。", indent=True)

    add_heading(doc, "三、高校在线学习与学业管理服务的发展现状", 1)
    add_heading(doc, "3.1 政策与基础设施持续完善", 2)
    add_para(doc, "在线教育的用户基础已经相当可观。CNNIC 第 57 次《中国互联网络发展状况统计报告》显示，截至 2025 年 12 月，我国在线教育用户规模达 3.27 亿人〔1〕；第 56 次报告的数据则是截至 2025 年 6 月的 2.93 亿人，国家智慧教育平台注册用户 1.64 亿人〔2〕。在高等教育层面，教育部 2024 年披露的数据显示，全国上线慕课超过 7.68 万门，注册用户 4.54 亿，学习人次达 12.77 亿，在校生获得的慕课学分认定达 4.15 亿人次〔3〕。这些数据说明，在线学习已经从教学的补充手段变成了常态化基础设施。", indent=True)
    add_heading(doc, "3.2 形成“综合 LMS + 课堂互动 + MOOC”的平台格局", 2)
    add_para(doc, "综合学习管理系统（LMS）以学习通（超星）为代表。高校的单一来源采购公示显示，超星“一平三端”在全国拥有正式高校用户近 1400 所，公办本科覆盖率超过 55%，已在全国近 50 所双一流高校部署〔4〕；其尔雅通识课被 1700 多所学校选用，累计 4000 万人次修读〔5〕。学习通覆盖了“建课—授课—资料—作业—考试—学情分析”的完整流程，是校内教学的主平台。", indent=True)
    add_para(doc, "课堂互动工具以雨课堂为代表。雨课堂由清华大学与学堂在线联合研发，以 PowerPoint 插件和微信端为入口，把弹幕、随堂测验、直播、回放嵌进课堂，降低了教师和学生的使用门槛。截至 2024 年底，学堂在线已汇聚万门慕课，全球学习者累计超过 1.44 亿人，选课人次达 11.4 亿〔6〕。", indent=True)
    add_para(doc, "MOOC 平台方面，中国大学MOOC 上线 1.3 万余门在线课程，注册用户超过 5000 万，选课人次超过 2 亿，已为 1200 多所高校和机构提供平台服务〔7〕。MOOC 资源丰富、课程体系完整，但大多是面向社会开放的课程，与本校课程的具体要求和教学进度并不一致。", indent=True)
    add_heading(doc, "3.3 学生行为：多平台并存与生成式 AI 的普及", 2)
    add_para(doc, "PLOS ONE 2026 年一项覆盖 8616 名中国大学生的调查发现，多平台在线学习存在一种“悖论”：学生认可平台在自主学习和师生互动方面的价值，但同时感受到认知负荷增加与教学张力〔8〕。这提示平台数量的增加并不必然带来更好的学习体验。", indent=True)
    add_para(doc, "在平台之外，生成式 AI 正迅速成为学生的“学习助手”。中北大学学报 2025 年对 927 名大学生的调查显示，中国高校的 GenAI 普及率较高，使用频率从高到低依次为科研活动、课程学习、日常生活、升学求职〔9〕。教育部职业教育发展中心 2025 年对 8 个省份 2000 余名高职学生的调查显示，日均使用 AI 工具的学生占比超过 70%，豆包、DeepSeek 的使用占比分别为 87.5% 和 76.3%〔10〕。这说明学生已经在用通用 AI 工具“自补”学习支持，但这类工具并不了解学生的课程材料。", indent=True)

    add_heading(doc, "四、核心痛点与实际需求", 1)
    add_heading(doc, "4.1 平台分散、入口割裂，切换成本高", 2)
    add_para(doc, "一名学生一学期往往同时使用三个以上教学平台，再加上微信群、QQ群、网盘和邮箱，学习入口高度分散。每新增一个平台，就多一套账号、一套通知规则和一种操作习惯；平台之间缺少数据互通，课表、作业、资料、成绩无法在一个地方汇总。学生真正需要的是统一的“学习工作台”，而不是更多的 App。", indent=True)
    add_heading(doc, "4.2 任务与通知碎片化，容易遗漏", 2)
    add_para(doc, "作业截止时间在平台公告里，考试安排在学习通或教务系统里，教师临时调整的通知在群聊里，讲座信息在公众号里。消息在群聊中被迅速淹没，很多学生只能靠截图、备忘录和互相提醒来记住 DDL。缺少一个能够自动聚合、按时间排序、支持倒计时提醒的任务中心，是当下最直接的空白。", indent=True)
    add_heading(doc, "4.3 课程资源非结构化，检索与复习困难", 2)
    add_para(doc, "课件多为 PPT/PDF 长文档，平台通常只提供按文件名排列的列表，最多支持关键词检索；知识点之间的关联、每页对应的章节、重点概念与例题的位置，往往要学生自己标注。复习时，学生要在多个文件夹和平台之间反复翻找，“找得到”和“学得会”之间还有很大距离。学生需要的是能够自动抽取目录与知识点、支持问答式检索、并保留出处的资料组织方式。", indent=True)
    add_heading(doc, "4.4 答疑不够个性化，可信度不足", 2)
    add_para(doc, "课堂时间有限，教师难以对每位学生的问题逐一解答；平台讨论区回复慢、质量参差；学生因此大量转向豆包、DeepSeek 等通用 AI。通用 AI 表达流畅、响应快，但缺少课程上下文：它不知道教师的要求、教材的版本和课件的表述，回答可能与本课程不一致，甚至出现事实性错误（幻觉）。学生真正需要的是“基于本课程材料的、带出处引用的答疑”，而不是泛化的答案。", indent=True)
    add_heading(doc, "4.5 学习过程数据不可见，缺少反馈闭环", 2)
    add_para(doc, "现有平台掌握了大量学习行为数据——观看时长、作业得分、测验正确率、签到记录——但这些数据主要以“学情统计”的形式服务于教师和管理人员，学生本人很难看到自己的掌握度变化、薄弱知识点和复习建议。学习数据没有回流到学生，学生就无法据此调整策略，数据也就失去了育人的价值。", indent=True)
    add_heading(doc, "4.6 高峰期稳定性与移动端体验有待提升", 2)
    add_para(doc, "在集中签到、统一考试、作业截止前的高峰时段，平台容易出现加载慢、页面超时等现象；部分平台移动端功能不完备，个别操作只能在电脑端完成。对于只有一部手机的学生而言，这些体验问题会直接影响使用意愿，甚至造成错过作业或考试的风险。", indent=True)
    add_heading(doc, "4.7 形式化管理与隐私边界", 2)
    add_para(doc, "签到、观看时长等指标容易催生代签、刷课等应付行为，使管理数据失真；同时，学习行为被平台大量采集，学生对数据的使用范围缺乏知情与控制。软件设计需要在“可信的教学管理”与“尊重学生隐私”之间取得平衡：采集应当必要且有边界，数据应当对学生本人可见、可控。", indent=True)

    add_heading(doc, "五、典型软件的功能实现程度、使用体验与技术特点", 1)
    add_heading(doc, "5.1 学习通（超星）：覆盖最全，但体验偏重", 2)
    add_para(doc, "学习通覆盖课程建设、资料上传、签到、作业、在线考试、直播、通识课学习和学情统计，几乎囊括教学全流程，功能实现程度高，高校采用面广。使用体验上，常用功能（签到、作业、考试）能找到，但入口多、层级深，页面相对偏重，高峰时段有加载缓慢的情况。技术特点上，它是集中式 SaaS 加移动端 App，依托超星的数字资源与题库，具备大数据学情统计能力。其不足在于：以管理和考核为导向，对学生个性化学习的支持较弱；资源以文件为单位组织，跨课程检索与关联不足；与其他平台的数据基本不互通。", indent=True)
    add_heading(doc, "5.2 雨课堂：课堂互动体验好，课后环节偏弱", 2)
    add_para(doc, "雨课堂以 PowerPoint 插件和微信端为入口，支持课前推送、课堂签到、随堂测验、弹幕投稿、直播、回放和“克隆班”。它在课堂实时互动方面的实现程度很高：教师直接在 PPT 中操作，学生用微信即可参与，学习成本低。缺点是它主要服务于课堂的 45 分钟，课后复习、作业管理和长周期学情跟踪相对薄弱，过度依赖网络和课堂节奏。技术上，它是 PPT 插件、微信服务号与实时音视频的组合，与教学现场耦合紧密，强调低门槛。", indent=True)
    add_heading(doc, "5.3 中国大学MOOC 与学堂在线：资源体系化，但与校内课程脱节", 2)
    add_para(doc, "这两家平台的优势在于体系化的视频课程、章节测验、讨论区、认证证书和 SPOC 服务，课程数量和建设质量在国内处于领先。使用体验上，它们适合自学和补充学习，视频清晰、结构完整；但与本校教学进度和教师要求不一致，讨论区答疑依赖他人，课程完成率难以保证。技术特点是以视频分发、SPOC 开班和学习行为记录为主。其局限是课程之间相互孤立，缺少与校内课程、班级和教师的直接衔接，难以提供个性化的学习支持。", indent=True)
    add_heading(doc, "5.4 群聊、网盘与笔记工具：灵活，但难以沉淀", 2)
    add_para(doc, "微信群/QQ 群用于通知和临时沟通，网盘用于资料共享，Notion、Obsidian、Anki 用于个人笔记、知识库与间隔重复复习。这些工具自由度高、上手容易，但信息按时间流排列，容易被淹没；过期链接和重复文件多，需要学生自己整理维护；Anki 的间隔重复便于记忆类课程，但卡片制作成本高。它们都是通用工具，不具备课程语义，不联动教师布置的任务，无法形成“课程—任务—资料—复习”的闭环。", indent=True)
    add_heading(doc, "5.5 通用 AI 助手：答疑快，但不受课程约束", 2)
    add_para(doc, "豆包、DeepSeek、Kimi 等通用 AI 助手具备自然语言问答、文档总结、代码解释、作文润色等能力，学生使用频率高〔9〕〔10〕。使用体验上，它们随时可用、表达清晰，但回答可能偏离课程要求甚至出现错误，也不会保留系统的学习过程记录。技术上，它们以大规模语言模型为基础，部分产品加入了检索增强，但知识以通用知识为主。其不足是缺少课程材料上下文与可信引用，没有错题本、掌握度等学习档案，同时也给学术诚信带来新的挑战。", indent=True)

    add_heading(doc, "六、现有软件的共性不足与局限", 1)
    add_para(doc, "综合以上分析，现有软件存在七点共性不足：", indent=True)
    for t in [
        "第一，重管理、轻学习。现有平台把资源建设、签到、考试、统计作为核心，直接面向学生“学会”的支持不足。",
        "第二，平台割裂、数据孤岛。账号、课程、任务、资料分散在不同平台，缺乏跨平台的聚合入口。",
        "第三，资源“堆”而不“理”。文件级存储使得内容不可检索、不可关联、不可追溯。",
        "第四，智能功能停留在“推荐 + 题库”。缺少结合本校课程材料的个性化答疑与学习路径。",
        "第五，学习数据单向流向教师。学生看不到自己的掌握情况，“学习—反馈—调整”的闭环缺失。",
        "第六，体验与稳定性不足。高峰卡顿、移动端功能不全、操作层级较深。",
        "第七，通用 AI 工具缺少教育约束。无课程上下文、无出处、无过程记录，可能误导学生。",
    ]:
        add_para(doc, t, indent=True)

    add_heading(doc, "七、需要软件介入解决的核心问题", 1)
    add_para(doc, "结合痛点与现有软件分析，按优先级梳理出以下核心问题：", indent=True)
    ordered = [
        ("1. 学习任务聚合与提醒（P0）。", "把课表、作业、考试、通知、DDL 聚合到统一的任务视图，支持自动提取、倒计时和提醒，降低“漏交”风险。"),
        ("2. 课程资料的结构化处理与检索（P0）。", "对 PPT/PDF 课件进行自动解析，抽取目录、知识点和关键概念，支持按知识点检索并定位原文。"),
        ("3. 基于课程材料的可信答疑（P0）。", "以课程资料为知识来源，提供带出处的问答，明确区分“课程材料中的内容”与“通用知识”，控制幻觉。"),
        ("4. 个人学习档案与复习闭环（P1）。", "记录提问、错题、测验结果和学习进度，形成学生可见的掌握度画像，并结合间隔重复生成复习计划。"),
        ("5. 跨平台数据互通与轻量化课堂互动（P1）。", "开放课表导入、日历订阅和通知接入；课堂互动保持低门槛，不额外增加教师和学生的操作负担。"),
        ("6. 数据隐私与知情可控（P2）。", "学生可见自己的学习数据，明确采集范围与用途；管理指标应服务于教学改进，而非形式化考核。"),
    ]
    for prefix, text in ordered:
        add_para(doc, text, indent=True, bold_prefix=prefix)

    add_heading(doc, "八、结论与建议", 1)
    add_para(doc, "高校在线学习与学业管理软件已经形成了以学习通、雨课堂、中国大学MOOC 为代表的成熟市场，基础功能覆盖充分，行业的主要矛盾已经从“有没有平台”转向“平台之间是否协同、平台能否真正支持学生学懂”。现有软件的共性局限在于：它们是面向教学管理的工具，而不是面向学生学习的伙伴。通用 AI 的普及说明学生对即时、个性化支持有强烈需求，但通用工具无法承担“基于课程、可追溯、可验证”的学习支持。", indent=True)
    add_para(doc, "对软件开发者而言，机会在于以“学生一学期的一门课”为基本场景，构建轻量、聚合、可信的学习助手：向上聚合分散的任务与资料，向下沉淀个人学习档案，在中间用课程材料支撑的问答和复习闭环把“管理”转化为“学习”。对学校而言，应谨慎评估平台堆叠带来的认知负荷，推进数据互通与选型整合，并在引入智能功能时明确数据使用的边界。只有当软件不再增加负担、而是减少切换与记忆成本时，它才真正解决了这个领域的问题。", indent=True)

    add_heading(doc, "参考文献", 1)
    refs = [
        "[1] 中国互联网络信息中心. 第57次《中国互联网络发展状况统计报告》（截至2025年12月，在线教育用户规模3.27亿）[EB/OL]. 媒体转引，2026-02-06. https://www.163.com/dy/article/KL3FGSUH05268MTU.html",
        "[2] 中国互联网络信息中心. 第56次《中国互联网络发展状况统计报告》（截至2025年6月，在线教育用户2.93亿，国家智慧教育平台注册用户1.64亿）[EB/OL]. 2025-07-21. https://k.sina.cn/article_2409482243_8f9dc803020018qgw.html",
        "[3] 人民日报. 拓宽教学边界 共享优质资源（我国慕课学习人次达12.77亿，上线课程超7.68万门）[EB/OL]. 2024-05-15. https://www.gov.cn/yaowen/liebiao/202405/content_6951003.htm",
        "[4] 浙江工商大学. 超星“一平三端智慧教学综合服务平台”项目单一来源采购公示[EB/OL]. 2024-10-13. http://www.ccgp.gov.cn/cggg/dfgg/dylygg/202410/t20241013_23356649.htm",
        "[5] 南京信息工程大学. 2024-2025学年超星尔雅学习通网课学习平台续约服务项目单一来源公示[EB/OL]. 2024-07-04. https://zbc.nuist.edu.cn/2024/0704/c3469a248257/page.htm",
        "[6] 中国教育报. 擦亮中国慕课平台“金招牌”[EB/OL]. 2025-01-13. http://edu.youth.cn/wzlb/202501/t20250113_15768649.htm",
        "[7] 山东财经大学. 2024年大学MOOC在线开放课程、雨课堂升级、Adobe软件使用权采购项目01包（第二次）单一来源公示[EB/OL]. 2024-05-20. https://xxgk.sdtbu.edu.cn/info/1148/11643.htm",
        "[8] Cognitive load and pedagogical tension in multi-platform online learning: Evidence from Chinese higher education[J]. PLOS ONE, 2026. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0347566",
        "[9] 大学生使用生成式人工智能的特征、群组差异和潜在问题[J]. 中北大学学报（社会科学版）, 2025, 41: 43-55. https://publish.cnki.net/journal/portal/hgxs/client/paper/c4bb19e560f58242dc722738a06a049a",
        "[10] 教育部职业教育发展中心团支部. 跨越“应用鸿沟”走向能力内化——高职学生AI素养现状调查[EB/OL]. 2025-09. 媒体转引：https://m.sohu.com/a/981259772_243614/",
    ]
    for ref in refs:
        p = add_para(doc, ref, indent=False, size=9.5)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(4)

    doc.save(REPORT_PATH)
    return REPORT_PATH


if __name__ == "__main__":
    r1 = build_record()
    r2 = build_report()
    print("生成完成：")
    print(r1)
    print(r2)
