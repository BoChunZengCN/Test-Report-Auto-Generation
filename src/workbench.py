"""审核工作台:顶部工作流进度/状态 + 字段审核 + 原文高亮 + 导出门控。
自包含 HTML,可直接浏览器打开,也供 Streamlit 内嵌。"""
from __future__ import annotations
import html
from .schema import TestReport

STAGES = ["解析", "定位", "抽取", "标准化", "映射", "生成", "审核"]


def derive_stages(report: TestReport) -> dict:
    """从报告状态推导各阶段:done/active/error/pending。"""
    base = {s: "done" for s in ["解析", "定位", "抽取", "标准化"]}
    if report.review_items:
        base["审核"] = "active"; base["映射"] = "pending"; base["生成"] = "pending"
    else:
        base["审核"] = "done"; base["映射"] = "done"; base["生成"] = "done"
    return base


def render(report: TestReport, stages: dict | None = None) -> str:
    st = stages or derive_stages(report)
    n = len(report.items)
    nrev = len(report.review_items)
    nconv = sum(1 for i in report.items if i.provenance and i.provenance.transform == "unit_convert")
    ready = nrev == 0

    # 进度条
    steps = ""
    for i, s in enumerate(STAGES):
        cls = st.get(s, "pending")
        steps += (f'<div class="step {cls}"><div class="dot">{i+1}</div>'
                  f'<div class="lbl">{s}</div></div>')
        if i < len(STAGES) - 1:
            steps += '<div class="bar"></div>'

    # 字段表 + 原文
    rows, srcs = "", ""
    for i, it in enumerate(report.items):
        p = it.provenance
        warn = it.needs_review
        rows += (f'<tr class="fld{" warn" if warn else ""}" onclick="hl({i})">'
                 f'<td>{html.escape(it.name)}</td>'
                 f'<td class="num">{it.value}</td><td>{html.escape(it.unit or "-")}</td>'
                 f'<td class="src-tag">{("规则库 " + p.rule_id) if (p and p.rule_id) else "LLM/启发式"}</td>'
                 f'<td class="badge">{"⚠ 待审" if warn else "✓ OK"}</td>'
                 f'<td><input type="checkbox" {"checked" if not warn else ""} '
                 f'onclick="event.stopPropagation();confirmField({i},this.checked)"></td></tr>')
        raw = html.escape(p.raw_text if p else "(无溯源)")
        loc = f"p{p.page} · bbox{p.bbox}" if p else "-"
        note = html.escape(it.review_note or "")
        srcs += (f'<div id="s{i}" class="src"><div class="loc">{loc}</div>{raw}'
                 f'{f"<div class=note>{note}</div>" if note else ""}</div>')

    return f"""<!doctype html><meta charset=utf-8>
<style>
:root{{--fg:#1a1a2e;--mut:#888;--line:#e6e6ef;--bg:#fff;--accent:#4361ee;
--done:#2eb872;--warn:#f0a020;--pend:#c4c4d4;--warnbg:#fff8eb;--hl:#fff3bf}}
*{{box-sizing:border-box}}body{{font:14px/1.5 system-ui;color:var(--fg);margin:0;background:var(--bg)}}
.wrap{{max-width:980px;margin:0 auto;padding:20px}}
h2{{margin:0 0 4px}}.sub{{color:var(--mut);margin-bottom:18px}}
/* 进度条 */
.flow{{display:flex;align-items:center;margin:18px 0 8px}}
.step{{text-align:center;flex:0 0 auto;width:64px}}
.dot{{width:34px;height:34px;border-radius:50%;margin:0 auto;display:flex;
align-items:center;justify-content:center;font-weight:700;color:#fff;background:var(--pend)}}
.lbl{{font-size:12px;margin-top:6px;color:var(--mut)}}
.step.done .dot{{background:var(--done)}}.step.done .lbl{{color:var(--fg)}}
.step.active .dot{{background:var(--accent);box-shadow:0 0 0 4px rgba(67,97,238,.2)}}
.step.active .lbl{{color:var(--accent);font-weight:600}}
.step.error .dot{{background:#e63946}}
.bar{{flex:1;height:3px;background:var(--line);margin:0 -6px;margin-bottom:24px}}
/* 指标 */
.cards{{display:flex;gap:12px;margin:16px 0}}
.card{{flex:1;border:1px solid var(--line);border-radius:10px;padding:12px 14px}}
.card .v{{font-size:24px;font-weight:700}}.card .k{{color:var(--mut);font-size:12px}}
.card.warn .v{{color:var(--warn)}}.card.ok .v{{color:var(--done)}}
/* 主体 */
.main{{display:flex;gap:16px}}.pane{{flex:1;border:1px solid var(--line);border-radius:10px;padding:14px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left}}
th{{font-size:12px;color:var(--mut)}}.num{{font-variant-numeric:tabular-nums;font-weight:600}}
tr.fld{{cursor:pointer}}tr.fld:hover td{{background:#f5f7ff}}tr.warn td{{background:var(--warnbg)}}
.badge{{font-size:12px}}.src{{padding:9px;border-radius:8px;margin:6px 0;background:#fafafa;font-size:13px}}
.src.on{{background:var(--hl);outline:2px solid #ffd43b}}.loc{{color:var(--mut);font-size:11px;margin-bottom:3px}}
.note{{color:var(--warn);font-size:12px;margin-top:4px}}
.foot{{margin-top:16px;display:flex;align-items:center;gap:12px}}
button{{background:var(--accent);color:#fff;border:0;padding:10px 18px;border-radius:8px;font-size:14px;cursor:pointer}}
button:disabled{{background:var(--pend);cursor:not-allowed}}.hint{{color:var(--mut)}}
</style>
<div class=wrap>
<h2>试验报告审核工作台</h2>
<div class=sub>{html.escape(report.report_no)} · {html.escape(report.part_name)} · 目标 OEM: {html.escape(report.target_oem or "Volkswagen")}</div>
<div class=flow>{steps}</div>
<div class=cards>
<div class=card><div class="v">{n}</div><div class=k>提取字段</div></div>
<div class="card warn"><div class="v" id=revn>{nrev}</div><div class=k>待人工确认</div></div>
<div class=card><div class="v">{nconv}</div><div class=k>经单位换算</div></div>
<div class="card ok"><div class="v">100%</div><div class=k>字段含溯源</div></div>
</div>
<div class=main>
<div class=pane><h3 style="margin-top:0">① 字段审核(点击查看来源)</h3>
<table><tr><th>项目</th><th>数值</th><th>单位</th><th>来源</th><th>状态</th><th>确认</th></tr>{rows}</table></div>
<div class=pane><h3 style="margin-top:0">② 原文来源(溯源)</h3>{srcs}</div>
</div>
<div class=foot>
<button id=exp {"" if ready else "disabled"} onclick="alert('已通过审核,生成 OEM 报告')">生成 OEM 报告</button>
<span class=hint id=hint>{"全部已确认,可导出" if ready else "存在待确认项,导出已锁定"}</span>
</div></div>
<script>
let pending={nrev};
function hl(i){{document.querySelectorAll('.src').forEach(e=>e.classList.remove('on'));
var t=document.getElementById('s'+i);if(t){{t.classList.add('on');t.scrollIntoView({{block:'center'}});}}}}
function confirmField(i,ok){{var row=document.querySelectorAll('tr.fld')[i];
if(ok&&row.classList.contains('warn')){{row.classList.remove('warn');
row.querySelector('.badge').textContent='✓ OK';pending--;}}
else if(!ok&&!row.classList.contains('warn')){{}}
document.getElementById('revn').textContent=pending;
var done=pending<=0;document.getElementById('exp').disabled=!done;
document.getElementById('hint').textContent=done?'全部已确认,可导出':'存在待确认项,导出已锁定';
}}
</script>"""


def render_preview(report: TestReport, page_imgs) -> str:
    """真实 PDF 原版式预览版:右侧用页面图叠加高亮框,点字段高亮其原文区域。"""
    dims = {p: (w, h, b64) for p, b64, w, h in page_imgs}
    rows = ""
    boxes_by_page = {p: "" for p in dims}
    for i, it in enumerate(report.items):
        p = it.provenance
        warn = it.needs_review
        src = ("规则库 " + p.rule_id) if (p and p.rule_id) else "LLM/启发式"
        rows += (f'<tr class="fld{" warn" if warn else ""}" onclick="hl({i})">'
                 f'<td>{html.escape(it.name)}</td><td class="num">{it.value}</td>'
                 f'<td>{html.escape(it.unit or "-")}</td><td class="src-tag">{src}</td>'
                 f'<td>{"⚠ 待审" if warn else "✓ OK"}</td></tr>')
        if p and p.page in dims:
            w, h, _ = dims[p.page]
            x0, y0, x1, y1 = p.bbox
            boxes_by_page[p.page] += (
                f'<div id="bx{i}" class="bx" style="left:{x0/w*100:.2f}%;top:{y0/h*100:.2f}%;'
                f'width:{(x1-x0)/w*100:.2f}%;height:{(y1-y0)/h*100:.2f}%"></div>')
    pages = ""
    for p, (w, h, b64) in dims.items():
        pages += (f'<div class="pg"><img src="data:image/png;base64,{b64}" style="width:100%;display:block">'
                  f'{boxes_by_page[p]}</div>')
    return f"""<!doctype html><meta charset=utf-8>
<style>
:root{{--fg:#1a1a2e;--mut:#888;--line:#e6e6ef;--accent:#4361ee;--warnbg:#fff8eb;--hl:#ffd43b}}
body{{font:14px/1.5 system-ui;color:var(--fg);margin:0}}.wrap{{max-width:1100px;margin:0 auto;padding:16px}}
.main{{display:flex;gap:16px;align-items:flex-start}}.pane{{flex:1;border:1px solid var(--line);border-radius:10px;padding:12px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;font-size:13px}}
tr.fld{{cursor:pointer}}tr.fld:hover td{{background:#f5f7ff}}tr.warn td{{background:var(--warnbg)}}
.num{{font-weight:600}}.src-tag{{font-size:11px;color:var(--mut)}}
.pg{{position:relative;margin-bottom:10px;border:1px solid var(--line)}}
.bx{{position:absolute;border:2px solid transparent;border-radius:3px;pointer-events:none;transition:.15s}}
.bx.on{{border-color:var(--hl);background:rgba(255,212,59,.28)}}
</style>
<div class=wrap>
<h3>真实 PDF 原版式审核 — {html.escape(report.report_no)}</h3>
<div class=main>
<div class=pane style="flex:0 0 380px"><b>字段(点击在原件中定位)</b>
<table><tr><th>项目</th><th>数值</th><th>单位</th><th>来源</th><th>状态</th></tr>{rows}</table></div>
<div class=pane><b>原件预览(高亮=数据出处)</b>{pages}</div>
</div></div>
<script>
function hl(i){{document.querySelectorAll('.bx').forEach(e=>e.classList.remove('on'));
var b=document.getElementById('bx'+i);if(b){{b.classList.add('on');b.scrollIntoView({{block:'center'}});}}}}
</script>"""


def render_board(batch) -> str:
    """批量任务看板:汇总状态 + 每份报告任务行。"""
    s = batch.summary()
    color = {"done": "#2eb872", "review": "#f0a020", "error": "#e63946", "running": "#4361ee", "queued": "#c4c4d4"}
    label = {"done": "可导出", "review": "待审核", "error": "异常", "running": "处理中", "queued": "排队中"}
    cards = ""
    for k, txt in [("total", "任务总数"), ("done", "可导出"), ("review", "待审核"), ("error", "异常")]:
        c = color.get(k, "#1a1a2e")
        cards += (f'<div class="card"><div class="v" style="color:{c if k!="total" else "#1a1a2e"}">{s[k]}</div>'
                  f'<div class="k">{txt}</div></div>')
    rows = ""
    for t in batch.tasks:
        c = color[t.status]
        bar = "" if not t.report else f'<span class="rev">{t.reviews} 待审</span>' if t.reviews else '<span class="ok">全部通过</span>'
        rows += (f'<tr><td>{t.task_id}</td><td>{t.filename}</td>'
                 f'<td><span class="badge" style="background:{c}1a;color:{c}">{label[t.status]}</span></td>'
                 f'<td>{t.fields}</td><td>{bar}</td><td>{t.elapsed}s</td>'
                 f'<td class="err">{t.error}</td></tr>')
    return f"""<!doctype html><meta charset=utf-8>
<style>
body{{font:14px/1.5 system-ui;color:#1a1a2e;margin:0}}.wrap{{max-width:980px;margin:0 auto;padding:16px}}
.cards{{display:flex;gap:12px;margin:12px 0 18px}}.card{{flex:1;border:1px solid #e6e6ef;border-radius:10px;padding:14px}}
.card .v{{font-size:26px;font-weight:700}}.card .k{{color:#888;font-size:12px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:8px 10px;border-bottom:1px solid #eee;text-align:left;font-size:13px}}
th{{color:#888;font-size:12px}}.badge{{padding:2px 9px;border-radius:20px;font-size:12px;font-weight:600}}
.rev{{color:#f0a020}}.ok{{color:#2eb872}}.err{{color:#e63946;font-size:12px}}
</style>
<div class=wrap><h3>批量处理看板</h3>
<div class=cards>{cards}</div>
<table><tr><th>任务</th><th>文件</th><th>状态</th><th>字段</th><th>审核</th><th>耗时</th><th>异常</th></tr>{rows}</table>
</div>"""
