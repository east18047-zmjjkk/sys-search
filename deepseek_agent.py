#!/usr/bin/env python3
"""Standalone DeepSeek / OpenAI-Compatible Agent Harness for sys-search.

Reuses mcp_server.py tools plus sandboxed run-directory file read/write tools so
DeepSeek (deepseek-chat / deepseek-reasoner) or any OpenAI-compatible model
can execute the full sys-search workflow and persist outputs to sys-search-runs/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

import install_integrations
import mcp_server

REPO_ROOT = Path(__file__).resolve().parent
SKILL_MD = REPO_ROOT / ".agents" / "skills" / "sys-search" / "SKILL.md"
PROTOCOL_TPL = REPO_ROOT / ".agents" / "skills" / "sys-search" / "resources" / "protocol_tpl.md"
RUNS_ROOT = (REPO_ROOT / "sys-search-runs").resolve()


def _safe_run_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = (REPO_ROOT / p).resolve()
    else:
        p = p.resolve()
    if RUNS_ROOT not in p.parents and p != RUNS_ROOT:
        raise PermissionError(f"Access restricted to sys-search-runs/: {p}")
    return p


def _tool_read_run_file(path: str, max_chars: int = 24000) -> dict[str, Any]:
    p = _safe_run_path(path)
    if not p.exists():
        return {"error": f"File not found: {p}"}
    txt = p.read_text(encoding="utf-8", errors="replace")
    return {"path": str(p), "truncated": len(txt) > max_chars, "content": txt[:max_chars]}


def _tool_write_run_file(path: str, content: str) -> dict[str, Any]:
    p = _safe_run_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return {"path": str(p), "bytes": len(content.encode("utf-8"))}


EXTRA_TOOLS = [
    {
        "name": "read_run_file",
        "description": "Read a JSON/Markdown/CSV file inside sys-search-runs/ (truncated to max_chars).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "max_chars": {"type": "integer", "default": 24000},
            },
            "required": ["path"],
        },
        "handler": _tool_read_run_file,
    },
    {
        "name": "write_run_file",
        "description": "Write included_papers.json, search_log.md, synthesis_report.md, or protocols.md inside sys-search-runs/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
        "handler": _tool_write_run_file,
    },
]


def _openai_tools_schema() -> list[dict[str, Any]]:
    all_specs = mcp_server.TOOLS_SPEC + EXTRA_TOOLS
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["inputSchema"],
            },
        }
        for t in all_specs
    ]


def _dispatch_tool(name: str, args: dict[str, Any]) -> str:
    extra_map = {t["name"]: t["handler"] for t in EXTRA_TOOLS}
    if name in extra_map:
        res = extra_map[name](**args)
    else:
        res = mcp_server.call_tool(name, args)
    return json.dumps(res, ensure_ascii=False)


def _chat_completion(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> dict[str, Any]:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = json.dumps(
        {
            "model": model,
            "messages": messages,
            "tools": tools,
            "temperature": 0.2,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_agent(
    topic: str,
    mode: str = "quick",
    api_key: str = "",
    base_url: str = "",
    model: str = "deepseek-chat",
    max_turns: int = 18,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    install_integrations.load_repo_env()
    key = (api_key or os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("Missing API key: set DEEPSEEK_API_KEY (or pass --api-key).")
    url = (base_url or os.environ.get("DEEPSEEK_BASE_URL") or os.environ.get("OPENAI_BASE_URL") or "https://api.deepseek.com").strip()

    skill_guide = SKILL_MD.read_text(encoding="utf-8")[:6500] if SKILL_MD.exists() else ""
    proto_guide = PROTOCOL_TPL.read_text(encoding="utf-8")[:3500] if PROTOCOL_TPL.exists() else ""

    system_prompt = (
        "You are the sys-search Autonomous Systematic Literature Search Agent.\n"
        "Follow the PRISMA 2020 workflow strictly:\n"
        "1. Call init_run_workspace(topic) first.\n"
        "2. Run search_pubmed, search_europepmc (journals + preprints), and search_arxiv.\n"
        "3. Call run_dedup_merge(run_dir).\n"
        "4. Read raw/screened_candidates.json, evaluate relevance, assign priority_tier (核心必读/背景参考/备选/排除), "
        "paradigm_tags, 6-field Chinese extraction, and write raw/included_papers.json + raw/excluded_papers.json.\n"
        "5. If mode=='deep', check forward snowballing + fetch_oa_pdfs.\n"
        "6. Call export_and_build_dashboard(run_dir, topic), and write search_log.md, synthesis_report.md, and protocols.md "
        "(3 scored distinct protocols in pure Chinese keeping English technical terms).\n"
        "Never fabricate DOIs, PMIDs, or metrics.\n\n"
        f"--- SKILL REFERENCE ---\n{skill_guide}\n\n--- PROTOCOL TEMPLATE ---\n{proto_guide}"
    )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"请按 --{mode} 模式执行系统文献检索并输出全部报告与三份评分可执行 Protocol。研究课题：{topic}"},
    ]
    tools = _openai_tools_schema()
    log_lines: list[str] = []

    def emit(msg: str) -> None:
        log_lines.append(msg)
        if on_log:
            on_log(msg)
        else:
            print(msg, flush=True)

    emit(f"[Agent] Starting sys-search ({mode}) via {url} model={model}")
    final_answer = ""

    for turn in range(1, max_turns + 1):
        resp = _chat_completion(url, key, model, messages, tools)
        choice = resp["choices"][0]
        msg = choice["message"]
        messages.append(msg)

        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            final_answer = msg.get("content") or ""
            emit(f"[Turn {turn}] Completed.")
            break

        for tc in tool_calls:
            fn_name = tc["function"]["name"]
            try:
                fn_args = json.loads(tc["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                fn_args = {}
            emit(f"[Turn {turn}] Tool -> {fn_name}({list(fn_args.keys())})")
            try:
                out_str = _dispatch_tool(fn_name, fn_args)
            except Exception as exc:
                out_str = json.dumps({"error": str(exc)}, ensure_ascii=False)
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": out_str[:18000],
            })

    return {"final_answer": final_answer, "logs": log_lines}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run sys-search using DeepSeek or OpenAI-compatible Harness.")
    parser.add_argument("--topic", required=True, help="Research topic")
    parser.add_argument("--mode", default="quick", choices=["quick", "deep"])
    parser.add_argument("--model", default="deepseek-chat")
    parser.add_argument("--base-url", default="")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--max-turns", type=int, default=18)
    args = parser.parse_args()

    res = run_agent(
        topic=args.topic,
        mode=args.mode,
        api_key=args.api_key,
        base_url=args.base_url,
        model=args.model,
        max_turns=args.max_turns,
    )
    print("\n=== FINAL SUMMARY ===\n")
    print(res["final_answer"])


if __name__ == "__main__":
    main()
