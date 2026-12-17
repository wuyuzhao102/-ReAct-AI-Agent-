"""课件文本提取：PDF 用 pypdf，.docx 用 python-docx，旧版 .doc 用 olefile。

只抽取文档里的文字，不做 OCR；扫描版 PDF 抽不到文字时给出可读原因。
"""

from __future__ import annotations

import struct
from pathlib import Path

from app.parsers.cleaner import clean_text

# Word 97-2003 二进制格式（.doc）相关常量
_DOC_WIDENT = 0xA5EC
_DOC_MIN_NFIB = 193
_DOC_F_ENCRYPTED = 0x0100
_DOC_F_WHICH_TABLE = 0x0200
_DOC_FC_CLX_OFFSET = 0x01A2
_DOC_CHINESE_LIDS = {0x0804, 0x0404, 0x0C04, 0x1004, 0x1404}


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
        raw = _extract_doc(path)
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


def _extract_doc(path: Path) -> str:
    """旧版 Word（.doc）：读取 WordDocument 流的片段表（piece table）拼出正文。"""
    try:
        import olefile
    except ImportError as exc:  # pragma: no cover - 依赖缺失时的兜底
        raise ParseError("服务器缺少 Word 解析组件（olefile）") from exc

    try:
        with olefile.OleFileIO(str(path)) as ole:
            if not ole.exists("WordDocument"):
                raise ParseError("Word 文件无法读取，可能已损坏")
            word = ole.openstream("WordDocument").read()
            if (
                len(word) < _DOC_FC_CLX_OFFSET + 8
                or struct.unpack_from("<H", word, 0)[0] != _DOC_WIDENT
            ):
                raise ParseError("Word 文件无法读取，可能已损坏")
            n_fib = struct.unpack_from("<H", word, 2)[0]
            if n_fib < _DOC_MIN_NFIB:
                raise ParseError("暂不支持 Word 95 及更早版本的 .doc，请另存为 .docx 后重新上传")
            flags = struct.unpack_from("<H", word, 0x0A)[0]
            if flags & _DOC_F_ENCRYPTED:
                raise ParseError("Word 文档已加密，无法解析")
            lid = struct.unpack_from("<H", word, 0x06)[0]
            table_name = "1Table" if flags & _DOC_F_WHICH_TABLE else "0Table"
            if not ole.exists(table_name):
                raise ParseError("Word 文件无法读取，可能已损坏")
            table = ole.openstream(table_name).read()
            fc_clx, lcb_clx = struct.unpack_from("<II", word, _DOC_FC_CLX_OFFSET)
            if lcb_clx == 0 or fc_clx + lcb_clx > len(table):
                raise ParseError("Word 文件缺少正文数据")
            text = _text_from_clx(table[fc_clx:fc_clx + lcb_clx], word, lid)
    except ParseError:
        raise
    except Exception as exc:  # noqa: BLE001 olefile 对损坏文件会抛多种异常
        raise ParseError("Word 文件无法读取，可能已损坏") from exc

    # Word 用 \r 表示段落结束，换成空行让 clean_text 保留段落结构，而不是把整篇合并成一行
    return text.replace("\r", "\n\n").replace("\x07", "\n\n")


def _text_from_clx(clx: bytes, word: bytes, lid: int) -> str:
    """在 CLX 中跳过 Prc，定位 Pcdt（片段表）并拼回正文。"""
    index = 0
    while index < len(clx):
        tag = clx[index]
        if tag == 0x01:  # Prc：格式属性修改，与正文无关
            if index + 3 > len(clx):
                break
            size = struct.unpack_from("<H", clx, index + 1)[0]
            index += 3 + size
        elif tag == 0x02:  # Pcdt：片段表
            if index + 5 > len(clx):
                break
            size = struct.unpack_from("<I", clx, index + 1)[0]
            return _text_from_plc(clx[index + 5:index + 5 + size], word, lid)
        else:
            break
    raise ParseError("Word 文件正文格式无法解析")


def _text_from_plc(plc: bytes, word: bytes, lid: int) -> str:
    if len(plc) < 16 or (len(plc) - 4) % 12 != 0:
        raise ParseError("Word 文件正文格式无法解析")
    count = (len(plc) - 4) // 12
    cps = [struct.unpack_from("<I", plc, 4 * i)[0] for i in range(count + 1)]
    pcd_base = 4 * (count + 1)
    parts: list[str] = []
    for i in range(count):
        length = cps[i + 1] - cps[i]
        if length <= 0:
            continue
        pcd = plc[pcd_base + 8 * i:pcd_base + 8 * i + 8]
        fc = struct.unpack_from("<I", pcd, 2)[0]
        if fc & 0x40000000:  # 压缩片段：单字节字符
            start = (fc & 0x3FFFFFFF) // 2
            parts.append(_decode_compressed_piece(word[start:start + length], lid))
        else:  # Unicode 片段：UTF-16LE
            parts.append(word[fc:fc + length * 2].decode("utf-16-le", errors="replace"))
    return "".join(parts)


def _decode_compressed_piece(raw: bytes, lid: int) -> str:
    # Word 的压缩片段按文档语言对应的 ANSI 代码页解码；中文文档用 GBK
    if lid in _DOC_CHINESE_LIDS:
        return raw.decode("gbk", errors="replace")
    return raw.decode("cp1252", errors="replace")
