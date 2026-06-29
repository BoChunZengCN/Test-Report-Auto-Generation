"""U9 映射:TestReport -> OEM context。规则在 YAML,新增 OEM 不改代码。"""
from __future__ import annotations
from pathlib import Path
import yaml
from .schema import TestReport
from .textfmt import spec_fmt

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def load_rule(oem: str) -> dict:
    f = CONFIG_DIR / f"oem_{oem.lower()}.yaml"
    if not f.exists():
        raise FileNotFoundError(f"无 {oem} 模板规则: {f}")
    return yaml.safe_load(f.read_text(encoding="utf-8"))


def to_context(report: TestReport, oem: str) -> dict:
    rule = load_rule(oem)
    d = rule.get("decimals", 2)
    name_map = rule.get("item_name_map", {})
    required = rule.get("required_fields", [])
    missing = [k for k in required if not getattr(report, k, None)]
    if missing:
        raise ValueError(f"缺少 OEM 必填字段,拒绝导出: {missing}")
    rows = [{
        "name": name_map.get(it.name, it.name),
        "value": "-" if it.value is None else f"{it.value:.{d}f}",
        "unit": it.unit or "-",
        "spec": spec_fmt(it.spec_min, it.spec_max, d),
        "condition": it.condition or "-",
        "result": it.result or "-",
    } for it in report.items]
    return {
        "oem": rule.get("display_name", oem),
        "report_no": report.report_no, "part_name": report.part_name,
        "part_no": report.part_no or "-", "test_lab": report.test_lab or "-",
        "test_date": str(report.test_date or "-"), "items": rows,
    }
