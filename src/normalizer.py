"""数值标准化:把抽取到的原始数字+单位换算为标准单位,并更新 provenance。
注意:数值来自代码抽取,本模块只做确定性换算,绝不"生成"数字。"""
from __future__ import annotations
import re
from .units import convert
from .provenance import Provenance


def parse_number(raw_text: str):
    """从原文片段取第一个数字;无数字返回 None。"""
    m = re.search(r"-?\d+(?:\.\d+)?", raw_text.replace(",", ""))
    return float(m.group()) if m else None


def standardize(value: float, unit: str | None, prov: Provenance):
    """返回 (标准值, 标准单位, 更新后的 provenance)。"""
    new_val, new_unit = convert(value, unit)
    if new_unit != (unit or "") and new_val != value:
        prov.transform = "unit_convert"
        prov.origin_value = value
        prov.origin_unit = unit
    return new_val, new_unit, prov
