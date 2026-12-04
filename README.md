<div align="center">

# 🔬 `sys-search` — 科研系统文献检索与证据蒸馏 Agent Skill

**把「找种子文献 → PICOS 构建 → 多库 PRISMA 检索 → 精筛分级 → Forward 滚雪球 → 全文精读 → Zotero / Obsidian / 交互看板」打包成一条斜杠指令。**

[![PRISMA 2020](https://img.shields.io/badge/PRISMA-2020_Compliant-10b981?style=flat-square)](#核心工作流)
[![Agent Skill](https://img.shields.io/badge/Antigravity-Agent_Skill-3b82f6?style=flat-square)](#快速安装与使用)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B_Stdlib_Only-f59e0b?style=flat-square)](#仓库结构)
[![Outputs](https://img.shields.io/badge/Export-BibTeX%20%7C%20RIS%20%7C%20Obsidian%20%7C%20HTML-8b5cf6?style=flat-square)](#开箱即用的科研产出)

*专为 **临床医学 · 流行病学 · 生物信息学 · 医学 AI 交叉研究** 打造*

</div>

---

## ✨ 为什么做 `sys-search`？

做交叉学科科研时，传统的文献检索往往卡在 4 个痛点上：
1. **查不全、标准乱**：PubMed、arXiv、bioRxiv/medRxiv、IEEE/ACM、Google Scholar 来回切换，预印本与顶刊混淆，事后写论文 Methods 时找不回当时的检索式与命中数。
2. **AI 幻觉与不可复现**：直接让大模型总结文献，容易漏掉真实 DOI/PMID，或者把不相关文献混在一起，缺少明确的 **纳入/排除依据**。
3. **筛选粒度粗**：要么几百篇摘要看不过来，要么不知道哪些是必须精读的奠基研究、哪些只是背景引用。
4. **成果难沉淀**：聊完天就散了，没法直接导入 **Zotero / EndNote**，也没法同步进 **Obsidian / Notion** 双链笔记库。

**`sys-search` 把这套资深科研人员的系统检索习惯完全工程化、脚本化与可复现化**——你只需要输入 `/sys-search <你的课题>`，Agent 负责脏活累活，并在关键节点停下来请你拍板。

---

## 🚀 核心亮点

- **🌱 种子文献反推 + 框架定界**：先锁定 2–5 篇代表性种子文献提取高频词与 MeSH 词，再基于 **PICOS /「研究对象 × 方法 × 结局」** 生成检索式，并强制标注每条切点（如时间窗、队列、结局定义）的依据。
- **🌐 5 源联合检索 + 严格口径**：覆盖 **PubMed**、**arXiv**、**bioRxiv/medRxiv**、**IEEE/ACM** 与 **Google Scholar 补充**；保留预印本、综述与会议摘要并显式标注期刊/会议等级；默认滚动近 6 年英文文献，中文输出（保留核心英文术语）。
- **🏷️ 四级阅读优先级 + 流派双标签**：每篇文献自动打上 **技术路线标签**（如 `#UKB-Plasma-Proteomics`、`#Lung-scRNA`）以及四级阅读标签：**`★ 核心必读` / `背景参考` / `备选` / `排除`**。
- **⏸ 人机协同断点（Checkpoint）**：`--deep` 模式下在精筛完成后暂停，展示 PRISMA 漏斗与分组清单，由你确认后再对 `★ 核心必读` 发起 **Forward 滚雪球** 与 **OA 全文拉取**。
- **📊 零依赖脚本 + 交互式可视化看板**：全部 Python 辅助脚本基于标准库实现，一键导出 Zotero `.bib/.ris`、CSV 6 维精读矩阵、Obsidian 双链卡片以及交互式 HTML 证据看板。

---

## 🧭 6 阶段 PRISMA 2020 工作流

```mermaid
flowchart LR
    S1["1. 种子文献与<br/>PICOS/切点构建"] --> S2["2. 多库并行检索<br/>PubMed/arXiv/bioRxiv/IEEE"]
    S2 --> S3["3. 脚本自动去重<br/>DOI/PMID/标题匹配"]
    S3 --> S4["4. 精筛打标<br/>核心必读/背景/备选/排除"]
    S4 --> CP{"⏸ 人工确认清单<br/>(--deep 模式)"}
    CP -->|确认| S5["5. Forward 滚雪球<br/>+ OA 全文下载"]
    S5 --> S6["6. 6维中文精读<br/>+ 报告/Bib/Obsidian/看板"]
```

---

## 📦 开箱即用的科研产出

每次运行 `/sys-search <课题>` 都会在 `sys-search-runs/<YYYY-MM-DD>_<topic>/` 下沉淀完整的科研证据包：

| 交付文件 | 用途说明 |
| :--- | :--- |
| **`synthesis_report.md`** | 纯中文研究态势综述、技术路线图谱、`★ 核心必读` 深度对比矩阵、研究空白与实验设计对齐建议 |
| **`protocols.md`** | **3 份方向有明显区分度的可执行研究 Protocol**（含背景、目的、PICOS 定义与切点、协变量、敏感性分析、阶段工作包与预期图表） |
| **`search_log.md`** | 可直接写入论文 Methods 的完整留痕：种子文献、PICOS 切点依据、各库精确检索式、PRISMA 漏斗图与 `E1–E6` 排除明细 |
| **`visual_dashboard.html`** | 交互式 HTML 看板：PRISMA 漏斗、4 级标签统计、点击技术路线联动筛选、关键词实时检索与 6 维精读卡片展开 |
| **`extraction_matrix.csv`** | 结构化 6 维精读对比表（`研究问题 / 数据集或样本 / 核心方法 / 关键结论与量化指标 / 局限性 / 与我课题的关联点`） |
| **`references.bib` & `references.ris`** | 带技术路线与优先级关键词的标准化题录，一键导入 **Zotero / EndNote** |
| **`cards/*.md`** | **Obsidian / Notion** 风格文献笔记卡片（含 YAML frontmatter、`#tags` 与 `[[synthesis_report]]` 双链） |
| **`pdfs/` & `raw/fulltexts/`** | 自动抓取并校验的 Open Access 全文 PDF 与纯文本 |

---

## ⚡ 快速安装与使用

### 1. 克隆并同步至全局 Skill 目录

```powershell
git clone https://github.com/east18047-zmjjkk/sys-search.git
cd sys-search
.\sync_global.ps1
```

> 脚本会将 `.agents\skills\sys-search` 同步至 `~/.gemini/config/skills/sys-search`，之后你在**任何科研项目工作区**都能直接通过 `/sys-search` 唤醒该工作流。

### 2. 前置依赖说明

- **Python 3.10+**：Skill 内置脚本（去重、滚雪球、导出、看板生成）**仅依赖 Python 标准库**，无需额外安装第三方包。
- **底层数据库 Skill（Antigravity 科研插件）**：配合 `pubmed-database`、`literature-search-europepmc`、`literature-search-arxiv`、`literature-search-biorxiv`、`literature-search-openalex`（需安装 `uv` 运行其官方 CLI）。

### 3. 调用指令

```text
# 完整 PRISMA 系统检索（默认 --deep 模式，含精筛确认节点与 Forward 滚雪球）
/sys-search 基于多模态医学影像与临床电子病历预测脓毒症院内死亡风险

# 快速摸底模式（10 分钟看领域脉络 + 核心必读 + BibTeX）
/sys-search 空间转录组识别肿瘤微环境免疫检查点 --quick
```

---

## 📁 仓库结构

```text
.
├── .agents/skills/sys-search/
│   ├── SKILL.md                        # 总控 SOP 与双模式调用定义
│   ├── references/
│   │   ├── domain_profile.md           # 临床/生信/医学AI 顶刊顶会列表与 5 源检索映射
│   │   └── screening_rubric.md         # 四级标签、技术路线规范与 PRISMA E1-E6 排除代码
│   ├── resources/
│   │   ├── search_log_tpl.md           # PRISMA 检索留痕模板
│   │   ├── synthesis_report_tpl.md     # 技术路线与综述报告模板
│   │   ├── protocol_tpl.md             # 三方向可执行研究 Protocol 模板
│   │   └── obsidian_card_tpl.md        # Obsidian 双链文献卡片模板
│   └── scripts/
│       ├── dedup_merge.py              # 跨库 DOI/PMID/arXiv/标题去重与 6 年英文过滤
│       ├── forward_snowball.py         # OpenAlex Forward 施引文献追踪
│       ├── fetch_oa_pdfs.py            # OA PDF 下载与 %PDF 文件头校验
│       ├── export_outputs.py           # 导出 BibTeX / RIS / CSV 矩阵 / Obsidian 卡片
│       └── build_dashboard.py          # 生成交互式 HTML 证据看板
├── sync_global.ps1                     # 一键同步至全局 ~/.gemini/config/skills/sys-search
└── README.md
```

---

## 🤝 自定义扩展

你可以直接按自己的学科习惯微调后重新运行 `.\sync_global.ps1`：
- 修改 `references/domain_profile.md` 中的顶刊/顶会白名单与默认检索数据库；
- 修改 `references/screening_rubric.md` 中的标签体系与排除规则；
- 修改 `SKILL.md` 中的时间窗（默认 6 年）、语言策略或人工介入断点。

---

<div align="center">

如果这个工作流帮你省下了文献整理的重复劳动，欢迎点一个 **Star ⭐** 或提 Issue 交流你的科研检索习惯！

</div>
