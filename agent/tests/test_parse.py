"""课件解析接口 /agent/parse 测试：PDF/Word 文本提取、清洗、索引与用户隔离。"""

from __future__ import annotations

import pytest
from docx import Document
from fastapi.testclient import TestClient

import app.main as main
from app.store.memory import store
from app.tools.box import ToolBox

client = TestClient(main.app)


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


def test_parse_legacy_doc_reports_reason(upload_dir):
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
    assert ".docx" in body["parseMessage"]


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
