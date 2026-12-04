# 系统检索日志与 PRISMA 留痕 (`search_log.md`)

- **研究主题**：`<Topic>`
- **运行模式**：`--deep` / `--quick`
- **检索执行日期**：`<YYYY-MM-DD>`
- **时间窗口**：`<YYYY-6> – <YYYY>`（近 6 年）
- **语言限制**：English only
- **文献类型策略**：保留 Journal / Conference / Preprint (arXiv, bioRxiv) / Review / Conference Abstract（明确标注类型）

---

## 1. 种子文献与高频词/MeSH 提取

| # | 种子文献 (Author, Year) | 来源期刊/会议 | 提取的核心关键词 / MeSH 词 |
| :--- | :--- | :--- | :--- |
| 1 | | | |
| 2 | | | |

---

## 2. 概念框架与定义/切点依据

*(采用 PICOS 或「研究对象 × 方法 × 结局」分面)*

| 概念分面 | 操作性定义 (Operational Definition) | 纳入切点与依据 (Cutoff & Rationale) | 英文检索词 / MeSH 词 |
| :--- | :--- | :--- | :--- |
| 分面 1 | | | |
| 分面 2 | | | |
| 分面 3 | | | |

---

## 3. 多数据库检索式与调优迭代记录

| 数据库 | 版本 | 检索日期 | 精确英文检索式 | 命中数 | 调优动作（限 Title/Abstract、加 NOT、扩同义词等） |
| :--- | :--- | :--- | :--- | :---: | :--- |
| PubMed | v1 | | `...` | | |
| PubMed | final | | `...` | | |
| arXiv | final | | `...` | | |
| bioRxiv | final | | `...` | | |
| IEEE / ACM (OpenAlex) | final | | `...` | | |
| Google Scholar (补充) | final | | `...` | | |

---

## 4. PRISMA 2020 筛选漏斗与流程图

- **数据库检索总命中数 (Identified via databases)**：`N = <total_raw>`
- **自动去重剔除 (Duplicates removed)**：`n = <duplicates>`
- **时间/语言自动过滤剔除 (Out-of-window / Non-English)**：`n = <auto_excluded>`
- **进入标题/摘要筛选 (Records screened)**：`n = <screened>`
- **标题/摘要阶段排除 (Records excluded)**：`n = <screen_excluded>`
  - `E1` 研究对象/人群不符：`n = ...`
  - `E2` 方法/干预不符：`n = ...`
  - `E3` 结局/评估指标不符：`n = ...`
  - `E4` 信息不足/无实证数据：`n = ...`
  - `E5` 重复发表/版本覆盖：`n = ...`
- **Forward 滚雪球新增纳入 (Identified via forward citation searching)**：`n = <forward_added>`
- **最终纳入文献总数 (Total studies included)**：`N = <final_included>`（其中 `★ 核心必读`：`n = <core_count>`）

```mermaid
flowchart TD
    A["多库检索命中 (N = <total_raw>)"] --> B["去除重复与超限 (n = <removed>)"]
    B --> C["进入标题/摘要初筛 (n = <screened>)"]
    C --> D["精筛排除 (n = <screen_excluded>)"]
    C --> E["精筛纳入 (n = <screen_included>)"]
    F["Forward 滚雪球追踪 (n = <forward_raw>)"] --> G["滚雪球新增纳入 (n = <forward_added>)"]
    E --> H["最终纳入文献 (N = <final_included>)"]
    G --> H
```

---

## 5. 排除文献明细与排除理由

| CiteKey / 标题 | 年份 | 来源 | 排除代码 | 排除理由（中文） |
| :--- | :---: | :--- | :---: | :--- |
| | | | | |
