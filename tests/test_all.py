"""U1-U12 TDD 测试套件(unittest,零网络依赖)。"""
import unittest, tempfile, os
from src import units, textfmt, provenance, extract, flags, rules, audit, normalizer, mapper, pipeline
from src.docmodel import ParsedDoc, Element
from src.schema import TestItem, TestReport
from src.provenance import bind


def mock_doc():
    return ParsedDoc("rep.pdf", [
        Element("e1", "屈服强度 18500 N/cm2", 1, (10, 20, 200, 40), 0.99),
        Element("e2", "抗拉强度 245.6 MPa", 1, (10, 50, 200, 70), 0.99),
        Element("e3", "断后伸长率 12.3 %", 1, (10, 80, 200, 100), 0.80),
    ])


class U1Units(unittest.TestCase):
    def test_ncm2_to_mpa(self): self.assertEqual(units.convert(18500, "N/cm2"), (185.0, "MPa"))
    def test_kgf(self): self.assertAlmostEqual(units.convert(10, "kgf/cm2")[0], 0.980665)
    def test_passthrough(self): self.assertEqual(units.convert(12.3, "%"), (12.3, "%"))
    def test_unknown_raises(self):
        with self.assertRaises(ValueError): units.convert(1, "psi")


class U2Fmt(unittest.TestCase):
    def test_single(self): self.assertEqual(textfmt.spec_fmt(220, None), ">=220.00")
    def test_both(self): self.assertEqual(textfmt.spec_fmt(220, 250), "220.00~250.00")
    def test_none(self): self.assertEqual(textfmt.spec_fmt(None, None), "-")


class U3Prov(unittest.TestCase):
    def test_bind_ok(self): self.assertEqual(bind("f", 1, (0,0,1,1), "x").raw_text, "x")
    def test_no_raw_raises(self):
        with self.assertRaises(ValueError): bind("f", 1, (0,0,1,1), "")
    def test_convert_needs_origin(self):
        with self.assertRaises(ValueError): bind("f",1,(0,0,1,1),"x",transform="unit_convert")


class U4Extract(unittest.TestCase):
    def test_value_verbatim(self):
        raw, p = extract.extract(mock_doc(), "e2")
        self.assertEqual(raw, "抗拉强度 245.6 MPa"); self.assertEqual(p.page, 1)
    def test_pointer_oob(self):
        with self.assertRaises(KeyError): extract.extract(mock_doc(), "nope")


class U5Schema(unittest.TestCase):
    def test_required(self):
        self.assertFalse(TestReport(report_no="", part_name="p").is_valid())
    def test_ready(self):
        r = TestReport("R1", "p", items=[TestItem("a","a", needs_review=True)])
        self.assertFalse(r.is_ready)


class U6Flags(unittest.TestCase):
    def test_low_conf(self):
        p = bind("f",1,(0,0,1,1),"x",confidence=0.5)
        self.assertTrue(flags.flag(TestItem("a","a",value=1,provenance=p)).needs_review)
    def test_over_spec(self):
        it = flags.flag(TestItem("a","a",value=300,spec_max=250,
                                 provenance=bind("f",1,(0,0,1,1),"x")))
        self.assertTrue(it.needs_review)
    def test_clean(self):
        it = flags.flag(TestItem("a","a",value=100,spec_min=50,
                                 provenance=bind("f",1,(0,0,1,1),"x")))
        self.assertFalse(it.needs_review)


class U7U8Rules(unittest.TestCase):
    def setUp(self):
        self.rs = [rules.Rule("R-ys","labA","屈服强度",r"屈服强度")]
    def test_match(self):
        self.assertEqual(rules.match(mock_doc(), self.rs), {"屈服强度": "e1"})
    def test_no_match(self):
        rs = [rules.Rule("x","l","f","不存在的项")]
        self.assertEqual(rules.match(mock_doc(), rs), {})
    def test_sink_needs_confirm(self):
        store=[]; self.assertFalse(rules.sink(store, self.rs[0], False, "bo")); self.assertEqual(store,[])
    def test_sink_confirmed(self):
        store=[]; self.assertTrue(rules.sink(store, self.rs[0], True, "bo"))
        self.assertEqual(store[0].confirmed_by, "bo")
    def test_rollback(self):
        store=[]; rules.sink(store, self.rs[0], True, "bo")
        self.assertTrue(rules.rollback(store, "R-ys")); self.assertEqual(store, [])


class U9Map(unittest.TestCase):
    def test_term_and_decimals(self):
        r = TestReport("R1","保险杠",part_no="P1",test_date="2026-06-20",test_lab="lab",
                       items=[TestItem("抗拉强度","抗拉强度",value=245.6,unit="MPa",spec_min=220)])
        ctx = mapper.to_context(r, "volkswagen")
        self.assertEqual(ctx["items"][0]["name"], "Tensile Strength (Rm)")
        self.assertEqual(ctx["items"][0]["value"], "245.60")
    def test_missing_required_rejected(self):
        r = TestReport("R1","保险杠")  # 缺 part_no/test_date/test_lab
        with self.assertRaises(ValueError): mapper.to_context(r, "volkswagen")


class U10Gen(unittest.TestCase):
    def test_fallback_docx(self):
        r = TestReport("R1","保险杠",part_no="P1",test_date="2026-06-20",test_lab="lab",
                       items=[TestItem("抗拉强度","抗拉强度",value=245.6,unit="MPa",spec_min=220)])
        out = os.path.join(tempfile.gettempdir(), "u10.docx")
        pipeline.export(r, "volkswagen", out)
        self.assertGreater(os.path.getsize(out), 1000)


class U11Audit(unittest.TestCase):
    def test_provenance_logged(self):
        p = bind("rep.pdf", 2, (1,2,3,4), "抗拉强度 245.6 MPa")
        r = TestReport("R1","p", items=[TestItem("抗拉强度","抗拉强度",value=245.6,provenance=p)])
        log = audit.audit(r)
        self.assertEqual(log[0]["page"], 2)
        self.assertEqual(audit.find(log, "R1")[0]["source_file"], "rep.pdf")


class U12Pipeline(unittest.TestCase):
    def test_assemble_and_block_export(self):
        doc = mock_doc()
        rs = [rules.Rule("a","l","屈服强度",r"屈服强度"),
              rules.Rule("b","l","抗拉强度",r"抗拉强度")]
        ptrs = rules.match(doc, rs)
        meta = {"屈服强度":{"unit":"N/cm2","spec_min":160},
                "抗拉强度":{"unit":"MPa","spec_min":220}}
        rep = pipeline.assemble(doc, {"report_no":"R1","part_name":"保险杠",
              "part_no":"P1","test_date":"2026-06-20","test_lab":"lab"}, ptrs, meta)
        # 屈服强度经 N/cm2->MPa 换算,应=185 且被标待审
        ys = next(i for i in rep.items if i.name=="屈服强度")
        self.assertEqual(ys.value, 185.0)
        self.assertTrue(ys.needs_review)
        # 有待审项 -> export 必须抛错
        with self.assertRaises(ValueError):
            pipeline.export(rep, "volkswagen", "/tmp/x.docx")
        # 人工确认后可导出
        for i in rep.items: i.needs_review=False
        out="/tmp/u12.docx"; pipeline.export(rep,"volkswagen",out)
        self.assertGreater(os.path.getsize(out), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
