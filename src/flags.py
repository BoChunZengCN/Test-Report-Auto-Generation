"""U6 异常标记:超量程 / 低 OCR 置信 / 经过换算 -> needs_review。"""
from __future__ import annotations
from .schema import TestItem

OCR_MIN_CONF = 0.85


def flag(item: TestItem) -> TestItem:
    notes = []
    p = item.provenance
    if p and p.confidence < OCR_MIN_CONF:
        notes.append(f"OCR 置信偏低({p.confidence:.2f})")
    if p and p.transform == "unit_convert":
        notes.append(f"已换算 {p.origin_value}{p.origin_unit}->{item.value}{item.unit}")
    if item.value is not None:
        if item.spec_min is not None and item.value < item.spec_min:
            notes.append("低于规格下限")
        if item.spec_max is not None and item.value > item.spec_max:
            notes.append("高于规格上限")
    if notes:
        item.needs_review = True
        item.review_note = ";".join(notes)
    return item
