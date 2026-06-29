"""U2 规格区间格式化(纯函数)。"""
from __future__ import annotations


def spec_fmt(lo, hi, decimals: int = 2) -> str:
    if lo is not None and hi is not None:
        return f"{lo:.{decimals}f}~{hi:.{decimals}f}"
    if lo is not None:
        return f">={lo:.{decimals}f}"
    if hi is not None:
        return f"<={hi:.{decimals}f}"
    return "-"
