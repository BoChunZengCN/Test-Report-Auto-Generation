"""Step4 生成:context -> OEM Word。模板缺失时退化为生成简易 docx。"""
from __future__ import annotations
from pathlib import Path


def generate(context: dict, template_path: str, out_path: str) -> str:
    if Path(template_path).exists():
        try:
            from docxtpl import DocxTemplate
            tpl = DocxTemplate(template_path)
            tpl.render(context)
            tpl.save(out_path)
        except ImportError:
            import warnings
            warnings.warn("docxtpl 未安装,降级为简易 docx;生产请安装 docxtpl")
            _fallback_docx(context, out_path)
    else:
        _fallback_docx(context, out_path)
    return out_path


def _fallback_docx(ctx: dict, out_path: str):
    from docx import Document
    doc = Document()
    doc.add_heading(f"{ctx['oem']} 试验报告", level=1)
    for k in ("report_no", "part_name", "part_no", "test_lab", "test_date"):
        doc.add_paragraph(f"{k}: {ctx.get(k, '-')}")
    t = doc.add_table(rows=1, cols=6)
    t.style = "Light Grid Accent 1"
    for c, h in zip(t.rows[0].cells, ["项目", "数值", "单位", "规格", "条件", "结果"]):
        c.text = h
    for it in ctx["items"]:
        r = t.add_row().cells
        r[0].text, r[1].text, r[2].text = it["name"], it["value"], it["unit"]
        r[3].text, r[4].text, r[5].text = it["spec"], it["condition"], it["result"]
    doc.save(out_path)
