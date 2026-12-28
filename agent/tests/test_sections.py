"""课件分节与段落切分测试。"""

from __future__ import annotations

from app.parsers.sections import (
    is_heading,
    section_titles,
    split_paragraphs,
    split_sections,
)


def test_is_heading_recognizes_numbered_and_chinese_titles():
    assert is_heading("1.1 极限的定义")
    assert is_heading("第一章 极限")
    assert is_heading("一、导论")
    assert is_heading("实验报告（第 1 次）")
    assert not is_heading("当 x 趋近于 0 时，函数值趋近于常数 A。")
    assert not is_heading("")


def test_is_heading_ignores_formula_fragments_from_pdf():
    for line in ("lim 𝑥→+∞", "arc𝑡𝑎𝑛𝑥不存在.", ",0>∀ε", "证明证", "9", "= = ="):
        assert not is_heading(line), line


def test_split_paragraphs_assigns_section_and_increments_seq():
    text = (
        "第一章 极限\n\n"
        "1.1 极限的定义\n"
        "函数在点 x0 的某个去心邻域内有定义，当 x 无限趋近 x0 时函数值趋近常数 A。\n\n"
        "1.2 两个重要极限\n"
        "第一个重要极限：lim(x→0) sin x / x = 1。\n"
        "第二个重要极限：lim(x→∞) (1 + 1/x)^x = e。"
    )

    paragraphs = split_paragraphs(text)

    assert [p.seq for p in paragraphs] == [1, 2]
    assert paragraphs[0].section == "1.1 极限的定义"
    assert "去心邻域" in paragraphs[0].content
    assert paragraphs[1].section == "1.2 两个重要极限"
    assert "第一个重要极限" in paragraphs[1].content
    assert section_titles(paragraphs) == ["1.1 极限的定义", "1.2 两个重要极限"]


def test_split_paragraphs_falls_back_to_whole_text_when_only_heading():
    paragraphs = split_paragraphs("第一章 极限")

    assert len(paragraphs) == 1
    assert paragraphs[0].section is None
    assert paragraphs[0].content == "第一章 极限"


def test_split_sections_drops_too_short_sections():
    text = "1.1 概念\n太短\n\n1.2 导数\n" + "导数描述函数的变化率。" * 4

    sections = split_sections(text)

    assert [title for title, _ in sections] == ["1.2 导数"]


def test_empty_text_yields_no_paragraphs():
    assert split_paragraphs("") == []
    assert split_sections("") == []
