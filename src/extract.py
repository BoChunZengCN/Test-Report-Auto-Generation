"""U4 零生成抽取:按指针从 ParsedDoc 原样取值,并绑定 provenance。
LLM 只产出指针(eid),数值由本模块代码搬运,绝不改写。"""
from __future__ import annotations
from .docmodel import ParsedDoc
from .provenance import bind, Provenance


def extract(doc: ParsedDoc, pointer: str) -> tuple[str, Provenance]:
    el = doc.by_id(pointer)            # 越界自动 raise
    raw = el.text                      # 原样,逐字一致
    prov = bind(doc.source_file, el.page, el.bbox, raw, el.confidence)
    return raw, prov
