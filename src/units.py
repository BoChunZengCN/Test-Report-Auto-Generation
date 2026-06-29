"""U1 单位换算(纯函数,零 LLM)。强度类统一到 MPa。"""
from __future__ import annotations

# 各单位 -> MPa 的换算系数
TO_MPA = {
    "MPa": 1.0, "N/mm2": 1.0, "N/mm²": 1.0,
    "N/cm2": 0.01, "N/cm²": 0.01,
    "kgf/cm2": 0.0980665, "kgf/cm²": 0.0980665,
    "kgf/mm2": 9.80665, "kgf/mm²": 9.80665,
}
# 无需换算、原样保留的单位
PASSTHROUGH = {"%", "-", "", "mm", "℃", "C", "h", "kN", "N"}


def convert(value: float, unit: str | None):
    """返回 (换算后值, 标准单位)。强度类->MPa;直通单位原样;未知单位 raise。"""
    u = (unit or "").strip()
    if u in TO_MPA:
        return round(value * TO_MPA[u], 6), "MPa"
    if u in PASSTHROUGH or unit is None:
        return value, u
    raise ValueError(f"未知单位,无法换算: {unit!r}")
