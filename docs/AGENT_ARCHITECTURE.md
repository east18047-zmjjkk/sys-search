# `sys-search` 跨端科研 Agent 架构与统一工作台设计说明

## 1. 设计目标

将原本依赖特定 IDE 插件环境的 `sys-search` Skill，升级为 **「一套核心引擎 + 4 端 Harness 接入 + 统一本地科研工作台」** 的标准化架构，实现：
1. **跨平台通用接入**：同一套文献检索、PRISMA 去重、Forward 滚雪球、OA 下载、Protocol 生成能力，可无缝运行在 **Antigravity**、**OpenAI Codex CLI**、**腾讯 WorkBuddy** 以及 **DeepSeek / 任意 OpenAI-Compatible Harness** 中。
2. **统一数据总线（Shared Run Store）**：无论由哪个入口发起任务，所有成果均按统一目录结构落盘至 `sys-search-runs/<YYYY-MM-DD>_<topic-slug>/`。
3. **统一可视化工作台（Unified Workbench）**：通过本地轻量 Web 服务（`workbench.py`，默认 `http://127.0.0.1:8765`）提供类似 Antigravity 的双栏科研工作区，采用统一的**浅色科研简报风（Light Academic Brief Theme）**，在一个页面内集中浏览所有历史/实时课题的 PRISMA 看板、三份 Protocol 评分雷达图、Markdown 综述/日志阅读与 Zotero 导出，并支持从网页直接触发 DeepSeek Agent 运行。

---

## 2. 总体系统架构图

```text
+--------------------+   +--------------------+   +--------------------+   +--------------------+
|    Antigravity     |   |  OpenAI Codex CLI  |   |  腾讯 WorkBuddy    |   |  DeepSeek Harness  |
|   (/sys-search)    |   | (AGENTS.md + MCP)  |   | (连接器 + SKILL.md)|   | (deepseek_agent.py)|
+---------+----------+   +---------+----------+   +---------+----------+   +---------+----------+
          |                        |                        |                        |
          +------------------------+------------+-----------+------------------------+
                                                |
                                                ▼
                      +---------------------------------------------------+
                      |      标准 MCP Server (mcp_server.py, stdio)       |
                      |  - 直连 PubMed / Europe PMC / arXiv 公共检索接口   |
                      |  - 封装 dedup_merge / forward_snowball / fetch_oa |
                      |  - 封装 export_outputs / build_dashboard / runs   |
                      +-------------------------+-------------------------+
                                                |
                                                ▼
                      +---------------------------------------------------+
                      |   共享结果总线：sys-search-runs/<YYYY-MM-DD>_<slug>/ |
                      |   search_log.md · synthesis_report.md ·           |
                      |   protocols.md · visual_dashboard.html ·          |
                      |   protocols_dashboard.html · .bib / .ris / .csv   |
                      +-------------------------+-------------------------+
                                                |
                                                ▼
                      +---------------------------------------------------+
                      |     统一科研工作台 (workbench.py, 127.0.0.1:8765)  |
                      |  - 左侧栏：课题列表 + 新建检索 / DeepSeek 对话面板 |
                      |  - 主工作区：PRISMA 看板 | Protocol 评分 | 综述    |
                      |            检索日志 | 6维表格 | 导出与卡片浏览器   |
                      +---------------------------------------------------+
```

---

## 3. 核心模块职责与设计细节

### 3.1 独立全功能 MCP Server（`mcp_server.py`）
- **实现原则**：完全使用 **Python 3.10+ 标准库** 实现标准 **MCP (`2024-11-05` / JSON-RPC 2.0 over `stdio`)**，无需额外安装 `pip` 第三方依赖，任何桌面客户端或 CLI 都能直接拉起。
- **内置速率限制与合规保护**：对 PubMed E-utilities（≤ 3 req/s 无 Key，支持 `NCBI_API_KEY`）、Europe PMC（1 req/s）和 arXiv（≥ 3s 间隔）内置节流器，确保跨平台调用稳定不封禁。
- **暴露的核心 MCP Tools（共 9 个）**：
  1. `init_run_workspace(topic, slug)`：初始化 `sys-search-runs/<date>_<slug>/` 目录骨架。
  2. `search_pubmed(query, max_results, run_dir)`：检索 PubMed 并批量拉取摘要与 DOI/PMCID 写入 `raw/pubmed.json`。
  3. `search_europepmc(query, max_results, include_preprints, run_dir)`：检索 Europe PMC OA 文献及 `SRC:PPR` 预印本写入 `raw/europepmc.json` / `raw/preprints.json`。
  4. `search_arxiv(query, max_results, run_dir)`：检索 arXiv 并标准化写入 `raw/arxiv.json`。
  5. `run_dedup_merge(run_dir, years)`：调用 `dedup_merge.py` 完成跨库去重、6 年英文过滤、顶刊打标与 PRISMA 计数。
  6. `run_forward_snowball_epmc(run_dir, max_core)`：基于 Europe PMC 引文网络对核心文献追踪施引文献，并抓取 PMCID 纯文本。
  7. `fetch_oa_pdfs(run_dir)`：调用 `fetch_oa_pdfs.py` 批量下载与校验 `%PDF` 文件头。
  8. `export_and_build_dashboard(run_dir, topic)`：一键运行 `export_outputs.py` + `build_dashboard.py`，生成 BibTeX、RIS、CSV、Obsidian 卡片与浅色交互看板。
  9. `list_runs()` / `get_run_overview(run_dir)`：列出工作台内已有课题及 PRISMA 统计、Protocol 状态。

### 3.2 DeepSeek / OpenAI-Compatible Harness Runner（`deepseek_agent.py`）
- 通过标准 `https://api.deepseek.com/chat/completions`（或用户自定义 `OPENAI_BASE_URL`）运行多轮 Tool-Calling 循环。
- 直接复用了 `mcp_server.py` 注册的工具 Schema 与执行函数，支持两种运行方式：
  - **CLI 模式**：`python deepseek_agent.py --topic "..." --mode deep`
  - **工作台内嵌模式**：用户在统一工作台页面输入课题并配置 `DEEPSEEK_API_KEY` 环境变量后点击启动，后台异步执行并实时展示日志进度。

### 3.3 统一科研工作台（`workbench.py`）
- **零编译前端 + 统一浅色科研简报风**：纯 Python `http.server` 提供静态/API 服务，打开浏览器即呈现双栏工作台：
  - **左侧导航栏**：自动扫描 `sys-search-runs/` 下全部课题，显示状态徽章（`核心文献数 / Protocol / 看板`），顶部提供 **「新建 DeepSeek Agent 检索」** 弹窗入口与刷新按钮。
  - **主阅读区多 Tab 视图**：
    - `PRISMA 证据看板`：直接内嵌渲染 `<run>/visual_dashboard.html`
    - `三方案评分与对比`：直接内嵌渲染 `<run>/protocols_dashboard.html`（若存在）
    - `综述报告` / `可执行 Protocols` / `检索日志`：自带干净学术排版（含表格、callout、代码高亮与 Markdown→HTML 渲染）
    - `导出与全文库`：一键下载 `references.bib`、`references.ris`、`extraction_matrix.csv`，并统计 `cards/` 与 `raw/fulltexts/` 数量。

---

## 4. 四端接入方式一览（详见 `integrations/` 目录）

| 平台 / Harness | 接入方式 | 配置文件位置 |
| :--- | :--- | :--- |
| **Antigravity** | 原生 `.agents/skills/sys-search/` + 可选 `mcp_server.py` | [integrations/antigravity_mcp.json](../integrations/antigravity_mcp.json) |
| **OpenAI Codex CLI** | 自动读取根目录 `AGENTS.md` + `.agents/skills/` + MCP 配置 | [integrations/codex_config.toml](../integrations/codex_config.toml) |
| **腾讯 WorkBuddy** | 客户端「自定义连接器」导入 `mcp.json` + 导入 `SKILL.md` | [integrations/workbuddy_mcp.json](../integrations/workbuddy_mcp.json) |
| **DeepSeek Harness** | 设置 `DEEPSEEK_API_KEY` 后直接运行 `deepseek_agent.py` 或从工作台启动 | [integrations/deepseek_guide.md](../integrations/deepseek_guide.md) |

---

## 5. 安全与隐私边界
- **不上传个人数据**：`sys-search-runs/`、`*.log` 与 `.env`（含 `DEEPSEEK_API_KEY` / `NCBI_API_KEY`）均处于 `.gitignore` 忽略范围，绝不提交至 Git 仓库。
- **仅监听本地回环地址**：`workbench.py` 默认仅绑定 `127.0.0.1:8765`，不对外网暴露端口；API Key 优先从系统环境变量读取，不硬编码进任何代码或前端页面。
