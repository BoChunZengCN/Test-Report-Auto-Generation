"""U7 规则匹配 / U8 规则沉淀(写入需人工二次确认,可审计可回滚)。"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Dict, List
from .docmodel import ParsedDoc


@dataclass
class Rule:
    rule_id: str
    lab: str
    field: str
    match_pattern: str               # 命中 element.text 的正则
    confirmed_by: str = ""
    confirmed_at: str = ""


def match(doc: ParsedDoc, rules: List[Rule]) -> Dict[str, str]:
    """返回 {field: element_id};未命中字段不出现。"""
    out = {}
    for r in rules:
        for el in doc.elements:
            if re.search(r.match_pattern, el.text):
                out[r.field] = el.eid
                break
    return out


def sink(store: List[Rule], rule: Rule, confirmed: bool, who: str) -> bool:
    """仅 confirmed=True 才写入规则库;返回是否写入。"""
    if not confirmed:
        return False
    rule.confirmed_by = who
    rule.confirmed_at = datetime.now().isoformat(timespec="seconds")
    store.append(rule)
    return True


def rollback(store: List[Rule], rule_id: str) -> bool:
    """可回滚:按 rule_id 移除。"""
    n = len(store)
    store[:] = [r for r in store if r.rule_id != rule_id]
    return len(store) < n
