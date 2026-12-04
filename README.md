# `sys-search` — 科研系统检索 Skill

面向 **临床医学、流行病学、生物信息学、医学 AI 交叉领域** 的个人化系统文献检索 Skill（适用于 Antigravity）。

## 核心特性

- **双模式调用**：
  - `/sys-search <课题>` 或 `/sys-search <课题> --deep`：完整系统检索（种子文献 → PICOS / 概念分面与切点依据 → 5 源检索 → 去重 → 精筛 → **人工确认节点** → Forward 滚雪球 → OA PDF 自动下载 → 6 维精读提取与全套导出）。
  - `/sys-search <课题> --quick`：快速摸底（快速多库检索 + 技术路线脉络 + 核心必读清单 + BibTeX）。
- **检索覆盖与硬规则**：
  - 必查源：PubMed、arXiv、bioRxiv、IEEE/ACM（经 OpenAlex 精确检索 + Web）、Google Scholar（补充检索）。
  - 保留预印本（arXiv/bioRxiv）、综述（Review）与会议摘要，明确标注类型与期刊/会议等级（`T1-Top` 等）。
  - 滚动 **近 6 年**、**仅英文文献**；检索式英文，所有分析/筛选理由/报告/卡片均为**纯中文（保留关键英文术语）**。
- **PRISMA 完整留痕 & 全套产出**：
  - `search_log.md`（检索式迭代、切点依据、PRISMA 2020 漏斗数据与 Mermaid 流程图、排除理由明细）
  - `synthesis_report.md`（技术路线图谱、`★ 核心必读` 矩阵、研究空白）
  - `references.bib` & `references.ris`（直接导入 Zotero / EndNote）
  - `cards/*.md`（Obsidian / Notion 风格双链文献卡片，含 YAML frontmatter、`核心必读 / 背景参考 / 备选` 标签与 6 维提取）
  - `extraction_matrix.csv` & `pdfs/`（OA 全文 PDF 自动归档）
  - `visual_dashboard.html`（交互式 PRISMA 漏斗、4 级标签统计、技术路线聚类与 6 维精读检索看板）

## 目录结构

```text
.agents/skills/sys-search/
├── SKILL.md
├── references/
│   ├── domain_profile.md
│   └── screening_rubric.md
├── resources/
│   ├── search_log_tpl.md
│   ├── synthesis_report_tpl.md
│   └── obsidian_card_tpl.md
└── scripts/
    ├── dedup_merge.py
    ├── forward_snowball.py
    ├── fetch_oa_pdfs.py
    ├── export_outputs.py
    └── build_dashboard.py
```

## 同步到全局（所有项目可用）

修改完本仓库中的 Skill 后，在仓库根目录运行：

```powershell
.\sync_global.ps1
```

该脚本会将 `.agents\skills\sys-search` 同步至 `~/.gemini/config/skills/sys-search`，使其在任意 Antigravity 工作区全局生效。
