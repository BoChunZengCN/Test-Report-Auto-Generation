# T1 供应商试验报告 Agent

汽车 T1 供应商试验报告自动化:解析多来源检测报告 → 定位抽取(零幻觉)→ 单位换算/异常标记 → 映射 OEM 模板 → 生成报告,全程人工审核 + 数据溯源。

## 核心设计
- **零幻觉**:LLM 只输出"定位指针",数值由代码按坐标原样搬运,绝不生成。
- **全程溯源**:每个字段携带来源(文件/页/bbox/原文/换算痕迹),审核时可在 PDF 原件上高亮定位。
- **规则库沉淀**:人工确认的提取锚点经二次确认沉淀入库,可审计、可回滚,越用越省人工(进化的是规则库,非模型)。
- **强制人工审核**:任何报告都过审核工作台,待审项清零才允许导出。

## 工作流
```
上传(单份/批量) → 解析 → 定位(规则库+LLM) → 抽取(代码搬值) → 标准化(换算/标异常)
→ 审核工作台(进度/状态/原件高亮溯源) → 规则沉淀 → 映射 OEM → 生成 Word
```

## 模块
| 模块 | 职责 |
|---|---|
| `parser` | 解析 PDF/Word/Excel/CSV |
| `pdf_preview` | PDF 渲染页图 + 真实坐标提取(原版式预览) |
| `locator` | LLM/规则定位,过滤非法指针防幻觉 |
| `extract` | 按指针零生成抽取 + 绑定溯源 |
| `units` / `textfmt` | 单位换算 / 规格格式化 |
| `normalizer` | 数值标准化(确定性换算) |
| `flags` | 异常标记(超量程/低置信/换算) |
| `schema` / `provenance` | 数据模型 + 溯源 |
| `rules` / `rule_store` | 规则库(匹配/沉淀/回滚,人工确认门控) |
| `mapper` / `generator` | OEM 映射 / Word 生成 |
| `audit` | 审计日志 |
| `batch` | 批量处理 + 任务状态 |
| `workbench` | 审核工作台 / 批量看板 / 原版式预览 UI |
| `pipeline` | 编排 |

## 运行
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...   # 不设则走规则/启发式
streamlit run app.py
```

## 测试
```bash
python3 -m unittest discover -s tests    # 46 项,TDD,零网络依赖
```

## 说明
- Schema 当前用标准库 dataclass(无 pydantic 依赖);生产可平替 Pydantic v2。
- LLM 定位器在无 API key 时回退启发式匹配,便于离线开发与测试。
