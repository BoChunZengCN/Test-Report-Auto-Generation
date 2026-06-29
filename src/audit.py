"""U11 审计:每个字段一条来源记录,可按 report_no 检索。"""
from __future__ import annotations
from typing import List, Dict
from .schema import TestReport


def audit(report: TestReport) -> List[Dict]:
    rows = []
    for it in report.items:
        p = it.provenance
        rows.append({
            "report_no": report.report_no,
            "field": it.name,
            "value": it.value,
            "source_file": p.source_file if p else None,
            "page": p.page if p else None,
            "bbox": p.bbox if p else None,
            "raw_text": p.raw_text if p else None,
            "transform": p.transform if p else "none",
        })
    return rows


def find(log: List[Dict], report_no: str) -> List[Dict]:
    return [r for r in log if r["report_no"] == report_no]
