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

# PDF 的 Symbol 字体没有 ToUnicode 时，pypdf 会把 0x20-0xFF 的字符码写成
# U+F020-U+F0FF。这里保存 Adobe Symbol 编码到 Unicode 的对应表，避免数学符号变成方框。
_SYMBOL_FONT_CODEPOINTS = tuple(
    int(value, 16)
    for value in """
    0x0020 0x0021 0x2200 0x0023 0x2203 0x0025 0x0026 0x220B 0x0028 0x0029 0x2217 0x002B
    0x002C 0x2212 0x002E 0x002F 0x0030 0x0031 0x0032 0x0033 0x0034 0x0035 0x0036 0x0037
    0x0038 0x0039 0x003A 0x003B 0x003C 0x003D 0x003E 0x003F 0x2245 0x0391 0x0392 0x03A7
    0x2206 0x0395 0x03A6 0x0393 0x0397 0x0399 0x03D1 0x039A 0x039B 0x039C 0x039D 0x039F
    0x03A0 0x0398 0x03A1 0x03A3 0x03A4 0x03A5 0x03C2 0x2126 0x039E 0x03A8 0x0396 0x005B
    0x2234 0x005D 0x22A5 0x005F 0xF8E5 0x03B1 0x03B2 0x03C7 0x03B4 0x03B5 0x03C6 0x03B3
    0x03B7 0x03B9 0x03D5 0x03BA 0x03BB 0x03BC 0x03BD 0x03BF 0x03C0 0x03B8 0x03C1 0x03C3
    0x03C4 0x03C5 0x03D6 0x03C9 0x03BE 0x03C8 0x03B6 0x007B 0x007C 0x007D 0x223C 0x007F
    0x0080 0x0081 0x0082 0x0083 0x0084 0x0085 0x0086 0x0087 0x0088 0x0089 0x008A 0x008B
    0x008C 0x008D 0x008E 0x008F 0x0090 0x0091 0x0092 0x0093 0x0094 0x0095 0x0096 0x0097
    0x0098 0x0099 0x009A 0x009B 0x009C 0x009D 0x009E 0x009F 0x20AC 0x03D2 0x2032 0x2264
    0x2044 0x221E 0x0192 0x2663 0x2666 0x2665 0x2660 0x2194 0x2190 0x2191 0x2192 0x2193
    0x00B0 0x00B1 0x2033 0x2265 0x00D7 0x221D 0x2202 0x2022 0x00F7 0x2260 0x2261 0x2248
    0x2026 0xF8E6 0xF8E7 0x21B5 0x2135 0x2111 0x211C 0x2118 0x2297 0x2295 0x2205 0x2229
    0x222A 0x2283 0x2287 0x2284 0x2282 0x2286 0x2208 0x2209 0x2220 0x2207 0xF6DA 0xF6D9
    0xF6DB 0x220F 0x221A 0x22C5 0x00AC 0x2227 0x2228 0x21D4 0x21D0 0x21D1 0x21D2 0x21D3
    0x25CA 0x2329 0xF8E8 0xF8E9 0xF8EA 0x2211 0xF8EB 0xF8EC 0xF8ED 0xF8EE 0xF8EF 0xF8F0
    0xF8F1 0xF8F2 0xF8F3 0xF8F4 0x00F0 0x232A 0x222B 0x2320 0xF8F5 0x2321 0xF8F6 0xF8F7
    0xF8F8 0xF8F9 0xF8FA 0xF8FB 0xF8FC 0xF8FD 0xF8FE 0x00FF
    """.split()
)


def _repair_symbol_font_pua(text: str) -> str:
    """还原 Symbol 字体被写成私用区的字符，例如 U+F065 → ε。"""
    chars: list[str] = []
    for char in text:
        codepoint = ord(char)
        index = codepoint - 0xF020
        mapped_char = char
        if 0 <= index < len(_SYMBOL_FONT_CODEPOINTS):
            mapped = _SYMBOL_FONT_CODEPOINTS[index]
            # 0x7F-0x9F 在 Symbol 表中没有可读字符，交给 cleaner 统一清理。
            if (0x20 <= mapped <= 0x7E or mapped >= 0xA0) and not 0xE000 <= mapped <= 0xF8FF:
                mapped_char = chr(mapped)
        chars.append(mapped_char)
    return "".join(chars)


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
                pages.append(_repair_symbol_font_pua(page.extract_text() or ""))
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
