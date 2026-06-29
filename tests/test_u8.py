"""U8 持久化规则库 + 沉淀 + 回滚测试(隔离临时文件)。"""
import unittest, tempfile, os, json
from src.rule_store import RuleStore, sink_confirmed
from src.docmodel import ParsedDoc, Element
from src import pipeline


def tmp_store():
    p = os.path.join(tempfile.mkdtemp(), "rules.json")
    with open(p,"w",encoding="utf-8") as fh:
        json.dump([{"rule_id":"R-rm","lab":"通用","field":"抗拉强度","match_pattern":"抗拉强度",
                    "confirmed_by":"seed","confirmed_at":"t"}], fh)
    return RuleStore(p)


def doc():
    return ParsedDoc("r.pdf",[Element("e1","抗拉强度 245.6 MPa",1,(0,0,9,9)),
                              Element("e2","断后伸长率 12.3 %",1,(0,10,9,19))])


class Persist(unittest.TestCase):
    def test_load_and_match_detail(self):
        s=tmp_store(); d=s.match_detail(doc())
        self.assertEqual(d["抗拉强度"]["rule_id"],"R-rm")
        self.assertNotIn("断后伸长率",d)            # 未入库,不命中
    def test_propose_not_persisted(self):
        s=tmp_store(); n=len(s.rules)
        s.propose("通用","断后伸长率","断后伸长率 12.3 %")
        self.assertEqual(len(s.rules),n)            # propose 不入库
    def test_confirm_persists_and_reload(self):
        s=tmp_store(); c=s.propose("通用","断后伸长率","断后伸长率 12.3 %")
        self.assertTrue(s.confirm(c,"bo"))
        self.assertEqual(RuleStore(s.path).match_detail(doc())["断后伸长率"]["rule_id"],c.rule_id)
    def test_confirm_dedup(self):
        s=tmp_store(); c=s.propose("通用","x","x")
        self.assertTrue(s.confirm(c,"bo")); self.assertFalse(s.confirm(c,"bo"))
    def test_rollback_persists(self):
        s=tmp_store(); self.assertTrue(s.rollback("R-rm"))
        self.assertEqual(RuleStore(s.path).rules,[])


class Sink(unittest.TestCase):
    def test_sink_only_confirmed_llm_fields(self):
        s=tmp_store()
        from src.schema import TestReport, TestItem
        from src.provenance import bind
        rm=TestItem("抗拉强度","抗拉强度",value=245.6,
                    provenance=bind("r.pdf",1,(0,0,9,9),"抗拉强度 245.6",rule_id="R-rm"))
        a =TestItem("断后伸长率","断后伸长率",value=12.3,needs_review=False,
                    provenance=bind("r.pdf",1,(0,10,9,19),"断后伸长率 12.3"))
        warn=TestItem("盐雾","盐雾",needs_review=True,
                      provenance=bind("r.pdf",1,(0,20,9,29),"盐雾"))
        rep=TestReport("R1","p",test_lab="通用",items=[rm,a,warn])
        added=sink_confirmed(s,rep,"bo")
        # 仅"断后伸长率"沉淀:rm 已来自规则库;盐雾 仍待审
        self.assertEqual(len(added),1)
        self.assertIsNotNone(a.provenance.rule_id)


if __name__=="__main__": unittest.main(verbosity=2)
