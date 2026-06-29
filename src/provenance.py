"""U3 溯源:每个字段绑定来源,支撑零幻觉与审核高亮。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Provenance:
    source_file: str
    page: int
    bbox: tuple                      # (x0,y0,x1,y1)
    raw_text: str
    confidence: float = 1.0
    transform: str = "none"          # none | unit_convert
    origin_value: Optional[float] = None
    origin_unit: Optional[str] = None
    rule_id: Optional[str] = None


def bind(source_file, page, bbox, raw_text, confidence=1.0,
         transform="none", origin_value=None, origin_unit=None, rule_id=None) -> Provenance:
    if not raw_text:
        raise ValueError("provenance 必须含原文 raw_text")
    if transform == "unit_convert" and origin_value is None:
        raise ValueError("换算字段必须保留 origin_value")
    return Provenance(source_file, page, bbox, raw_text, confidence,
                      transform, origin_value, origin_unit, rule_id)
