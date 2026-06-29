"""真实 PDF 原版式预览测试。"""
import unittest, os
from src import pipeline, workbench
from src.pdf_preview import parse_with_bbox

PDF = "samples/report_TR-2026-0148.pdf"


class Preview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skip = not os.path.exists(PDF)

    def test_real_bbox_aligned(self):
        if self.skip: self.skipTest("无样本 PDF")
        doc, imgs = parse_with_bbox(PDF)
        self.assertEqual(len(imgs), 1)
        iw, ih = imgs[0][2], imgs[0][3]
        for e in doc.elements:                    # bbox 必须落在页图范围内
            x0, y0, x1, y1 = e.bbox
            self.assertTrue(0 <= x0 < x1 <= iw and 0 <= y0 < y1 <= ih)

    def test_run_pdf_provenance_real(self):
        if self.skip: self.skipTest("无样本 PDF")
        rep, imgs = pipeline.run_pdf(PDF, "volkswagen")
        ys = next(i for i in rep.items if i.name == "屈服强度")
        self.assertEqual(ys.value, 185.0)         # 真实换算
        self.assertEqual(ys.provenance.page, 1)   # 真实页码
        self.assertNotEqual(ys.provenance.bbox, (0, 0, 0, 0))

    def test_preview_html_has_overlay(self):
        if self.skip: self.skipTest("无样本 PDF")
        rep, imgs = pipeline.run_pdf(PDF, "volkswagen")
        h = workbench.render_preview(rep, imgs)
        self.assertIn("data:image/png;base64,", h)  # 内嵌页图
        self.assertIn('class="bx"', h)              # 高亮框
        self.assertIn("hl(0)", h)                   # 字段联动


if __name__ == "__main__": unittest.main(verbosity=2)
