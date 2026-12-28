"""旧版 Word（.doc）文本提取测试。

用合成的片段表（PlcPcd）验证解码逻辑，并用仓库内真实的 .doc 报告验证端到端提取。
"""

from __future__ import annotations

import struct
from pathlib import Path

import pytest

from app.parsers.extractor import (
    ParseError,
    _repair_symbol_font_pua,
    _text_from_clx,
    _text_from_plc,
    extract_text,
)

SAMPLE_DOC = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "202406120225伍宇钊软工2402 软件实验报告册(软件工程).doc"
)


def _plc(cps: list[int], pieces: list[int]) -> bytes:
    data = b"".join(struct.pack("<I", cp) for cp in cps)
    for fc in pieces:
        data += struct.pack("<H", 0) + struct.pack("<I", fc) + struct.pack("<H", 0)
    return data


def test_text_from_plc_reads_unicode_and_compressed_pieces():
    word = bytearray(256)
    unicode_bytes = "极限".encode("utf-16-le")
    word[0:len(unicode_bytes)] = unicode_bytes
    word[100:103] = b"abc"
    plc = _plc([0, 2, 5], [0, (100 * 2) | 0x40000000])

    assert _text_from_plc(plc, bytes(word), 0x0409) == "极限abc"


def test_text_from_plc_decodes_chinese_compressed_piece():
    word = bytearray(64)
    raw = "极限".encode("gbk")
    word[10:10 + len(raw)] = raw
    # 压缩片段中每个字节对应一个“字符”位置，所以 cp 长度按字节数给
    plc = _plc([0, len(raw)], [(10 * 2) | 0x40000000])

    assert _text_from_plc(plc, bytes(word), 0x0804) == "极限"


def test_text_from_clx_skips_prc_then_reads_pcdt():
    word = bytearray(64)
    raw = "hi".encode("utf-16-le")
    word[0:len(raw)] = raw
    plc = _plc([0, 2], [0])
    clx = (
        b"\x01"
        + struct.pack("<H", 2)
        + b"\x00\x00"
        + b"\x02"
        + struct.pack("<I", len(plc))
        + plc
    )

    assert _text_from_clx(clx, bytes(word), 0x0409) == "hi"


def test_repairs_symbol_font_private_use_glyphs():
    raw = "\uf065 \uf03c X\uf022\uf065\uf03e\uf0a5"
    assert _repair_symbol_font_pua(raw) == "ε < X∀ε>∞"


def test_extract_text_rejects_corrupt_doc(tmp_path):
    path = tmp_path / "broken.doc"
    path.write_bytes(b"not a word document")

    with pytest.raises(ParseError) as exc_info:
        extract_text(path)

    assert "Word 文件无法读取" in str(exc_info.value)


@pytest.mark.skipif(not SAMPLE_DOC.is_file(), reason="仓库中没有示例 .doc 文件")
def test_extract_real_doc_sample():
    text = extract_text(SAMPLE_DOC)

    assert "实验报告" in text
    assert "软件工程" in text
    assert len(text) > 1000
