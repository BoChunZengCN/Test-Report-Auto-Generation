"""U5 内部统一数据模型(dataclass 实现;生产可换 Pydantic v2)。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List
from .provenance import Provenance


@dataclass
class TestItem:
    name: str
    raw_name: str
    value: Optional[float] = None
    unit: Optional[str] = None
    spec_min: Optional[float] = None
    spec_max: Optional[float] = None
    condition: Optional[str] = None
    result: Optional[str] = None              # PASS|FAIL|NA
    needs_review: bool = False
    review_note: Optional[str] = None
    provenance: Optional[Provenance] = None    # 溯源(零幻觉地基)


@dataclass
class TestReport:
    report_no: str
    part_name: str
    part_no: Optional[str] = None
    supplier: Optional[str] = None
    test_lab: Optional[str] = None
    test_date: Optional[str] = None
    target_oem: Optional[str] = None
    items: List[TestItem] = field(default_factory=list)

    REQUIRED = ("report_no", "part_name")

    @property
    def review_items(self) -> List[TestItem]:
        return [i for i in self.items if i.needs_review]

    @property
    def is_ready(self) -> bool:
        return len(self.review_items) == 0

    def is_valid(self) -> bool:
        return all(getattr(self, k) for k in self.REQUIRED)
