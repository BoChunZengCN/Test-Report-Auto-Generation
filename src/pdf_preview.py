"""真实 PDF 原版式预览:页面渲染为图片 + 提取真实坐标的文本行(供溯源高亮)。
依赖 pdfplumber(取文本+bbox)与 pdf2image/poppler(渲染页图)。"""
from __future__ import annotations
import base64, io
from typing import List, Tuple
import pdfplumber
from .docmodel import ParsedDoc, Element


def page_images(pdf_path: str, dpi: int = 110) -> List[Tuple[int, str, float, float]]:
    """返回每页 (page_no, base64_png, 像素宽, 像素高)。"""
    from pdf2image import convert_from_path
    out = []
    imgs = convert_from_path(pdf_path, dpi=dpi)
    for i, im in enumerate(imgs, start=1):
        buf = io.BytesIO(); im.save(buf, "PNG")
        out.append((i, base64.b64encode(buf.getvalue()).decode(), im.width, im.height))
    return out


def parse_with_bbox(pdf_path: str, dpi: int = 110) -> Tuple[ParsedDoc, list]:
    """把 PDF 解析为带"像素坐标"的行级 Element(与页图对齐),并返回页图。"""
    imgs = page_images(pdf_path, dpi)
    scale = dpi / 72.0                       # PDF 点(72dpi)-> 渲染像素
    elements: List[Element] = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages, start=1):
            for j, line in enumerate(page.extract_text_lines()):
                bbox = (round(line["x0"]*scale), round(line["top"]*scale),
                        round(line["x1"]*scale), round(line["bottom"]*scale))
                elements.append(Element(f"p{pno}l{j}", line["text"], pno, bbox))
    return ParsedDoc(pdf_path, elements), imgs
