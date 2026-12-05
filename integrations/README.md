# 跨端接入与统一工作台快速上手

## 1. 启动统一科研工作台（任何时候看所有结果）

```powershell
python workbench.py
```

浏览器自动打开 `http://127.0.0.1:8765`，即可在同一界面浏览所有通过 Antigravity / Codex / WorkBuddy / DeepSeek 生成的 PRISMA 看板、Protocol 评分雷达图、综述与导出文件。

---

## 2. 腾讯 WorkBuddy 接入方式

1. **接入 MCP 工具（使 WorkBuddy 具备检索/去重/导出能力）**：
   - 打开 WorkBuddy 客户端 → 左侧 **连接器（Connectors）** → **自定义连接器（Custom Connector）**（或编辑 `mcp.json`）。
   - 填入 [workbuddy_mcp.json](./workbuddy_mcp.json) 的配置（Command: `python`，Args: `<仓库路径>/mcp_server.py`），保存并点击**信任/启用**。
2. **导入工作流规范（SKILL.md）**：
   - 在 WorkBuddy **【技能 / 专家】** 中导入仓库里的 `.agents/skills/sys-search/` 文件夹（核心指令在 `SKILL.md`）。

---

## 3. OpenAI Codex CLI 接入方式

1. 直接在本仓库目录启动 `codex`（Codex 会自动读取根目录的 `AGENTS.md` 与 `.agents/skills/sys-search/`）。
2. 将 [codex_config.toml](./codex_config.toml) 的 `[mcp_servers.sys-search]` 段追加到 `~/.codex/config.toml` 后重启 Codex 即可。

---

## 4. DeepSeek / OpenAI-Compatible Harness 运行方式

### 方式 A：命令行启动
```powershell
$env:DEEPSEEK_API_KEY="sk-your-key"
python deepseek_agent.py --topic "你的研究课题" --mode quick
```

### 方式 B：直接从统一工作台发起
1. 运行 `python workbench.py` 打开 `http://127.0.0.1:8765`。
2. 点击左侧 **「+ DeepSeek 新建检索」**，输入课题与 API Key（或依赖环境变量 `DEEPSEEK_API_KEY`）即可在后台运行并实时刷新结果。

---

## 5. Antigravity 接入方式

- 原生已通过 `.\sync_global.ps1` 同步 `/sys-search`；若希望也使用独立 `sys-search-mcp` 工具集，将 [antigravity_mcp.json](./antigravity_mcp.json) 合并进你的 Antigravity MCP 配置即可。
