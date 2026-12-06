---
name: sys-search
description: >-
  Systematic literature search and evidence distillation workflow for clinical medicine,
  epidemiology, bioinformatics, and medical AI interdisciplinary research.
  Use when the user invokes `/sys-search`, asks to run a systematic literature search
  (系统检索), build seed-driven PICOS or conceptual-facet queries, run PRISMA-compliant
  multi-database retrieval (PubMed, arXiv, bioRxiv, IEEE/ACM, Google Scholar), perform
  forward snowballing, download OA PDFs, or generate Chinese synthesis reports, BibTeX/RIS
  files, and Obsidian/Notion literature cards. Supports `--quick` (rapid landscape) and
  `--deep` (full PRISMA systematic search, default) modes.
---

# Systematic Literature Search (`/sys-search`)

A personalized, reproducible systematic literature search workflow tailored for **Clinical Medicine, Epidemiology, Bioinformatics, and Medical AI** interdisciplinary research.

## Command Syntax & Modes

- `/sys-search <research topic>` or `/sys-search <research topic> --deep` (**Default: Deep PRISMA Mode**)
  - Full 6-stage pipeline: Seed papers → Framework & Query Calibration → Multi-database search → Deterministic Deduplication → Title/Abstract Screening → **⏸ Human Confirmation Checkpoint** → Forward Snowballing → OA PDF Download → 6-Field Extraction & Full Outputs.
- `/sys-search <research topic> --quick` (**Quick Landscape Mode**)
  - Rapid scoping scan: Seed papers → Focused query across PubMed + OpenAlex + arXiv → Deduplication → Rapid screening & paradigm clustering → Concise Chinese landscape report + Top core papers + `.bib`. Skips the human pause, forward snowballing, and bulk PDF downloads unless requested.

## Hard Constraints (Always Enforce)

1. **Time Window**: Rolling **6 years** (`current_year - 6` to `current_year`, inclusive). Explicitly record the exact date range in `search_log.md`.
2. **Language Policy**:
   - **Search queries & included literature**: **English only**.
   - **All outputs** (screening rationales, synthesis report, extraction fields, Obsidian cards): **Pure Chinese, retaining standard English technical terms** (e.g., `hazard ratio (HR)`, `foundation model`, `single-cell RNA-seq`).
3. **Document Types**: **Retain** journal articles, conference papers, preprints (`arXiv`, `bioRxiv`), reviews (`Review`), and conference abstracts — **never silently drop them**; always label their document type and venue tier clearly.
4. **Venue Tier Awareness**: Prioritize and flag high-tier clinical, epidemiology, bioinformatics, and AI/medical-AI journals & conferences per [domain_profile.md](./references/domain_profile.md).
5. **Reproducibility & PRISMA Traceability**: Log exact search date, database name, exact English query string, raw hit count, deduplicated count, and explicit Chinese exclusion reasons for every excluded candidate.

---

## Run Directory Layout

At the start of every run, create a dedicated output folder inside the current workspace:

```text
sys-search-runs/<YYYY-MM-DD>_<topic-slug>/
├── search_log.md             # Query rationale, iterations, DB hit logs, PRISMA Mermaid diagram
├── synthesis_report.md       # Final Chinese landscape & technical route synthesis
├── protocols.md              # 3 distinct executable research protocols (PICOS, covariates, WPs, figures)
├── visual_dashboard.html     # Interactive HTML evidence dashboard
├── references.bib            # Zotero / EndNote BibTeX export
├── references.ris            # Zotero / EndNote RIS export
├── extraction_matrix.csv     # 6-field structured comparison table
├── raw/                      # Raw normalized JSONL per database + dedup/prisma stats
├── pdfs/                     # Downloaded Open Access PDFs (<Year>_<Author>_<ShortTitle>.pdf)
└── cards/                    # Obsidian / Notion style Markdown literature cards
```

---

## Workflow Execution Steps

### Stage 1: Seed Papers & Framework-Driven Query Construction

1. **Locate 2–5 Seed Papers**:
   - Run a quick targeted search via `pubmed-database`, `literature-search-openalex`, or `literature-search-arxiv` to identify 2–5 authoritative or highly representative recent papers on the user's topic.
   - Extract high-frequency author keywords, **MeSH terms**, and domain synonyms from the seed papers.
2. **Build the Conceptual Framework (with Explicit Definition & Cutoff Rationale)**:
   - Choose **PICOS** (for clinical/epidemiology questions) or **Population/Object × Method × Outcome (研究对象 × 方法 × 结局)** (for bioinformatics/medical AI questions).
   - For every facet, explicitly document:
     - **概念定义 (Operational Definition)**
     - **纳入切点与依据 (Cutoff & Rationale)** — e.g., why a 6-year window, why specific dataset/cohort cutoffs, why specific model families or clinical endpoints are included/excluded.
3. **Draft Database-Specific English Queries**:
   - Consult [domain_profile.md](./references/domain_profile.md) for syntax mappings across the 5 target sources: **PubMed**, **arXiv**, **bioRxiv**, **IEEE/ACM (via OpenAlex source/venue filter + web)**, and **Google Scholar (supplemental via web)**.
4. **Hit-Count Calibration**:
   - Check pilot hit counts.
   - If hits are too broad (> 500 in a single database): restrict key terms to `[Title/Abstract]`, add targeted `NOT` exclusion terms, or tighten method/outcome facets.
   - If hits are too narrow (< 20): expand MeSH/synonyms, relax `AND` facets, or broaden from Title to Title/Abstract.
   - Record every iteration (v1 → v2 → final) in `search_log.md` using [search_log_tpl.md](./resources/search_log_tpl.md).

### Stage 2: Multi-Database Retrieval

1. Dispatch the relevant installed skills in parallel where possible:
   - **PubMed**: `pubmed-database` (plus `literature-search-europepmc` for OA full-text links)
   - **arXiv**: `literature-search-arxiv`
   - **bioRxiv**: `literature-search-biorxiv` (note: use narrow date windows or OpenAlex fallback for multi-year bioRxiv coverage so queries do not time out)
   - **IEEE / ACM & Cross-Disciplinary Journals**: `literature-search-openalex` (querying IEEE/ACM venues and high-tier biomedical/AI journals, capturing `cited_by_count`, `doi`, `best_oa_location`)
   - **Google Scholar Supplemental**: `search_web` targeting recent high-impact papers, workshop/conference abstracts, or grey literature missed by APIs.
2. Normalize each database's results into JSON records (fields: `title`, `authors`, `year`, `venue`, `source_db`, `doc_type`, `doi`, `pmid`, `arxiv_id`, `url`, `pdf_url`, `abstract`, `language`, `cited_by_count`) and save to `raw/<db_name>.json`.
3. Update `search_log.md` with exact execution date, final query string, and raw hit count per database.

### Stage 3: Deterministic Deduplication & Pre-Filtering

1. Run [dedup_merge.py](./scripts/dedup_merge.py):
   ```powershell
   python "<SKILL_DIR>/scripts/dedup_merge.py" --input-dir "<RUN_DIR>/raw" --output-dir "<RUN_DIR>/raw" --years 6
   ```
2. Verify that `raw/screened_candidates.json`, `raw/screened_candidates.csv`, and `raw/prisma_counts.json` are generated cleanly.
3. The script automatically:
   - Deduplicates across databases via DOI, PMID, arXiv ID, and normalized title fuzzy matching.
   - Enforces the 6-year rolling window and English-only filter (recording excluded counts for PRISMA).
   - Tags venue tier (`T1-Top`, `T2-Core`, `Preprint`, `Other`) and document type (`Journal`, `Conference`, `Preprint`, `Review`, `Abstract`).

### Stage 4: Title/Abstract Screening & Paradigm Tagging

1. Evaluate candidates in `raw/screened_candidates.json` using [screening_rubric.md](./references/screening_rubric.md):
   - Core evaluation dimensions: **研究类型 (Study Type)**, **样本量/数据集 (Sample Size / Dataset)**, **方法创新性 (Methodological Innovation)**, plus venue tier.
   - Assign **研究流派 / 技术路线标签 (Paradigm / Technical Route Tags)** (e.g., `#Multimodal-FM`, `#Survival-DeepLearning`, `#Causal-Epi`, `#SingleCell-GNN`).
   - Assign one standardized **阅读优先级标签 (`priority_tier`)** to every record: **`核心必读`** (`core_must_read: true`), **`背景参考`**, **`备选`**, or **`排除`**.
   - For every `排除` paper, record a **concise Chinese exclusion reason** with standardized PRISMA code (e.g., `E1-人群/对象不符：仅涉及小鼠动物模型，无临床队列验证`).
2. Update `raw/prisma_counts.json` with screening inclusion/exclusion tallies and exclusion reason breakdown.

---

### ⏸ MANDATORY HUMAN CHECKPOINT (Deep Mode)

> **STOP HERE in `--deep` mode.** Do **not** proceed to Stage 5 (Forward Snowballing / PDF Download) or Stage 6 (Deep Extraction) until the user reviews and approves the shortlist.

Present a concise summary to the user containing:
1. **PRISMA 漏斗概览**：各库命中数 → 去重数 → 筛选后纳入数（含各排除原因统计）。
2. **精筛纳入清单（按技术路线分组）**：展示编号、年份、第一作者、期刊/会议（含等级与类型标签）、技术路线标签、是否 `★ 核心必读`，以及一句话中文核心贡献。
3. **请用户确认**：
   - 哪些文献需要增删或调整为 `★ 核心必读`？
   - 确认后我将对 `★ 核心必读` 执行 **Forward 滚雪球检索**、自动下载 **OA 全文 PDF**，并生成完整的 **6 字段精读提取 + 综述报告 + BibTeX/RIS + Obsidian 卡片**。

*(In `--quick` mode, skip this checkpoint and jump directly to Stage 6 with summary-level extraction.)*

---

### Stage 5: Forward Snowballing & OA PDF Download (After Approval)

1. **Forward Snowballing (施引文献追踪)**:
   - Run [forward_snowball.py](./scripts/forward_snowball.py) on the confirmed `★ 核心必读` papers:
     ```powershell
     python "<SKILL_DIR>/scripts/forward_snowball.py" --included "<RUN_DIR>/raw/included_papers.json" --seen "<RUN_DIR>/raw/screened_candidates.json" --output "<RUN_DIR>/raw/forward_candidates.json" --years 6
     ```
   - Rapidly screen newly discovered high-impact citing papers using the same rubric, merge newly accepted papers into `raw/included_papers.json`, and log the snowballing additions in `search_log.md` (PRISMA "Identification via citation searching" branch).
2. **Open Access PDF Download**:
   - Run [fetch_oa_pdfs.py](./scripts/fetch_oa_pdfs.py):
     ```powershell
     python "<SKILL_DIR>/scripts/fetch_oa_pdfs.py" --input "<RUN_DIR>/raw/included_papers.json" --pdf-dir "<RUN_DIR>/pdfs" --report "<RUN_DIR>/raw/pdf_download_report.json"
     ```
   - Verify downloaded PDFs in `pdfs/` and note any paywalled papers with their DOI/publisher link.

### Stage 6: 6-Field Extraction & Multi-Format Output Generation

1. **Structured 6-Field Extraction** (pure Chinese, English key technical terms retained):
   For every included paper (using downloaded OA full text where available, otherwise abstract + metadata), populate the `extraction` object in `raw/included_papers.json` with:
   - `research_question` (**研究问题**)
   - `dataset_sample` (**数据集或样本**)
   - `core_method` (**核心方法**)
   - `key_findings` (**关键结论与量化指标**)
   - `limitations` (**局限性**)
   - `relevance` (**与我课题的关联点**)
2. **Generate BibTeX, RIS, Obsidian/Notion Cards, and CSV Matrix**:
   Run [export_outputs.py](./scripts/export_outputs.py):
   ```powershell
   python "<SKILL_DIR>/scripts/export_outputs.py" --input "<RUN_DIR>/raw/included_papers.json" --output-dir "<RUN_DIR>" --topic "<Research Topic>"
   ```
3. **Finalize Reports, Executable Protocols & Interactive Visualization**:
   - Complete `search_log.md` (with final PRISMA counts and Mermaid diagram) following [search_log_tpl.md](./resources/search_log_tpl.md).
   - Write `synthesis_report.md` following [synthesis_report_tpl.md](./resources/synthesis_report_tpl.md), synthesizing technical routes, evidence strength, contradictions, and research gaps.
   - Write `protocols.md` following [protocol_tpl.md](./resources/protocol_tpl.md), generating **3 distinct, executable research protocols** (e.g., Clinical/Cohort Epidemiology, Multi-Omics & Genetic Causal Inference, Single-Cell/Spatial Microenvironment & Cell Communication) grounded in the included literature. Each protocol must specify: 背景与证据缺口、研究目的、PICOS（含操作性定义与切点依据）、协变量设定、敏感性分析、阶段分析/工作包、预期结果与图表设计。
   - Run [build_dashboard.py](./scripts/build_dashboard.py) to generate an interactive HTML visualization (`visual_dashboard.html`) summarizing the PRISMA funnel, priority tiers (`核心必读 / 背景参考 / 备选 / 排除`), technical route distribution, year trend, and searchable/filterable 6-field literature matrix:
     ```powershell
     python "<SKILL_DIR>/scripts/build_dashboard.py" --run-dir "<RUN_DIR>" --topic "<Research Topic>"
     ```
   - **Visual Style & Responsive Layout Rule (`--theme light | dark`, default `light`)**:
     - All interactive dashboards (`visual_dashboard` & `protocols_comparison`) default to the **clean light academic brief theme** (`#f8fafc` background, `#ffffff` cards, `1px solid #e2e8f0` borders, matching `build_dashboard.py`) unless the user explicitly specifies `--theme dark` (slate-navy dark theme).
     - **No Horizontal Scrollbars**: Never emit wide multi-column tables with `overflow-x: auto` that clip action buttons (such as `6维精读 ▼`) off-screen. Always use responsive wrapping card-rows (`min-w-0 flex-1` + `shrink-0` action button) or `table-layout: auto` with `overflow-wrap: anywhere` so 100% of controls fit cleanly inside any viewport width.
     - When running in Antigravity, **always write/copy both HTML dashboards into the conversation Artifact directory** (`write_file` + `ArtifactMetadata`) so the user can click and preview them directly in the side pane (rather than opening raw HTML source in the workspace editor).
4. **Validation Checklist**:
   - Confirm `search_log.md`, `synthesis_report.md`, `protocols.md`, `visual_dashboard.html`, `references.bib`, `references.ris`, `extraction_matrix.csv`, `cards/*.md`, and `pdfs/` all exist and are non-empty.
   - Present clickable `file://` links to the user for all key deliverables.
