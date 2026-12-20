"""把清洗后的课件文本切成小节与段落。

小节标题的判定规则与「习题生成」工具共用，保证同一份课件在解析、
检索、出题时切出来的小节名称一致；业务层也可以直接用这里的结果
写入 t_courseware_text 与 t_knowledge_node。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 小节标题特征：1.2 / 1.2 极限 / 一、 / 第一章 / 第 3 部分
_HEADING_PREFIX = re.compile(
    r"^(?:"
    r"\d+(?:\.\d+)+(?:\s+|、|\.\s*)?"
    r"|\d+[、.．]\s*"
    r"|[一二三四五六七八九十]+[、.．]\s*"
    r"|第\s*[一二三四五六七八九十\d]+\s*(?:章|节|部分|讲)"
    r")"
)
_CJK_CHAR = re.compile(r"[\u4e00-\u9fff]")
# 无编号的短标题只接受纯中文（可带全角括号、顿号、数字），排除公式与句子碎片。
_PLAIN_HEADING_TEXT = re.compile(r"^[\u4e00-\u9fff（）()、\d\s]+$")

SECTION_MAX_LENGTH = 128


def is_heading(line: str) -> bool:
    """识别章节编号标题或纯中文短标题，避免公式碎片混进图谱。"""
    line = (line or "").strip()
    if not line or len(line) > 32 or line.endswith(("。", "；", "！", "？")):
        return False
    match = _HEADING_PREFIX.match(line)
    if match:
        rest = line[match.end():]
        return len(_CJK_CHAR.findall(rest)) >= 2
    return (
        len(line) <= 16
        and len(_CJK_CHAR.findall(line)) >= 4
        and bool(_PLAIN_HEADING_TEXT.fullmatch(line))
    )


@dataclass(frozen=True)
class TextParagraph:
    """解析出来的一个段落，对应 t_courseware_text 的一行。"""

    seq: int
    section: str | None
    content: str


def split_sections(text: str) -> list[tuple[str, str]]:
    """按小标题切分：[(标题, 正文), ...]；正文不足 20 字的小节丢弃（出题用）。"""
    sections: list[tuple[str, str]] = []
    title = ""
    body: list[str] = []

    for line in (text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        if is_heading(line):
            if body:
                sections.append((title or "本节", " ".join(body)))
            title, body = line, []
        else:
            body.append(line)
    if body:
        sections.append((title or "本节", " ".join(body)))

    return [(t, b) for t, b in sections if len(b) >= 20]


def split_paragraphs(text: str) -> list[TextParagraph]:
    """按空行与标题切分段落，并记录每段所属小节。"""
    paragraphs: list[TextParagraph] = []
    section: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        content = " ".join(part.strip() for part in buffer if part.strip()).strip()
        buffer = []
        if content:
            paragraphs.append(
                TextParagraph(seq=len(paragraphs) + 1, section=section, content=content)
            )

    for raw in (text or "").split("\n"):
        line = raw.strip()
        if not line:
            flush()
            continue
        if is_heading(line):
            flush()
            section = line[:SECTION_MAX_LENGTH]
            continue
        buffer.append(line)
    flush()

    if not paragraphs and (text or "").strip():
        # 通篇只有标题没有正文时保留整段文字，避免知识点没有可溯源的正文
        paragraphs.append(TextParagraph(seq=1, section=None, content=text.strip()))
    return paragraphs


def section_titles(paragraphs: list[TextParagraph]) -> list[str]:
    """按出现顺序去重，返回有小节归属的标题列表。"""
    titles: list[str] = []
    for paragraph in paragraphs:
        if paragraph.section and paragraph.section not in titles:
            titles.append(paragraph.section)
    return titles
