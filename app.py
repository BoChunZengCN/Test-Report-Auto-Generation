"""Streamlit 入口:单份/批量上传 -> 看板 -> 审核工作台(进度/状态/溯源) -> 沉淀/导出。"""
import tempfile
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from src import pipeline, workbench, batch
from src.rule_store import RuleStore, sink_confirmed

st.set_page_config(page_title="T1 试验报告 Agent", layout="wide")
st.title("T1 供应商试验报告 Agent")

oem = st.selectbox("目标主机厂", ["volkswagen"])
ups = st.file_uploader("上传检测报告(可多选)", accept_multiple_files=True,
                       type=["pdf", "docx", "doc", "xlsx", "xls", "csv"])

if ups and st.button("① 批量运行 Agent"):
    paths = []
    for up in ups:
        tmp = Path(tempfile.gettempdir()) / up.name
        tmp.write_bytes(up.getbuffer()); paths.append(str(tmp))
    st.session_state.batch = batch.run_batch(paths, oem)
    st.session_state.sel = None

b = st.session_state.get("batch")
if b:
    components.html(workbench.render_board(b), height=380, scrolling=True)
    # 选择某个任务进入审核
    opts = {f"{t.task_id} · {t.filename}": i for i, t in enumerate(b.tasks)
            if t.status in ("review", "done")}
    pick = st.selectbox("进入审核工作台", ["—"] + list(opts))
    if pick != "—":
        t = b.tasks[opts[pick]]
        html = (workbench.render_preview(t.report, t.page_imgs)
                if t.page_imgs else workbench.render(t.report))
        components.html(html, height=860, scrolling=True)
        c1, c2 = st.columns(2)
        if c1.button("② 沉淀新规则(人工确认)"):
            added = sink_confirmed(RuleStore(), t.report, t.filename)
            st.success(f"已沉淀 {len(added)} 条规则:{added}" if added else "无可沉淀字段")
        if t.report.is_ready and c2.button("③ 生成 OEM 报告"):
            out = str(Path(tempfile.gettempdir()) / f"{t.report.report_no}_{oem}.docx")
            pipeline.export(t.report, oem, out)
            st.download_button("下载 Word", Path(out).read_bytes(), file_name=Path(out).name)
