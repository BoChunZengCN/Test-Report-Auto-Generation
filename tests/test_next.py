"""下一步三功能测试:LLM 定位器 / VW 模板 / 审核高亮视图。"""
import unittest, os
from src import locator, review_view, pipeline
from src.docmodel import ParsedDoc, Element
from src.schema import TestReport, TestItem
from src.provenance import bind
from src import rules as rulemod


def doc():
    return ParsedDoc("r.pdf", [
        Element("e1","屈服强度 18500 N/cm2",1,(0,0,9,9)),
        Element("e2","抗拉强度 245.6 MPa",1,(0,10,9,19)),
        Element("e3","断后伸长率 12.3 %",1,(0,20,9,29))])


class Locator(unittest.TestCase):
    def test_rule_plus_fallback(self):
        # 规则库命中抗拉强度,启发式补断后伸长率
        rs=[rulemod.Rule("a","l","抗拉强度",r"抗拉强度")]
        m=locator.locate(doc(),["抗拉强度","断后伸长率"],rule_store=rs)
        self.assertEqual(m["抗拉强度"],"e2"); self.assertEqual(m["断后伸长率"],"e3")
    def test_illegal_pointer_filtered(self):
        # 模拟 LLM 返回不存在的 eid,必须被过滤
        class FakeMsg:
            content=[type("o",(),{"text":'{"屈服强度":"e1","抗拉强度":"e999"}'})()]
        class FakeClient:
            class messages:
                @staticmethod
                def create(**k): return FakeMsg()
        out=locator._llm_locate(doc(),["屈服强度","抗拉强度"],client=FakeClient())
        self.assertIn("屈服强度",out); self.assertNotIn("抗拉强度",out)  # e999 被丢弃


class Template(unittest.TestCase):
    def test_vw_template_has_tags(self):
        from docx import Document
        self.assertTrue(os.path.exists("templates/vw_report.docx"))
        txt="\n".join(p.text for p in Document("templates/vw_report.docx").paragraphs)
        tbl=Document("templates/vw_report.docx").tables[0]
        cells=" ".join(c.text for r in tbl.rows for c in r.cells)
        self.assertIn("{{ report_no }}", txt)
        self.assertIn("{%tr for it in items %}", cells)


class ReviewView(unittest.TestCase):
    def test_html_links_field_to_source(self):
        p=bind("r.pdf",1,(0,0,9,9),"屈服强度 18500 N/cm2",transform="unit_convert",
               origin_value=18500,origin_unit="N/cm2")
        r=TestReport("R1","保险杠",items=[TestItem("屈服强度","屈服强度",value=185.0,
            unit="MPa",needs_review=True,review_note="已换算",provenance=p)])
        h=review_view.render_html(r)
        self.assertIn("hl(0)",h)              # 字段可点
        self.assertIn('id="s0"',h)            # 对应来源块
        self.assertIn("18500 N/cm2",h)        # 原文出现在来源区
    def test_full_demo_with_locator(self):
        r=pipeline.demo_run("dummy.pdf","volkswagen")
        self.assertEqual(len(r.items),3)      # 含 LLM/启发式补的断后伸长率
        self.assertGreater(len(review_view.render_html(r)),200)


if __name__=="__main__": unittest.main(verbosity=2)


class Workbench(unittest.TestCase):
    def test_render_has_flow_and_gate(self):
        from src import workbench
        r = pipeline.demo_run("dummy.pdf", "volkswagen")
        h = workbench.render(r)
        for stage in workbench.STAGES:        # 七阶段进度都在
            self.assertIn(stage, h)
        self.assertIn("step active", h)       # 审核阶段高亮(有待审)
        self.assertIn("disabled", h)          # 有待审 -> 导出锁定
    def test_gate_open_when_ready(self):
        from src import workbench
        r = pipeline.demo_run("dummy.pdf", "volkswagen")
        for i in r.items: i.needs_review = False
        self.assertNotIn("<button id=exp disabled", workbench.render(r))
