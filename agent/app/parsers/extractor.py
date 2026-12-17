"""课件文本提取：PDF 用 pypdf，.docx 用 python-docx，提取后交给 cleaner 清洗。

只抽取文档里的文字，不做 OCR；扫描版 PDF 抽不到文字时给出可读原因。
"""

from __future__ import annotations

from pathlib import Path

from app.parsers.cleaner import clean_text


class ParseError(Exception):
    """文本提取失败；message 直接是面向学生的中文原因。"""


def extract_text(path: Path) -> str:
    """按扩展名提取并清洗文本；失败抛 ParseError。"""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        raw = _extract_pdf(path)
    elif suffix == ".docx":
        raw = _extract_docx(path)
    elif suffix == ".doc":
        raise ParseError("暂不支持旧版 .doc 格式，请另存为 .docx 后重新上传")
    else:
        raise ParseError(f"不支持的课件类型：{suffix or '未知'}")

    cleaned = clean_text(raw)
    if not cleaned.strip():
        raise ParseError("未提取到文字（疑似扫描件）")
    return cleaned


def _extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - 依赖缺失时的兜底
        raise ParseError("服务器缺少 PDF 解析组件（pypdf）") from exc

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ParseError("PDF 已加密，无法解析")
        pages: list[str] = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:  # noqa: BLE001 单页失败不影响其余页
                pages.append("")
        return "\n\n".join(page for page in pages if page.strip())
    except ParseError:
        raise
    except Exception as exc:  # noqa: BLE001 pypdf 对损坏文件会抛多种异常
        raise ParseError("PDF 文件无法读取，可能已损坏") from exc


def _extract_docx(path: Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover - 依赖缺失时的兜底
        raise ParseError("服务器缺少 Word 解析组件（python-docx）") from exc

    try:
        document = Document(str(path))
    except Exception as exc:  # noqa: BLE001
        raise ParseError("Word 文件无法读取，可能已损坏") from exc

    parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)
