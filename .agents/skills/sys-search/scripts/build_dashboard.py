#!/usr/bin/env python3
"""Generate an interactive, self-contained HTML visualization dashboard
for a sys-search run (PRISMA funnel, priority tiers, route clusters,
year trends, and searchable 6-field literature matrix)."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


def build_html(
    topic: str,
    prisma: dict[str, Any],
    included: list[dict[str, Any]],
    excluded: list[dict[str, Any]],
) -> str:
    payload = {
        "topic": topic,
        "prisma": prisma,
        "included": [
            {
                "citekey": p.get("citekey", ""),
                "title": p.get("title", ""),
                "authors": "; ".join(p.get("authors") or []) if isinstance(p.get("authors"), list) else str(p.get("authors") or ""),
                "year": p.get("year") or "",
                "venue": p.get("venue") or "N/A",
                "venue_tier": p.get("venue_tier") or "Other",
                "doc_type": p.get("doc_type") or "Journal",
                "priority_tier": p.get("priority_tier") or ("核心必读" if p.get("core_must_read") else "背景参考"),
                "core_must_read": bool(p.get("core_must_read") or p.get("priority_tier") == "核心必读"),
                "paradigm_tags": p.get("paradigm_tags") or [],
                "source_dbs": p.get("source_dbs") or [p.get("source_db", "")],
                "doi": p.get("doi") or "",
                "url": p.get("url") or "",
                "pdf_local": p.get("pdf_local") or "",
                "extraction": p.get("extraction") or {},
            }
            for p in included
        ],
        "excluded": [
            {
                "citekey": p.get("citekey", ""),
                "title": p.get("title", ""),
                "year": p.get("year") or "",
                "venue": p.get("venue") or "N/A",
                "doc_type": p.get("doc_type") or "Journal",
                "priority_tier": "排除",
                "exclusion_code": p.get("exclusion_code") or "E3",
                "exclusion_reason": p.get("exclusion_reason") or "",
                "url": p.get("url") or "",
            }
            for p in excluded
        ],
    }

    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    safe_topic = html.escape(topic or "系统文献检索可视化看板")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>sys-search · {safe_topic}</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    body {{
      background: var(--background, #f8fafc);
      color: var(--foreground, #0f172a);
      font-size: 14px;
      overflow-x: hidden;
    }}
    .card-box {{
      background: var(--card, #ffffff);
      border: 1px solid var(--card-border, var(--border, #e2e8f0));
    }}
    .muted {{ color: var(--muted-foreground, #64748b); }}
    .badge-core {{ background: rgba(239, 68, 68, 0.14); color: #dc2626; border: 1px solid rgba(239, 68, 68, 0.35); }}
    .badge-bg {{ background: rgba(59, 130, 246, 0.14); color: #2563eb; border: 1px solid rgba(59, 130, 246, 0.35); }}
    .badge-alt {{ background: rgba(245, 158, 11, 0.14); color: #d97706; border: 1px solid rgba(245, 158, 11, 0.35); }}
    .badge-exc {{ background: rgba(100, 116, 139, 0.14); color: #64748b; border: 1px solid rgba(100, 116, 139, 0.35); }}
    .break-words {{ overflow-wrap: anywhere; word-break: break-word; }}
  </style>
</head>
<body class="antialiased m-0 p-3 sm:p-5">
  <div class="max-w-7xl mx-auto space-y-4">
    <!-- Header -->
    <div class="card-box rounded-xl p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div class="min-w-0">
        <div class="text-xs uppercase tracking-wider muted font-semibold">sys-search · PRISMA 2020 可视化证据看板</div>
        <h1 class="text-lg sm:text-xl font-bold mt-1 break-words">{safe_topic}</h1>
      </div>
      <div class="flex flex-wrap gap-2 text-xs shrink-0">
        <span id="meta-window" class="px-2.5 py-1 rounded-full card-box font-medium"></span>
        <span id="meta-date" class="px-2.5 py-1 rounded-full card-box muted"></span>
      </div>
    </div>

    <!-- KPI Cards -->
    <div id="kpi-grid" class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3"></div>

    <!-- Charts Row -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div class="card-box rounded-xl p-4">
        <h2 class="text-sm font-semibold mb-3">PRISMA 筛选漏斗与排除原因</h2>
        <div id="prisma-chart" class="space-y-2 text-xs"></div>
      </div>
      <div class="card-box rounded-xl p-4">
        <h2 class="text-sm font-semibold mb-3">研究流派 / 技术路线分布（点击过滤）</h2>
        <div id="route-chart" class="space-y-2 text-xs"></div>
      </div>
      <div class="card-box rounded-xl p-4 flex flex-col justify-between gap-4">
        <div>
          <h2 class="text-sm font-semibold mb-3">纳入文献年份趋势与类型分布</h2>
          <div id="year-chart" class="w-full"></div>
        </div>
        <div id="doctype-pills" class="flex flex-wrap gap-2 text-xs pt-2 border-t border-[var(--border,#e2e8f0)]"></div>
      </div>
    </div>

    <!-- Interactive Explorer -->
    <div class="card-box rounded-xl p-4 space-y-3">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div id="tier-tabs" class="flex flex-wrap gap-1.5 text-xs"></div>
        <div class="flex flex-wrap items-center gap-2">
          <select id="route-select" class="text-xs rounded-lg px-2.5 py-1.5 card-box max-w-[200px]">
            <option value="">全部技术路线标签</option>
          </select>
          <input id="search-input" type="search" placeholder="搜索标题、CiteKey、方法、基因、队列..." class="text-xs rounded-lg px-3 py-1.5 card-box w-56 sm:w-64" />
        </div>
      </div>

      <div id="result-count" class="text-xs muted"></div>

      <div class="overflow-x-hidden">
        <div id="paper-tbody" class="divide-y divide-[var(--border,#e2e8f0)]"></div>
      </div>
    </div>
  </div>

  <script>
    const DATA = {data_json};

    const state = {{
      tab: "all_included",
      route: "",
      query: "",
      expandedKey: null
    }};

    const tierCounts = {{
      "核心必读": DATA.included.filter(p => p.priority_tier === "核心必读").length,
      "背景参考": DATA.included.filter(p => p.priority_tier === "背景参考").length,
      "备选": DATA.included.filter(p => p.priority_tier === "备选").length,
      "排除": DATA.excluded.length
    }};

    document.getElementById("meta-window").textContent = "检索窗口: " + (DATA.prisma.year_window || "近6年");
    document.getElementById("meta-date").textContent = "生成: " + (DATA.prisma.generated_at || "").slice(0, 10);

    function badgeClass(tier) {{
      if (tier === "核心必读") return "badge-core";
      if (tier === "背景参考") return "badge-bg";
      if (tier === "备选") return "badge-alt";
      return "badge-exc";
    }}

    function renderKPIs() {{
      const p = DATA.prisma;
      const items = [
        {{ label: "多库原始命中", val: p.identified_total || 0, sub: "去重剔除 " + (p.duplicates_removed || 0), color: "var(--chart-1, #3b82f6)" }},
        {{ label: "纳入总计", val: DATA.included.length, sub: "含滚雪球 +" + (p.forward_snowball_added || 0), color: "var(--chart-2, #10b981)" }},
        {{ label: "★ 核心必读", val: tierCounts["核心必读"], sub: "最高优先精读", color: "#dc2626" }},
        {{ label: "背景参考", val: tierCounts["背景参考"], sub: "机制/方法锚点", color: "#2563eb" }},
        {{ label: "备选储备", val: tierCounts["备选"], sub: "扩展与交叉对照", color: "#d97706" }},
        {{ label: "筛选排除", val: tierCounts["排除"], sub: "PRISMA 留痕", color: "#64748b" }}
      ];
      document.getElementById("kpi-grid").innerHTML = items.map(k => `
        <div class="card-box rounded-xl p-3">
          <div class="text-xs muted">${{k.label}}</div>
          <div class="text-2xl font-bold mt-1 tabular-nums" style="color:${{k.color}}">${{k.val}}</div>
          <div class="text-xs muted mt-0.5">${{k.sub}}</div>
        </div>
      `).join("");
    }}

    function renderPrisma() {{
      const p = DATA.prisma;
      const maxVal = Math.max(p.identified_total || 1, 1);
      const rows = [
        {{ name: "1. 多库检索原始命中", val: p.identified_total || 0, color: "#6366f1" }},
        {{ name: "2. 去重后进入初筛", val: p.records_to_screen || 0, color: "#3b82f6" }},
        {{ name: "3. 主检索初筛纳入", val: p.screened_included || 0, color: "#0ea5e9" }},
        {{ name: "4. Forward 滚雪球新增", val: p.forward_snowball_added || 0, color: "#8b5cf6" }},
        {{ name: "5. 最终纳入总计", val: DATA.included.length, color: "#10b981" }}
      ];
      const eb = p.exclusion_breakdown || {{}};
      const exHtml = Object.entries(eb).filter(([,v]) => v > 0).map(([k, v]) =>
        `<span class="px-2 py-0.5 rounded card-box">${{k}}: ${{v}}</span>`
      ).join(" ");
      document.getElementById("prisma-chart").innerHTML = rows.map(r => `
        <div>
          <div class="flex justify-between mb-1"><span>${{r.name}}</span><span class="font-mono font-semibold">${{r.val}}</span></div>
          <div class="w-full h-2 rounded-full bg-slate-200/60 overflow-hidden">
            <div class="h-full rounded-full" style="width:${{Math.max(4, Math.round(r.val / maxVal * 100))}}%; background:${{r.color}}"></div>
          </div>
        </div>
      `).join("") + `<div class="pt-2 border-t border-[var(--border,#e2e8f0)] flex flex-wrap gap-1.5"><span class="muted">排除原因分布:</span>${{exHtml}}</div>`;
    }}

    function renderRoutes() {{
      const counts = {{}};
      DATA.included.forEach(p => {{
        (p.paradigm_tags || []).forEach(t => {{
          const tag = t.startsWith("#") ? t : "#" + t;
          counts[tag] = (counts[tag] || 0) + 1;
        }});
      }});
      const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 10);
      const maxC = sorted.length ? sorted[0][1] : 1;
      document.getElementById("route-chart").innerHTML = sorted.map(([tag, c]) => `
        <button onclick="toggleRoute('${{tag}}')" class="w-full text-left group">
          <div class="flex justify-between mb-1">
            <span class="truncate pr-2 group-hover:underline ${{state.route === tag ? 'font-bold text-[var(--primary,#2563eb)]' : ''}}">${{tag}}</span>
            <span class="font-mono">${{c}}</span>
          </div>
          <div class="w-full h-2 rounded-full bg-slate-200/60 overflow-hidden">
            <div class="h-full rounded-full" style="width:${{Math.round(c / maxC * 100)}}%; background:${{state.route === tag ? '#ef4444' : 'var(--chart-1,#3b82f6)'}}"></div>
          </div>
        </button>
      `).join("");

      const sel = document.getElementById("route-select");
      Object.entries(counts).sort((a, b) => b[1] - a[1]).forEach(([tag, c]) => {{
        const opt = document.createElement("option");
        opt.value = tag;
        opt.textContent = `${{tag}} (${{c}})`;
        sel.appendChild(opt);
      }});
    }}

    function renderYearsAndTypes() {{
      const yc = {{}};
      const dc = {{}};
      DATA.included.forEach(p => {{
        if (p.year) yc[p.year] = (yc[p.year] || 0) + 1;
        const dt = p.doc_type || "Journal";
        dc[dt] = (dc[dt] || 0) + 1;
      }});
      const years = Object.keys(yc).sort();
      const maxY = Math.max(...Object.values(yc), 1);
      const w = Math.max(years.length * 44, 240);
      const h = 120;
      const bars = years.map((yr, idx) => {{
        const val = yc[yr];
        const bh = Math.round((val / maxY) * 78);
        const x = idx * 42 + 12;
        const y = 92 - bh;
        return `
          <rect x="${{x}}" y="${{y}}" width="24" height="${{bh}}" rx="4" fill="var(--chart-2, #10b981)"></rect>
          <text x="${{x + 12}}" y="${{y - 5}}" text-anchor="middle" font-size="12" fill="currentColor">${{val}}</text>
          <text x="${{x + 12}}" y="110" text-anchor="middle" font-size="12" fill="var(--muted-foreground, #64748b)">${{yr}}</text>
        `;
      }}).join("");
      document.getElementById("year-chart").innerHTML = `<svg class="w-full h-auto max-w-full" viewBox="0 0 ${{w}} ${{h}}">${{bars}}</svg>`;
      document.getElementById("doctype-pills").innerHTML = Object.entries(dc).map(([k, v]) =>
        `<span class="px-2 py-0.5 rounded-full card-box">${{k}}: <strong>${{v}}</strong></span>`
      ).join("");
    }}

    function toggleRoute(tag) {{
      state.route = (state.route === tag) ? "" : tag;
      document.getElementById("route-select").value = state.route;
      if (state.tab === "excluded") state.tab = "all_included";
      renderAll();
    }}

    function renderTabs() {{
      const tabs = [
        {{ id: "all_included", label: `全部纳入 (${{DATA.included.length}})` }},
        {{ id: "核心必读", label: `★ 核心必读 (${{tierCounts["核心必读"]}})` }},
        {{ id: "背景参考", label: `背景参考 (${{tierCounts["背景参考"]}})` }},
        {{ id: "备选", label: `备选 (${{tierCounts["备选"]}})` }},
        {{ id: "excluded", label: `排除明细 (${{tierCounts["排除"]}})` }}
      ];
      document.getElementById("tier-tabs").innerHTML = tabs.map(t => `
        <button onclick="setTab('${{t.id}}')" class="px-3 py-1.5 rounded-lg font-medium transition ${{state.tab === t.id ? 'bg-blue-600 text-white' : 'card-box hover:opacity-80'}}">${{t.label}}</button>
      `).join("");
    }}

    function setTab(id) {{
      state.tab = id;
      state.expandedKey = null;
      renderAll();
    }}

    function toggleExpand(key) {{
      state.expandedKey = (state.expandedKey === key) ? null : key;
      renderTable();
    }}

    function escapeHtml(s) {{
      return String(s || "").replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
    }}

    function renderTable() {{
      const q = state.query.trim().toLowerCase();
      let list = state.tab === "excluded" ? DATA.excluded : DATA.included;
      if (state.tab !== "all_included" && state.tab !== "excluded") {{
        list = list.filter(p => p.priority_tier === state.tab);
      }}
      if (state.route && state.tab !== "excluded") {{
        list = list.filter(p => (p.paradigm_tags || []).some(t => (t.startsWith("#") ? t : "#" + t) === state.route));
      }}
      if (q) {{
        list = list.filter(p => JSON.stringify(p).toLowerCase().includes(q));
      }}
      document.getElementById("result-count").textContent = `当前显示 ${{list.length}} 条记录` + (state.route ? ` · 路线过滤: ${{state.route}}` : "");

      const tbody = document.getElementById("paper-tbody");
      tbody.innerHTML = list.map(p => {{
        const isExc = state.tab === "excluded";
        const tagsHtml = isExc
          ? `<span class="text-xs muted break-words">${{escapeHtml(p.exclusion_reason)}}</span>`
          : (p.paradigm_tags || []).map(t => `<span class="inline-block px-2 py-0.5 rounded card-box mr-1.5 mb-1 text-[11px] break-all">${{escapeHtml(t)}}</span>`).join("");
        const expanded = state.expandedKey === p.citekey && !isExc;
        const ext = p.extraction || {{}};
        const detailRow = expanded ? `
          <div class="mt-2.5 p-3 rounded-lg bg-slate-500/5 border border-[var(--border,#e2e8f0)]">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs leading-relaxed">
              <div class="break-words"><strong>1. 研究问题：</strong>${{escapeHtml(ext.research_question || "—")}}</div>
              <div class="break-words"><strong>2. 数据集或样本：</strong>${{escapeHtml(ext.dataset_sample || "—")}}</div>
              <div class="break-words"><strong>3. 核心方法：</strong>${{escapeHtml(ext.core_method || "—")}}</div>
              <div class="break-words"><strong>4. 关键结论与量化指标：</strong>${{escapeHtml(ext.key_findings || "—")}}</div>
              <div class="break-words"><strong>5. 局限性：</strong>${{escapeHtml(ext.limitations || "—")}}</div>
              <div class="break-words"><strong>6. 与我课题的关联点：</strong>${{escapeHtml(ext.relevance || "—")}}</div>
            </div>
            <div class="mt-2 pt-2 border-t border-[var(--border,#e2e8f0)] flex flex-wrap gap-3 text-xs muted">
              <span>CiteKey: <code>${{escapeHtml(p.citekey)}}</code></span>
              <span>来源库: ${{escapeHtml((p.source_dbs || []).join(", "))}}</span>
              ${{p.doi ? `<span class="break-all">DOI: ${{escapeHtml(p.doi)}}</span>` : ""}}
              ${{p.url ? `<a href="${{escapeHtml(p.url)}}" target="_blank" class="text-blue-600 underline">原文链接 ↗</a>` : ""}}
            </div>
          </div>` : "";

        const actionBtn = isExc
          ? (p.url ? `<a href="${{escapeHtml(p.url)}}" target="_blank" class="text-xs text-blue-600 underline whitespace-nowrap">查看 ↗</a>` : `<span class="text-xs muted">—</span>`)
          : `<button onclick="toggleExpand('${{escapeHtml(p.citekey)}}')" class="text-xs px-2.5 py-1 rounded-md card-box font-medium hover:bg-slate-100 whitespace-nowrap shrink-0">${{expanded ? "收起 ▲" : "6维精读 ▼"}}</button>`;

        return `
          <div class="py-3 px-1 hover:bg-slate-500/5 transition-colors">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0 flex-1 space-y-1.5">
                <div class="flex flex-wrap items-center gap-2 text-xs">
                  <span class="px-2 py-0.5 rounded-full font-medium shrink-0 ${{badgeClass(p.priority_tier)}}">${{p.priority_tier === "核心必读" ? "★ 核心必读" : p.priority_tier}}</span>
                  <span class="font-mono font-semibold shrink-0">${{escapeHtml(p.year)}}</span>
                  <span class="muted break-words">${{escapeHtml(p.venue)}} · ${{escapeHtml(p.doc_type)}}${{p.venue_tier && p.venue_tier !== "Other" ? " · " + escapeHtml(p.venue_tier) : ""}}</span>
                </div>
                <div class="text-xs sm:text-sm font-semibold leading-snug break-words">${{escapeHtml(p.title)}}</div>
                <div class="flex flex-wrap items-center pt-0.5">${{tagsHtml}}</div>
              </div>
              <div class="shrink-0 pt-0.5">${{actionBtn}}</div>
            </div>
            ${{detailRow}}
          </div>
        `;
      }}).join("");
    }}

    function renderAll() {{
      renderTabs();
      renderTable();
    }}

    document.getElementById("route-select").addEventListener("change", e => {{
      state.route = e.target.value;
      renderAll();
    }});
    document.getElementById("search-input").addEventListener("input", e => {{
      state.query = e.target.value;
      renderTable();
    }});

    renderKPIs();
    renderPrisma();
    renderRoutes();
    renderYearsAndTypes();
    renderAll();
  </script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Build interactive HTML visualization for sys-search.")
    ap.add_argument("--run-dir", required=True, help="Path to sys-search run directory")
    ap.add_argument("--topic", default="", help="Research topic title")
    ap.add_argument("--output", default="", help="Optional custom output HTML path")
    args = ap.parse_args()

    run_dir = Path(args.run_dir)
    raw_dir = run_dir / "raw"
    prisma = json.loads((raw_dir / "prisma_counts.json").read_text(encoding="utf-8-sig"))
    included = json.loads((raw_dir / "included_papers.json").read_text(encoding="utf-8-sig"))
    excluded_path = raw_dir / "excluded_papers.json"
    excluded = json.loads(excluded_path.read_text(encoding="utf-8-sig")) if excluded_path.exists() else []

    out_path = Path(args.output) if args.output else (run_dir / "visual_dashboard.html")
    out_path.write_text(build_html(args.topic, prisma, included, excluded), encoding="utf-8")
    print(f"[build_dashboard] wrote interactive dashboard -> {out_path}")


if __name__ == "__main__":
    main()
