"""U12 线性编排。LLM 定位为未来扩展;MVP 用规则库 match。"""
from __future__ import annotations
from typing import Dict, List
from .docmodel import ParsedDoc, Element
from .extract import extract
from .normalizer import parse_number, standardize
from .flags import flag
from .schema import TestItem, TestReport
from . import mapper, generator, rules as rulemod


def assemble(doc: ParsedDoc, report_meta: dict,
             field_pointers: Dict[str, str], field_meta: Dict[str, dict]) -> TestReport:
    """field_pointers: 字段名->element_id;field_meta: 字段名->{unit,spec_min,spec_max,condition,result}"""
    items: List[TestItem] = []
    for name, ptr in field_pointers.items():
        raw, prov = extract(doc, ptr)
        meta = field_meta.get(name, {})
        num = parse_number(raw)
        unit = meta.get("unit")
        if num is not None:
            num, unit, prov = standardize(num, unit, prov)
        it = TestItem(name=name, raw_name=name, value=num, unit=unit,
                      spec_min=meta.get("spec_min"), spec_max=meta.get("spec_max"),
                      condition=meta.get("condition"), result=meta.get("result"),
                      provenance=prov)
        items.append(flag(it))
    return TestReport(items=items, **report_meta)


def export(report: TestReport, oem: str, out_path: str) -> str:
    if not report.is_ready:
        raise ValueError(f"仍有 {len(report.review_items)} 项待审,不可导出")
    rule = mapper.load_rule(oem)
    ctx = mapper.to_context(report, oem)
    tpl = str((mapper.CONFIG_DIR.parent / rule.get("template_file", "")).resolve())
    return generator.generate(ctx, tpl, out_path)


def demo_run(file_path: str, oem: str) -> TestReport:
    """Streamlit 演示入口:把解析文本切成行级 Element,用内置规则跑通确定性流程。
    生产环境此处接 LLM 定位器补充未命中字段。"""
    from . import parser
    lines = [ln for ln in parser.parse(file_path).splitlines() if ln.strip()]
    doc = ParsedDoc(file_path, [Element(f"e{i}", ln, 1, (0, i*20, 500, i*20+18))
                                for i, ln in enumerate(lines)])
    from .locator import _llm_locate
    from .rule_store import RuleStore
    fields = ["抗拉强度", "屈服强度", "断后伸长率"]
    store = RuleStore()                       # 持久化规则库
    detail = store.match_detail(doc)          # 规则库命中(含 rule_id)
    ptrs = {f: d["eid"] for f, d in detail.items()}
    missing = [f for f in fields if f not in ptrs]
    if missing:                               # 未命中交 LLM/启发式
        ptrs.update(_llm_locate(doc, missing))
    meta = {"抗拉强度":{"unit":"MPa","spec_min":220},
            "屈服强度":{"unit":"N/cm2","spec_min":160},
            "断后伸长率":{"unit":"%","spec_min":8}}
    rep = assemble(doc, {"report_no":"TR-2026-0148","part_name":"前保险杠支架",
                         "part_no":"8R0-807-110-A","test_date":"2026-06-20",
                         "test_lab":"XX汽车材料检测中心"}, ptrs, meta)
    for it in rep.items:                       # 回填来源:规则库 rule_id / 否则 LLM
        if it.name in detail and it.provenance:
            it.provenance.rule_id = detail[it.name]["rule_id"]
    return rep


def run_pdf(pdf_path: str, oem: str):
    """真实 PDF:解析(真实 bbox)+ 规则/LLM 定位 + 抽取 + 换算。返回 (report, page_imgs)。"""
    from .pdf_preview import parse_with_bbox
    from .locator import _llm_locate
    from .rule_store import RuleStore
    doc, imgs = parse_with_bbox(pdf_path)
    fields = ["抗拉强度", "屈服强度", "断后伸长率"]
    store = RuleStore()
    detail = store.match_detail(doc)
    ptrs = {f: d["eid"] for f, d in detail.items()}
    missing = [f for f in fields if f not in ptrs]
    if missing:
        ptrs.update(_llm_locate(doc, missing))
    meta = {"抗拉强度": {"unit": "MPa", "spec_min": 220},
            "屈服强度": {"unit": "N/cm2", "spec_min": 160},
            "断后伸长率": {"unit": "%", "spec_min": 8}}
    rep = assemble(doc, {"report_no": "TR-2026-0148", "part_name": "前保险杠支架",
                         "part_no": "8R0-807-110-A", "test_date": "2026-06-20",
                         "test_lab": "XX汽车材料检测中心", "target_oem": oem}, ptrs, meta)
    for it in rep.items:
        if it.name in detail and it.provenance:
            it.provenance.rule_id = detail[it.name]["rule_id"]
    return rep, imgs
