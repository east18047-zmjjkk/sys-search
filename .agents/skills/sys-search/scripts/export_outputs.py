#!/usr/bin/env python3
"""Export confirmed included papers to BibTeX, RIS, extraction_matrix.csv,
and Obsidian/Notion style Markdown literature cards."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any


def authors_list(authors: Any) -> list[str]:
    if isinstance(authors, list):
        return [str(a).strip() for a in authors if str(a).strip()]
    if isinstance(authors, str) and authors.strip():
        return [a.strip() for a in re.split(r";|\band\b", authors) if a.strip()]
    return []


def bib_escape(text: str) -> str:
    return text.replace("{", "\\{").replace("}", "\\}").replace("\n", " ").strip()


def resolve_priority_tier(paper: dict[str, Any]) -> str:
    tier = str(paper.get("priority_tier") or "").strip()
    if tier in {"核心必读", "背景参考", "备选", "排除"}:
        return tier
    if paper.get("screening_status") == "excluded":
        return "排除"
    if paper.get("core_must_read"):
        return "核心必读"
    return "背景参考"


def format_bibtex(paper: dict[str, Any]) -> str:
    key = paper.get("citekey") or "UnknownND"
    doc_type = str(paper.get("doc_type") or "Journal")
    entry_type = "inproceedings" if doc_type == "Conference" else ("misc" if doc_type == "Preprint" else "article")
    auth_str = " and ".join(authors_list(paper.get("authors")))
    venue = bib_escape(str(paper.get("venue") or ""))
    title = bib_escape(str(paper.get("title") or ""))
    year = str(paper.get("year") or "")
    doi = str(paper.get("doi") or "")
    url = str(paper.get("url") or "")
    tier = resolve_priority_tier(paper)
    tags_list = [f"#{tier}"] + [t for t in (paper.get("paradigm_tags") or []) if t.lstrip("#") != tier]
    tags = ", ".join(tags_list)

    lines = [f"@{entry_type}{{{key},"]
    lines.append(f"  title = {{{{{title}}}}},")
    if auth_str:
        lines.append(f"  author = {{{bib_escape(auth_str)}}},")
    if year:
        lines.append(f"  year = {{{year}}},")
    if entry_type == "inproceedings" and venue:
        lines.append(f"  booktitle = {{{venue}}},")
    elif entry_type == "article" and venue:
        lines.append(f"  journal = {{{venue}}},")
    elif venue:
        lines.append(f"  howpublished = {{{venue}}},")
    if doi:
        lines.append(f"  doi = {{{doi}}},")
    if url:
        lines.append(f"  url = {{{url}}},")
    if tags:
        lines.append(f"  keywords = {{{bib_escape(tags)}}},")
    lines.append("}")
    return "\n".join(lines)


def format_ris(paper: dict[str, Any]) -> str:
    doc_type = str(paper.get("doc_type") or "Journal")
    ty = "CONF" if doc_type == "Conference" else ("UNPB" if doc_type == "Preprint" else "JOUR")
    lines = [f"TY  - {ty}"]
    if paper.get("title"):
        lines.append(f"TI  - {paper['title']}")
    for a in authors_list(paper.get("authors")):
        lines.append(f"AU  - {a}")
    if paper.get("year"):
        lines.append(f"PY  - {paper['year']}")
    if paper.get("venue"):
        lines.append(f"JO  - {paper['venue']}")
    if paper.get("doi"):
        lines.append(f"DO  - {paper['doi']}")
    if paper.get("url"):
        lines.append(f"UR  - {paper['url']}")
    lines.append(f"KW  - {resolve_priority_tier(paper)}")
    for tag in paper.get("paradigm_tags") or []:
        lines.append(f"KW  - {tag.lstrip('#')}")
    if paper.get("abstract"):
        lines.append(f"AB  - {str(paper['abstract']).replace(chr(10), ' ')}")
    lines.append("ER  - ")
    return "\n".join(lines)


def format_obsidian_card(paper: dict[str, Any], topic: str) -> str:
    citekey = paper.get("citekey") or "UnknownND"
    title = str(paper.get("title") or "").replace('"', '\\"')
    authors = "; ".join(authors_list(paper.get("authors")))
    year = paper.get("year") or ""
    venue = str(paper.get("venue") or "").replace('"', '\\"')
    venue_tier = paper.get("venue_tier") or "Other"
    doc_type = paper.get("doc_type") or "Journal"
    source_db = ", ".join(paper.get("source_dbs") or [str(paper.get("source_db") or "")])
    doi = paper.get("doi") or ""
    url = paper.get("url") or ""
    pdf_local = paper.get("pdf_local") or ""
    is_core = bool(paper.get("core_must_read"))
    priority_tier = resolve_priority_tier(paper)
    tags = [t.lstrip("#") for t in (paper.get("paradigm_tags") or []) if t]
    if priority_tier not in tags:
        tags.insert(0, priority_tier)
    tags_yaml = "\n".join(f"  - {t}" for t in tags) if tags else "  - uncategorized"
    tags_inline = " ".join(f"#{t}" for t in tags) if tags else "#uncategorized"
    badge_map = {"核心必读": "★ 核心必读 · ", "背景参考": "【背景参考】", "备选": "【备选】", "排除": "【排除】"}
    priority_badge = badge_map.get(priority_tier, "")
    pdf_link_md = f"| [本地 PDF](../{pdf_local})" if pdf_local else ""

    ext = paper.get("extraction") or {}
    rq = ext.get("research_question") or "（待补充）"
    ds = ext.get("dataset_sample") or "（待补充）"
    cm = ext.get("core_method") or "（待补充）"
    kf = ext.get("key_findings") or "（待补充）"
    lm = ext.get("limitations") or "（待补充）"
    rl = ext.get("relevance") or "（待补充）"

    authors_esc = authors.replace('"', '\\"')
    topic_esc = topic.replace('"', '\\"')

    return f"""---
citekey: "{citekey}"
title: "{title}"
authors: "{authors_esc}"
year: {year}
venue: "{venue}"
venue_tier: "{venue_tier}"
doc_type: "{doc_type}"
source_db: "{source_db}"
doi: "{doi}"
url: "{url}"
pdf_local: "{pdf_local}"
priority_tier: "{priority_tier}"
core_must_read: {str(is_core).lower()}
topic: "{topic_esc}"
tags:
{tags_yaml}
---

# {priority_badge}{paper.get("title") or ""}

> **元信息**：{authors} ({year}) · *{paper.get("venue") or "N/A"}* (`{venue_tier}` / `{doc_type}`)
> **链接**：[原文/DOI]({url}) {pdf_link_md}

## 六维精读提取

1. **研究问题**：{rq}
2. **数据集或样本**：{ds}
3. **核心方法**：{cm}
4. **关键结论与量化指标**：{kf}
5. **局限性**：{lm}
6. **与我课题的关联点**：{rl}

## 技术路线与关联笔记

- **流派标签**：{tags_inline}
- **所属检索批次**：[[synthesis_report]] · [[search_log]]
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Export BibTeX, RIS, CSV matrix, and Obsidian cards.")
    ap.add_argument("--input", required=True, help="Path to included_papers.json")
    ap.add_argument("--output-dir", required=True, help="Run output directory")
    ap.add_argument("--topic", default="", help="Research topic label")
    args = ap.parse_args()

    papers = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    out_dir = Path(args.output_dir)
    cards_dir = out_dir / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)

    bib_entries = [format_bibtex(p) for p in papers]
    (out_dir / "references.bib").write_text("\n\n".join(bib_entries) + "\n", encoding="utf-8")

    ris_entries = [format_ris(p) for p in papers]
    (out_dir / "references.ris").write_text("\n\n".join(ris_entries) + "\n", encoding="utf-8")

    for p in papers:
        key = re.sub(r"[^A-Za-z0-9_-]", "_", str(p.get("citekey") or "UnknownND"))
        (cards_dir / f"{key}.md").write_text(format_obsidian_card(p, args.topic), encoding="utf-8")

    csv_fields = [
        "citekey", "priority_tier", "core_must_read", "year", "venue", "venue_tier", "doc_type",
        "paradigm_tags", "title", "research_question", "dataset_sample",
        "core_method", "key_findings", "limitations", "relevance", "doi", "pdf_local",
    ]
    with (out_dir / "extraction_matrix.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for p in papers:
            ext = p.get("extraction") or {}
            tier = resolve_priority_tier(p)
            w.writerow({
                "citekey": p.get("citekey", ""),
                "priority_tier": tier,
                "core_must_read": "★ 核心必读" if p.get("core_must_read") or tier == "核心必读" else "",
                "year": p.get("year", ""),
                "venue": p.get("venue", ""),
                "venue_tier": p.get("venue_tier", ""),
                "doc_type": p.get("doc_type", ""),
                "paradigm_tags": ", ".join(p.get("paradigm_tags") or []),
                "title": p.get("title", ""),
                "research_question": ext.get("research_question", ""),
                "dataset_sample": ext.get("dataset_sample", ""),
                "core_method": ext.get("core_method", ""),
                "key_findings": ext.get("key_findings", ""),
                "limitations": ext.get("limitations", ""),
                "relevance": ext.get("relevance", ""),
                "doi": p.get("doi", ""),
                "pdf_local": p.get("pdf_local", ""),
            })

    print(
        f"[export_outputs] exported {len(papers)} papers -> "
        f"references.bib, references.ris, extraction_matrix.csv, cards/*.md"
    )


if __name__ == "__main__":
    main()
