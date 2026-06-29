"""Step1 解析:PDF/Excel -> 原始文本+表格。缺依赖时自动 mock。"""
from __future__ import annotations
from pathlib import Path


def parse(file_path: str) -> str:
    p = Path(file_path)
    suffix = p.suffix.lower()
    if suffix in {".xlsx", ".xls", ".csv"}:
        return _parse_table(p)
    if suffix == ".pdf":
        return _parse_pdf(p)
    if suffix in {".docx", ".doc"}:
        return _parse_word(p)
    return p.read_text(encoding="utf-8", errors="ignore")


def _parse_pdf(p: Path) -> str:
    try:
        from docling.document_converter import DocumentConverter
        doc = DocumentConverter().convert(str(p)).document
        return doc.export_to_markdown()
    except Exception as e:
        return _mock_text(f"[docling 不可用: {e}]")


def _parse_table(p: Path) -> str:
    try:
        import openpyxl
        wb = openpyxl.load_workbook(p, data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append(f"## {ws.title}")
            for row in ws.iter_rows(values_only=True):
                out.append(" | ".join("" if c is None else str(c) for c in row))
        return "\n".join(out)
    except Exception as e:
        return _mock_text(f"[openpyxl 不可用: {e}]")


def _parse_word(p: Path) -> str:
    """.docx 用 python-docx(段落+表格);.doc 老格式走 docling;均失败则 mock。"""
    if p.suffix.lower() == ".docx":
        try:
            from docx import Document
            doc = Document(str(p))
            out = [para.text for para in doc.paragraphs if para.text.strip()]
            for t in doc.tables:
                for row in t.rows:
                    out.append(" | ".join(c.text for c in row.cells))
            return "\n".join(out) or _mock_text("[Word 内容为空]")
        except Exception as e:
            return _mock_text(f"[python-docx 不可用: {e}]")
    return _parse_pdf(p)  # .doc 复用 docling 转换器


def _mock_text(note: str = "") -> str:
    return f"""{note}
试验报告 No: TR-2026-0148
零件名称: 前保险杠支架  零件号: 8R0-807-110-A
检测机构: XX汽车材料检测中心  日期: 2026-06-20
---
项目 | 结果 | 单位 | 下限 | 上限 | 条件
抗拉强度 | 245.6 | MPa | 220 | - | 室温23C
屈服强度 | 18500 | N/cm2 | 160 | - | 室温23C
断后伸长率 | 12.3 | % | 8 | - | 室温23C
盐雾试验 | 通过 | - | - | - | 480h 中性盐雾
"""
