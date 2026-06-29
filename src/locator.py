"""LLM 定位器:输出"字段->element_id"指针,绝不输出数值。
返回的指针必须指向真实 element,否则丢弃(防幻觉指针)。无 key 时回退启发式。"""
from __future__ import annotations
import json, os, re
from typing import Dict, List
from .docmodel import ParsedDoc
from . import rules as rulemod

SYSTEM = """你是文档定位器。给定带 eid 的文本元素列表和待定位字段,
只输出 JSON {字段名: eid}。eid 必须来自给定列表。禁止输出数值或解释。"""


def locate(doc: ParsedDoc, fields: List[str], rule_store: List = None) -> Dict[str, str]:
    matched = rulemod.match(doc, rule_store or [])
    missing = [f for f in fields if f not in matched]
    if missing:
        matched.update(_llm_locate(doc, missing))
    return matched


def _valid(doc: ParsedDoc, raw: dict) -> Dict[str, str]:
    ids = {e.eid for e in doc.elements}
    return {f: eid for f, eid in raw.items() if eid in ids}   # 过滤非法指针


def _llm_locate(doc: ParsedDoc, fields: List[str], client=None) -> Dict[str, str]:
    if client is None and not os.getenv("ANTHROPIC_API_KEY"):
        return _heuristic(doc, fields)
    try:
        if client is None:
            import anthropic
            client = anthropic.Anthropic()
        listing = "\n".join(f"{e.eid}: {e.text}" for e in doc.elements)
        msg = client.messages.create(
            model="claude-opus-4-8", max_tokens=1000, system=SYSTEM,
            messages=[{"role": "user", "content": f"字段: {fields}\n元素:\n{listing}"}])
        t = msg.content[0].text
        return _valid(doc, json.loads(t[t.find("{"):t.rfind("}")+1]))
    except Exception:
        return _heuristic(doc, fields)


def _heuristic(doc: ParsedDoc, fields: List[str]) -> Dict[str, str]:
    out = {}
    for f in fields:
        for e in doc.elements:
            if re.search(re.escape(f), e.text):
                out[f] = e.eid; break
    return out
