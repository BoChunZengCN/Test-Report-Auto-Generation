"""U8 规则库:持久化 + 人工确认沉淀 + 可审计回滚。
沉淀分两步:propose(生成候选,不入库) -> confirm(人工确认后入库并落盘)。"""
from __future__ import annotations
import json, re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from .rules import Rule
from .docmodel import ParsedDoc

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "rules.json"


class RuleStore:
    def __init__(self, path: str | Path = DEFAULT_PATH):
        self.path = Path(path)
        self.rules: List[Rule] = self._load()

    def _load(self) -> List[Rule]:
        if not self.path.exists():
            return []
        return [Rule(**d) for d in json.loads(self.path.read_text(encoding="utf-8"))]

    def save(self):
        self.path.write_text(json.dumps([asdict(r) for r in self.rules],
                                        ensure_ascii=False, indent=2), encoding="utf-8")

    def match_detail(self, doc: ParsedDoc) -> Dict[str, dict]:
        """返回 {字段: {eid, rule_id}},供来源回填。"""
        out = {}
        for r in self.rules:
            for el in doc.elements:
                if re.search(r.match_pattern, el.text):
                    out.setdefault(r.field, {"eid": el.eid, "rule_id": r.rule_id})
                    break
        return out

    def propose(self, lab: str, field: str, sample_text: str) -> Rule:
        """从已确认字段的原文生成候选规则(不入库)。"""
        rid = f"R-{lab}-{field}-{abs(hash(sample_text)) % 10000:04d}"
        return Rule(rid, lab, field, re.escape(field))

    def confirm(self, rule: Rule, who: str) -> bool:
        """人工二次确认后入库并落盘;同 rule_id 去重。"""
        if any(r.rule_id == rule.rule_id for r in self.rules):
            return False
        rule.confirmed_by = who
        rule.confirmed_at = datetime.now().isoformat(timespec="seconds")
        self.rules.append(rule)
        self.save()
        return True

    def rollback(self, rule_id: str) -> bool:
        n = len(self.rules)
        self.rules = [r for r in self.rules if r.rule_id != rule_id]
        if len(self.rules) < n:
            self.save(); return True
        return False


def sink_confirmed(store: "RuleStore", report, who: str) -> List[str]:
    """对已确认(needs_review=False)且来源非规则库(rule_id 为空)的字段,
    生成候选并入库。返回新增 rule_id 列表。"""
    added = []
    for it in report.items:
        p = it.provenance
        if (not it.needs_review) and p and not p.rule_id:
            cand = store.propose(report.test_lab or "通用", it.name, p.raw_text)
            if store.confirm(cand, who):
                p.rule_id = cand.rule_id
                added.append(cand.rule_id)
    return added
