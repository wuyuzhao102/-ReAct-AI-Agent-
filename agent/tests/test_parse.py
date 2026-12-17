"""课件解析接口 /agent/parse 测试：PDF/Word 文本提取、清洗、索引与用户隔离。"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

import app.main as main
from app.store.memory import store
from app.tools.box import ToolBox

client = TestClient(main.app)

SAMPLE_DOC = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "202406120225伍宇钊软工2402 软件实验报告册(软件工程).doc"
)


@pytest.fixture(autouse=True)
def _clean_store():
    store.clear()
    yield
    store.clear()


@pytest.fixture()
def upload_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(main.settings, "upload_root", str(tmp_path))
    return tmp_path


def _build_pdf(text: str) -> bytes:
    """生成一个只含一行 ASCII 文本的最小合法 PDF。"""
    content = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    return bytes(out)


def _write_docx(path, paragraphs: list[str]) -> None:
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))


# ---------------- 正常解析 ----------------
def test_parse_docx_indexes_text_for_owner(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(folder / "limit.docx", ["第一章 极限", "两个重要极限：lim(x→0) sin x / x = 1。"])

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 101,
            "userId": 7,
            "filePath": "7/limit.docx",
            "fileName": "高数极限.docx",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 1
    assert body["charCount"] > 0
    assert body["indexed"] is True
    assert body["finished"] is True

    docs = store.list_courseware(user_id=7)
    assert len(docs) == 1
    assert docs[0].title == "高数极限.docx"
    assert "两个重要极限" in docs[0].text
    assert store.search("重要极限", user_id=7)


def test_parse_pdf_indexes_ascii_text(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    (folder / "sample.pdf").write_bytes(_build_pdf("Limit of sin x over x equals one"))

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 102,
            "userId": 7,
            "filePath": "7/sample.pdf",
            "fileName": "sample.pdf",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 1
    assert body["charCount"] > 0
    docs = store.list_courseware(user_id=7)
    assert len(docs) == 1
    assert "Limit of sin x over x" in docs[0].text


def test_parse_accepts_absolute_path(upload_dir, tmp_path):
    target = tmp_path / "absolute.docx"
    _write_docx(target, ["绝对路径课件内容"])

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 103,
            "userId": 7,
            "filePath": str(target),
            "fileName": "绝对路径.docx",
        },
    )

    assert resp.status_code == 200
    assert resp.json()["parseStatus"] == 1
    assert store.list_courseware(user_id=7)[0].title == "绝对路径.docx"


# ---------------- 失败场景（返回可读原因，不抛 500） ----------------
def test_parse_missing_file_returns_readable_failure(upload_dir):
    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 104,
            "userId": 7,
            "filePath": "7/missing.pdf",
            "fileName": "missing.pdf",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 2
    assert "不存在" in body["parseMessage"]
    assert body["indexed"] is False
    assert body["finished"] is True
    assert body["sections"] == []
    assert body["paragraphs"] == []
    assert store.list_courseware(user_id=7) == []


def test_parse_empty_document_reports_scanned_reason(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(folder / "empty.docx", [])

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 105,
            "userId": 7,
            "filePath": "7/empty.docx",
            "fileName": "扫描件.docx",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 2
    assert "未提取到文字" in body["parseMessage"]
    assert body["indexed"] is False


def test_parse_corrupt_doc_reports_reason(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    (folder / "old.doc").write_bytes(b"not-a-docx")

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 106,
            "userId": 7,
            "filePath": "7/old.doc",
            "fileName": "旧版讲义.doc",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 2
    assert "Word 文件无法读取" in body["parseMessage"]


@pytest.mark.skipif(not SAMPLE_DOC.is_file(), reason="仓库中没有示例 .doc 文件")
def test_parse_real_doc_sample(upload_dir):
    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 121,
            "userId": 7,
            "filePath": str(SAMPLE_DOC),
            "fileName": "实验报告册.doc",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 1
    assert body["charCount"] > 1000
    assert body["paragraphs"]
    assert any("实验报告" in title for title in body["sections"])


def test_parse_rejects_path_traversal(upload_dir):
    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 107,
            "userId": 7,
            "filePath": "../secret.pdf",
            "fileName": "secret.pdf",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 2
    assert "路径不合法" in body["parseMessage"]


def test_parse_request_requires_owner_and_courseware(upload_dir):
    resp = client.post(
        "/agent/parse",
        json={"coursewareId": 108, "filePath": "7/a.pdf"},
    )
    assert resp.status_code == 422


# ---------------- 索引维护 ----------------
def test_reparse_replaces_previous_index(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(folder / "v1.docx", ["旧版本知识点：导数定义"])
    _write_docx(folder / "v2.docx", ["新版本知识点：积分定义"])

    first = client.post(
        "/agent/parse",
        json={
            "coursewareId": 110,
            "userId": 7,
            "filePath": "7/v1.docx",
            "fileName": "高数.docx",
        },
    )
    second = client.post(
        "/agent/parse",
        json={
            "coursewareId": 110,
            "userId": 7,
            "filePath": "7/v2.docx",
            "fileName": "高数.docx",
        },
    )

    assert first.json()["parseStatus"] == 1
    assert second.json()["parseStatus"] == 1
    assert store.search("导数", user_id=7) == []
    assert store.search("积分", user_id=7)


def test_parse_returns_sections_and_paragraphs(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(
        folder / "sections.docx",
        [
            "第一章 极限",
            "1.1 极限的定义",
            "设函数 f(x) 在点 x0 的某个去心邻域内有定义，当 x 趋近 x0 时函数值趋近常数 A。",
            "1.2 两个重要极限",
            "第一个重要极限：lim(x→0) sin x / x = 1。",
            "第二个重要极限：lim(x→∞) (1 + 1/x)^x = e。",
        ],
    )

    resp = client.post(
        "/agent/parse",
        json={
            "coursewareId": 120,
            "userId": 7,
            "filePath": "7/sections.docx",
            "fileName": "高数.docx",
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["parseStatus"] == 1
    assert body["sections"] == ["1.1 极限的定义", "1.2 两个重要极限"]
    assert body["paragraphs"] == [
        {
            "seq": 1,
            "section": "1.1 极限的定义",
            "content": "设函数 f(x) 在点 x0 的某个去心邻域内有定义，当 x 趋近 x0 时函数值趋近常数 A。",
        },
        {
            "seq": 2,
            "section": "1.2 两个重要极限",
            "content": "第一个重要极限：lim(x→0) sin x / x = 1。",
        },
        {
            "seq": 3,
            "section": "1.2 两个重要极限",
            "content": "第二个重要极限：lim(x→∞) (1 + 1/x)^x = e。",
        },
    ]

    tool = ToolBox(user_id=7, session_id="s").registry.get("课件检索")
    assert "小节：1.2 两个重要极限" in tool.run(keyword="重要极限")


def test_search_tool_is_scoped_to_owner(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(folder / "limit.docx", ["两个重要极限：sin x / x 趋近于 1"])
    client.post(
        "/agent/parse",
        json={
            "coursewareId": 111,
            "userId": 7,
            "filePath": "7/limit.docx",
            "fileName": "高数.docx",
        },
    )

    owner_tool = ToolBox(user_id=7, session_id="s1").registry.get("课件检索")
    other_tool = ToolBox(user_id=8, session_id="s2").registry.get("课件检索")

    assert "重要极限" in owner_tool.run(keyword="重要极限")
    assert "未在课件中找到" in other_tool.run(keyword="重要极限")


# ---------------- 删除课件后索引失效 ----------------
def test_delete_courseware_removes_index_for_owner(upload_dir):
    folder = upload_dir / "7"
    folder.mkdir()
    _write_docx(
        folder / "limit.docx",
        ["1.2 两个重要极限", "第一个重要极限：lim(x→0) sin x / x = 1。"],
    )
    client.post(
        "/agent/parse",
        json={
            "coursewareId": 130,
            "userId": 7,
            "filePath": "7/limit.docx",
            "fileName": "高数.docx",
        },
    )

    other = client.delete("/agent/courseware/130", params={"userId": 8})
    assert other.status_code == 200
    assert other.json()["removed"] is False
    assert store.search("重要极限", user_id=7)

    resp = client.delete("/agent/courseware/130", params={"userId": 7})
    assert resp.status_code == 200
    assert resp.json() == {
        "coursewareId": 130,
        "removed": True,
        "finished": True,
    }
    assert store.search("重要极限", user_id=7) == []

    again = client.delete("/agent/courseware/130", params={"userId": 7})
    assert again.json()["removed"] is False


# ---------------- 解析排队 ----------------
def test_parse_requests_are_serialized(tmp_path, monkeypatch):
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    from app.parsers import pipeline

    state = {"running": 0, "peak": 0}
    guard = threading.Lock()

    def fake_extract(path):
        with guard:
            state["running"] += 1
            state["peak"] = max(state["peak"], state["running"])
        time.sleep(0.1)
        with guard:
            state["running"] -= 1
        return "第一章 极限\n\n1.1 极限的定义\n函数值趋近常数 A，本节内容足够长用于解析测试。"

    monkeypatch.setattr(pipeline, "extract_text", fake_extract)
    files = []
    for index in range(2):
        target = tmp_path / f"{index}.pdf"
        target.write_bytes(b"x")
        files.append(target)

    def run(index):
        return pipeline.parse_and_index(
            courseware_id=200 + index,
            file_path=str(files[index]),
            file_name=f"{index}.pdf",
            user_id=7,
            upload_root=str(tmp_path),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, range(2)))

    assert all(result.ok for result in results)
    assert state["peak"] == 1
