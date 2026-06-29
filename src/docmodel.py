"""解析后文档的结构化表示。Element 携带坐标与置信度。"""
from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass
class Element:
    eid: str
    text: str
    page: int
    bbox: tuple
    confidence: float = 1.0


@dataclass
class ParsedDoc:
    source_file: str
    elements: List[Element]

    def by_id(self, eid: str) -> Element:
        for e in self.elements:
            if e.eid == eid:
                return e
        raise KeyError(f"指针越界,无此元素: {eid}")
