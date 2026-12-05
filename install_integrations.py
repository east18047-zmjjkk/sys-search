#!/usr/bin/env python3
"""Native cross-platform integration adapter for sys-search.

Safely installs & adapts sys-search Skills and MCP server configuration for:
1. Antigravity (~/.gemini/config/skills & ~/.gemini/config/mcp_config.json)
2. OpenAI Codex CLI / Desktop (~/.codex/skills, ~/.agents/skills, ~/.codex/config.toml)
3. Tencent WorkBuddy (~/.workbuddy/skills with native YAML frontmatter & ~/.workbuddy/mcp.json)
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent
SRC_SKILL = REPO_ROOT / ".agents" / "skills" / "sys-search"
MCP_SCRIPT = REPO_ROOT / "mcp_server.py"
HOME = Path.home()


def _copy_skill_tree(dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(SRC_SKILL, dst)


def _merge_json_mcp(cfg_path: Path, server_name: str = "sys-search-mcp") -> tuple[bool, str]:
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {}
    if cfg_path.exists():
        raw = cfg_path.read_text(encoding="utf-8", errors="replace").strip()
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    data = parsed
            except json.JSONDecodeError:
                bak = cfg_path.with_suffix(cfg_path.suffix + ".bak-syssearch")
                shutil.copy2(cfg_path, bak)
                data = {}
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        servers = {}
        data["mcpServers"] = servers

    servers[server_name] = {
        "command": sys.executable,
        "args": [str(MCP_SCRIPT)],
        "env": {"PYTHONIOENCODING": "utf-8"},
    }
    cfg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return True, str(cfg_path)


def _install_antigravity() -> dict[str, Any]:
    skill_dst = HOME / ".gemini" / "config" / "skills" / "sys-search"
    _copy_skill_tree(skill_dst)
    mcp_path = HOME / ".gemini" / "config" / "mcp_config.json"
    _, written_mcp = _merge_json_mcp(mcp_path, "sys-search-mcp")
    return {
        "platform": "antigravity",
        "ok": True,
        "skill_dir": str(skill_dst),
        "mcp_config": written_mcp,
        "message": "已同步 Antigravity 原生 Skill 并写入 ~/.gemini/config/mcp_config.json（sys-search-mcp）。",
    }


def _install_codex() -> dict[str, Any]:
    codex_skill = HOME / ".codex" / "skills" / "sys-search"
    agents_skill = HOME / ".agents" / "skills" / "sys-search"
    _copy_skill_tree(codex_skill)
    _copy_skill_tree(agents_skill)

    cfg_path = HOME / ".codex" / "config.toml"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    existing = cfg_path.read_text(encoding="utf-8", errors="replace") if cfg_path.exists() else ""

    if existing and not cfg_path.with_suffix(".toml.bak-syssearch").exists():
        shutil.copy2(cfg_path, cfg_path.with_suffix(".toml.bak-syssearch"))

    py_exe = sys.executable.replace("'", "''")
    mcp_p = str(MCP_SCRIPT).replace("'", "''")
    block = (
        "\n[mcp_servers.sys-search]\n"
        f"command = '{py_exe}'\n"
        f"args = ['{mcp_p}']\n\n"
        "[mcp_servers.sys-search.env]\n"
        "PYTHONIOENCODING = 'utf-8'\n"
    )

    if re.search(r"^\[mcp_servers\.sys-search\]", existing, re.M):
        # Replace existing block up to next top-level non-subtable section
        pattern = re.compile(
            r"\n?\[mcp_servers\.sys-search\][\s\S]*?(?=\n\[(?!mcp_servers\.sys-search\.)|\Z)",
            re.M,
        )
        updated = pattern.sub(block.rstrip("\n"), existing)
    else:
        # Insert before [windows] or [projects. if present, else append
        m = re.search(r"^\[(windows|projects\.)", existing, re.M)
        if m:
            updated = existing[: m.start()] + block.lstrip("\n") + "\n" + existing[m.start() :]
        else:
            updated = existing.rstrip() + "\n" + block

    cfg_path.write_text(updated, encoding="utf-8")
    return {
        "platform": "codex",
        "ok": True,
        "skill_dir": str(codex_skill),
        "shared_agents_dir": str(agents_skill),
        "mcp_config": str(cfg_path),
        "message": "已同步 Codex 原生 Skill（~/.codex/skills & ~/.agents/skills）并在 ~/.codex/config.toml 挂载 [mcp_servers.sys-search]。",
    }


def _adapt_workbuddy_skill(skill_md: Path) -> None:
    txt = skill_md.read_text(encoding="utf-8")
    wb_frontmatter = (
        "---\n"
        "name: sys-search\n"
        "display_name: 系统文献检索与方案设计 (sys-search)\n"
        "display_name_en: sys-search Systematic Review Agent\n"
        "description: 临床医学、流行病学、生信与医学AI交叉研究 PRISMA 2020 系统文献检索、精读提取与三方案 Protocol 设计工作流。\n"
        "description_zh: 支持 PubMed / Europe PMC / arXiv / bioRxiv 多库 PRISMA 检索、四级文献优先级、Forward 滚雪球、三份评分可执行 Protocol 与浅色科研看板导出。\n"
        "description_en: PRISMA 2020 systematic literature search, screening, forward snowballing, 6-field Chinese extraction, and 3 scored research protocols.\n"
        "category: research\n"
        "version: 1.0.0\n"
        "author: sys-search\n"
        "---\n\n"
        "> **WorkBuddy 原生执行提示**：请优先调用已连接的 MCP 工具 `sys-search-mcp`（`init_run_workspace`、`search_pubmed`、`search_europepmc`、`search_arxiv`、`run_dedup_merge`、`run_forward_snowball_epmc`、`fetch_oa_pdfs`、`export_and_build_dashboard`）执行全流程；所有结果将自动同步至统一工作台 `http://127.0.0.1:8765`。\n\n"
    )
    if txt.startswith("---"):
        parts = txt.split("---", 2)
        if len(parts) == 3:
            txt = wb_frontmatter + parts[2].lstrip("\r\n")
        else:
            txt = wb_frontmatter + txt
    else:
        txt = wb_frontmatter + txt
    skill_md.write_text(txt, encoding="utf-8")


def _install_workbuddy() -> dict[str, Any]:
    wb_skill = HOME / ".workbuddy" / "skills" / "sys-search"
    _copy_skill_tree(wb_skill)
    _adapt_workbuddy_skill(wb_skill / "SKILL.md")

    mcp_path = HOME / ".workbuddy" / "mcp.json"
    _, written_mcp = _merge_json_mcp(mcp_path, "sys-search-mcp")
    return {
        "platform": "workbuddy",
        "ok": True,
        "skill_dir": str(wb_skill),
        "mcp_config": written_mcp,
        "message": "已原生适配并安装 WorkBuddy Skill（~/.workbuddy/skills/sys-search，含中文元数据与 MCP 调度指引）及 mcp.json；若桌面端需手动信任连接器，可点击旁边的「复制 MCP JSON」在连接器界面粘贴启用。",
    }


def get_integration_status() -> dict[str, Any]:
    agy_skill = (HOME / ".gemini" / "config" / "skills" / "sys-search" / "SKILL.md").exists()
    agy_mcp = False
    agy_mcp_file = HOME / ".gemini" / "config" / "mcp_config.json"
    if agy_mcp_file.exists():
        try:
            agy_mcp = "sys-search-mcp" in (json.loads(agy_mcp_file.read_text(encoding="utf-8")).get("mcpServers") or {})
        except Exception:
            agy_mcp = False

    codex_skill = (HOME / ".codex" / "skills" / "sys-search" / "SKILL.md").exists()
    codex_cfg = HOME / ".codex" / "config.toml"
    codex_mcp = False
    if codex_cfg.exists():
        codex_mcp = "[mcp_servers.sys-search]" in codex_cfg.read_text(encoding="utf-8", errors="replace")

    wb_skill = (HOME / ".workbuddy" / "skills" / "sys-search" / "SKILL.md").exists()
    wb_mcp_file = HOME / ".workbuddy" / "mcp.json"
    wb_mcp = False
    if wb_mcp_file.exists():
        try:
            wb_mcp = "sys-search-mcp" in (json.loads(wb_mcp_file.read_text(encoding="utf-8")).get("mcpServers") or {})
        except Exception:
            wb_mcp = False

    snippet = json.dumps(
        {
            "mcpServers": {
                "sys-search-mcp": {
                    "command": sys.executable,
                    "args": [str(MCP_SCRIPT)],
                    "env": {"PYTHONIOENCODING": "utf-8"},
                }
            }
        },
        ensure_ascii=False,
        indent=2,
    )

    return {
        "repo_root": str(REPO_ROOT),
        "mcp_script": str(MCP_SCRIPT),
        "mcp_json_snippet": snippet,
        "platforms": {
            "antigravity": {
                "detected": (HOME / ".gemini" / "config").exists(),
                "skill_installed": agy_skill,
                "mcp_installed": agy_mcp,
            },
            "codex": {
                "detected": (HOME / ".codex").exists(),
                "skill_installed": codex_skill,
                "mcp_installed": codex_mcp,
            },
            "workbuddy": {
                "detected": (HOME / ".workbuddy").exists(),
                "skill_installed": wb_skill,
                "mcp_installed": wb_mcp,
            },
        },
    }


def install_platform(target: str) -> dict[str, Any]:
    t = target.strip().lower()
    if t == "antigravity":
        return _install_antigravity()
    if t == "codex":
        return _install_codex()
    if t == "workbuddy":
        return _install_workbuddy()
    if t == "all":
        return {
            "ok": True,
            "results": [_install_antigravity(), _install_codex(), _install_workbuddy()],
        }
    raise ValueError(f"Unsupported platform: {target}")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "status"
    if arg == "status":
        print(json.dumps(get_integration_status(), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(install_platform(arg), ensure_ascii=False, indent=2))
