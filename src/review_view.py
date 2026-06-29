"""审核高亮:生成自包含 HTML。点左侧字段,右侧高亮该数据的原文来源。"""
from __future__ import annotations
import html
from .schema import TestReport


def render_html(report: TestReport) -> str:
    rows, srcs = [], []
    for i, it in enumerate(report.items):
        p = it.provenance
        flag = " ⚠" if it.needs_review else ""
        note = html.escape(it.review_note or "")
        rows.append(
            f'<tr class="fld{flag and " warn" or ""}" onclick="hl({i})">'
            f'<td>{html.escape(it.name)}{flag}</td><td>{it.value}</td>'
            f'<td>{html.escape(it.unit or "-")}</td>'
            f'<td class="note">{note}</td></tr>')
        raw = html.escape(p.raw_text if p else "(无溯源)")
        loc = f"p{p.page} bbox{p.bbox}" if p else "-"
        srcs.append(f'<div id="s{i}" class="src">'
                    f'<span class="loc">{loc}</span> {raw}</div>')
    return f"""<!doctype html><meta charset=utf-8><title>审核 {report.report_no}</title>
<style>
body{{font:14px/1.5 system-ui;margin:0;display:flex;height:100vh}}
.col{{flex:1;overflow:auto;padding:16px}}
.col+.col{{border-left:1px solid #ddd}}
table{{border-collapse:collapse;width:100%}}td{{border:1px solid #eee;padding:6px 8px}}
tr.fld{{cursor:pointer}}tr.fld:hover{{background:#f5f7ff}}tr.warn td{{background:#fff7e6}}
.note{{color:#b26a00;font-size:12px}}
.src{{padding:8px;border-radius:6px;margin:4px 0;background:#fafafa}}
.src.on{{background:#fff3bf;outline:2px solid #ffd43b}}
.loc{{color:#888;font-size:11px;margin-right:8px}}
h3{{margin:4px 0}}
</style>
<div class=col><h3>① 字段(点击查看来源)</h3>
报告 {html.escape(report.report_no)} · {html.escape(report.part_name)}
<table><tr><th>项目</th><th>数值</th><th>单位</th><th>说明</th></tr>
{''.join(rows)}</table></div>
<div class=col><h3>② 原文来源</h3>{''.join(srcs)}</div>
<script>
function hl(i){{document.querySelectorAll('.src').forEach(e=>e.classList.remove('on'));
var t=document.getElementById('s'+i);t.classList.add('on');t.scrollIntoView({{block:'center'}});}}
</script>"""
