#!/usr/bin/env python3
"""Standalone, zero-dependency MCP Server (JSON-RPC 2.0 over stdio) for sys-search.

Compatible with Antigravity, OpenAI Codex CLI, Tencent WorkBuddy, and DeepSeek Harness.
Exposes literature retrieval (PubMed, Europe PMC, arXiv), PRISMA deduplication,
forward snowballing, OA PDF/full-text fetching, BibTeX/RIS/Obsidian/Dashboard export,
and Unified Workbench run management.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent
SKILL_SCRIPTS = REPO_ROOT / ".agents" / "skills" / "sys-search" / "scripts"
RUNS_ROOT = REPO_ROOT / "sys-search-runs"
USER_AGENT = "sys-search-mcp/1.0 (+https://github.com/east18047-zmjjkk/sys-search)"

_LAST_CALL: dict[str, float] = {}


def _throttle(key: str, min_interval: float) -> None:
    now = time.monotonic()
    elapsed = now - _LAST_CALL.get(key, 0.0)
    if elapsed < min_interval:
        time.sleep(min_interval - elapsed)
    _LAST_CALL[key] = time.monotonic()


def _http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _slugify(text: str, max_len: int = 42) -> str:
    ascii_only = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    if not ascii_only:
        ascii_only = f"topic-{int(time.time())}"
    return ascii_only[:max_len].strip("-")


def _resolve_run_dir(run_dir: str) -> Path:
    p = Path(run_dir)
    if not p.is_absolute():
        p = REPO_ROOT / p
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------------------
# Tool Implementations (Single Source of Truth for MCP & DeepSeek Harness)
# ---------------------------------------------------------------------------


def tool_init_run_workspace(topic: str, slug: str = "") -> dict[str, Any]:
    """Create a dated sys-search run workspace under sys-search-runs/."""
    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    date_str = dt.date.today().isoformat()
    clean_slug = _slugify(slug or topic)
    run_dir = RUNS_ROOT / f"{date_str}_{clean_slug}"
    for sub in ("raw", "raw/norm", "raw/fulltexts", "pdfs", "cards"):
        (run_dir / sub).mkdir(parents=True, exist_ok=True)
    meta_file = run_dir / "raw" / "run_meta.json"
    meta_file.write_text(
        json.dumps({"topic": topic, "slug": clean_slug, "created_at": dt.datetime.now().isoformat()}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"run_dir": str(run_dir), "topic": topic, "slug": clean_slug}


def tool_search_pubmed(query: str, max_results: int = 60, run_dir: str = "") -> dict[str, Any]:
    """Search PubMed via NCBI E-utilities and optionally save normalized JSON to raw/norm/pubmed.json."""
    api_key = os.environ.get("NCBI_API_KEY", "").strip()
    min_gap = 0.12 if api_key else 0.38
    max_results = max(1, min(int(max_results), 200))

    _throttle("pubmed", min_gap)
    params = {"db": "pubmed", "term": query, "retmax": str(max_results), "retmode": "json"}
    if api_key:
        params["api_key"] = api_key
    esearch_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{urllib.parse.urlencode(params)}"
    esearch_data = json.loads(_http_get(esearch_url).decode("utf-8"))
    id_list = esearch_data.get("esearchresult", {}).get("idlist", [])
    total_count = int(esearch_data.get("esearchresult", {}).get("count", 0))

    records: list[dict[str, Any]] = []
    if id_list:
        for i in range(0, len(id_list), 100):
            batch = id_list[i : i + 100]
            _throttle("pubmed", min_gap)
            fparams = {"db": "pubmed", "id": ",".join(batch), "retmode": "xml"}
            if api_key:
                fparams["api_key"] = api_key
            efetch_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?{urllib.parse.urlencode(fparams)}"
            xml_bytes = _http_get(efetch_url, timeout=45)
            root = ET.fromstring(xml_bytes)
            for art in root.findall(".//PubmedArticle"):
                pmid = (art.findtext(".//MedlineCitation/PMID") or "").strip()
                title = "".join(art.find(".//ArticleTitle").itertext()).strip() if art.find(".//ArticleTitle") is not None else ""
                abs_parts = ["".join(el.itertext()).strip() for el in art.findall(".//Abstract/AbstractText")]
                abstract = " ".join(p for p in abs_parts if p)
                journal = (art.findtext(".//Journal/Title") or art.findtext(".//MedlineJournalInfo/MedlineTA") or "").strip()
                yr_txt = (art.findtext(".//JournalIssue/PubDate/Year") or art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")
                yr_m = re.search(r"(20\d{2}|19\d{2})", yr_txt)
                year = int(yr_m.group(1)) if yr_m else dt.date.today().year
                authors = []
                for au in art.findall(".//AuthorList/Author"):
                    ln = (au.findtext("LastName") or "").strip()
                    ini = (au.findtext("Initials") or "").strip()
                    if ln:
                        authors.append(f"{ln} {ini}".strip())
                doi = ""
                pmcid = ""
                for aid in art.findall(".//PubmedData/ArticleIdList/ArticleId"):
                    tp = aid.attrib.get("IdType", "")
                    if tp == "doi" and not doi:
                        doi = (aid.text or "").strip()
                    elif tp == "pmc" and not pmcid:
                        pmcid = (aid.text or "").strip()
                lang = (art.findtext(".//Language") or "eng").strip().lower()
                records.append({
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "venue": journal,
                    "source_db": "PubMed",
                    "doc_type": "Journal",
                    "doi": doi,
                    "pmid": pmid,
                    "pmcid": pmcid,
                    "arxiv_id": "",
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
                    "pdf_url": f"https://europepmc.org/articles/{pmcid}?pdf=render" if pmcid else "",
                    "abstract": abstract,
                    "language": "en" if lang in ("eng", "en", "") else lang,
                    "cited_by_count": 0,
                })

    saved_path = ""
    if run_dir:
        rd = _resolve_run_dir(run_dir)
        norm_dir = rd / "raw" / "norm"
        norm_dir.mkdir(parents=True, exist_ok=True)
        out_file = norm_dir / "pubmed.json"
        existing = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else []
        out_file.write_text(json.dumps(existing + records, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_path = str(out_file)

    return {
        "source": "PubMed",
        "total_matching_hits": total_count,
        "fetched_count": len(records),
        "saved_to": saved_path,
        "sample_titles": [r["title"] for r in records[:5]],
    }


def tool_search_europepmc(query: str, max_results: int = 60, include_preprints: bool = False, run_dir: str = "") -> dict[str, Any]:
    """Search Europe PMC OA articles or preprints (SRC:PPR) and save normalized records."""
    _throttle("europepmc", 1.05)
    max_results = max(1, min(int(max_results), 200))
    full_q = f"({query}) AND SRC:PPR AND OPEN_ACCESS:y" if include_preprints else f"({query}) AND OPEN_ACCESS:y"
    params = {
        "query": full_q,
        "resultType": "core",
        "pageSize": str(max_results),
        "format": "json",
    }
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{urllib.parse.urlencode(params)}"
    data = json.loads(_http_get(url, timeout=45).decode("utf-8"))
    hit_count = int(data.get("hitCount") or 0)
    results = data.get("resultList", {}).get("result", [])

    records: list[dict[str, Any]] = []
    source_label = "bioRxiv/medRxiv" if include_preprints else "EuropePMC"
    for r in results:
        src = str(r.get("source") or "").upper()
        pub_type = str(r.get("pubType") or "").lower()
        doc_type = "Preprint" if (src == "PPR" or "preprint" in pub_type) else ("Review" if "review" in pub_type else "Journal")
        pmcid = str(r.get("pmcid") or "").strip()
        doi = str(r.get("doi") or "").strip()
        pmid = str(r.get("pmid") or "").strip()
        au_str = r.get("authorString") or ""
        authors = [a.strip() for a in au_str.split(",") if a.strip()] if au_str else []
        venue = r.get("journalTitle") or ("medRxiv/bioRxiv" if doc_type == "Preprint" else "")
        yr = int(r.get("pubYear")) if str(r.get("pubYear") or "").isdigit() else dt.date.today().year
        records.append({
            "title": r.get("title") or "",
            "authors": authors,
            "year": yr,
            "venue": venue,
            "source_db": source_label,
            "doc_type": doc_type,
            "doi": doi,
            "pmid": pmid,
            "pmcid": pmcid,
            "arxiv_id": "",
            "url": f"https://europepmc.org/article/{src}/{r.get('id')}" if r.get("id") else (f"https://doi.org/{doi}" if doi else ""),
            "pdf_url": f"https://europepmc.org/articles/{pmcid}?pdf=render" if pmcid else "",
            "abstract": r.get("abstractText") or "",
            "language": r.get("language") or "en",
            "cited_by_count": int(r.get("citedByCount") or 0),
        })

    saved_path = ""
    if run_dir:
        rd = _resolve_run_dir(run_dir)
        norm_dir = rd / "raw" / "norm"
        norm_dir.mkdir(parents=True, exist_ok=True)
        fname = "preprints.json" if include_preprints else "europepmc.json"
        out_file = norm_dir / fname
        existing = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else []
        out_file.write_text(json.dumps(existing + records, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_path = str(out_file)

    return {
        "source": source_label,
        "total_matching_hits": hit_count,
        "fetched_count": len(records),
        "saved_to": saved_path,
        "sample_titles": [r["title"] for r in records[:5]],
    }


def tool_search_arxiv(query: str, max_results: int = 30, run_dir: str = "") -> dict[str, Any]:
    """Search arXiv preprints and optionally save normalized records to raw/norm/arxiv.json."""
    _throttle("arxiv", 3.1)
    max_results = max(1, min(int(max_results), 100))
    params = {"search_query": query, "start": "0", "max_results": str(max_results), "sortBy": "relevance", "sortOrder": "descending"}
    url = f"https://export.arxiv.org/api/query?{urllib.parse.urlencode(params)}"
    xml_bytes = _http_get(url, timeout=45)
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(xml_bytes)

    records: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        id_url = (entry.findtext("atom:id", "", ns) or "").strip()
        aid = id_url.split("/abs/")[-1] if "/abs/" in id_url else id_url.split("/")[-1]
        title = re.sub(r"\s+", " ", (entry.findtext("atom:title", "", ns) or "")).strip()
        summary = re.sub(r"\s+", " ", (entry.findtext("atom:summary", "", ns) or "")).strip()
        published = (entry.findtext("atom:published", "", ns) or "")[:4]
        year = int(published) if published.isdigit() else dt.date.today().year
        authors = [(au.findtext("atom:name", "", ns) or "").strip() for au in entry.findall("atom:author", ns)]
        prim = entry.find("arxiv:primary_category", ns)
        cat = prim.attrib.get("term", "cs.LG") if prim is not None else "cs.LG"
        doi = (entry.findtext("arxiv:doi", "", ns) or "").strip()
        jref = (entry.findtext("arxiv:journal_ref", "", ns) or "").strip()
        pdf_url = id_url.replace("/abs/", "/pdf/") if "/abs/" in id_url else ""
        records.append({
            "title": title,
            "authors": [a for a in authors if a],
            "year": year,
            "venue": jref or f"arXiv ({cat})",
            "source_db": "arXiv",
            "doc_type": "Preprint",
            "doi": doi,
            "pmid": "",
            "pmcid": "",
            "arxiv_id": aid,
            "url": id_url,
            "pdf_url": pdf_url,
            "abstract": summary,
            "language": "en",
            "cited_by_count": 0,
        })

    saved_path = ""
    if run_dir:
        rd = _resolve_run_dir(run_dir)
        norm_dir = rd / "raw" / "norm"
        norm_dir.mkdir(parents=True, exist_ok=True)
        out_file = norm_dir / "arxiv.json"
        existing = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else []
        out_file.write_text(json.dumps(existing + records, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_path = str(out_file)

    return {
        "source": "arXiv",
        "fetched_count": len(records),
        "saved_to": saved_path,
        "sample_titles": [r["title"] for r in records[:5]],
    }


def _run_py(script_name: str, args: list[str]) -> dict[str, Any]:
    cmd = [sys.executable, str(SKILL_SCRIPTS / script_name), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"returncode": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def tool_run_dedup_merge(run_dir: str, years: int = 6) -> dict[str, Any]:
    """Run deterministic deduplication, 6-year/English filtering, and venue-tier tagging."""
    rd = _resolve_run_dir(run_dir)
    in_dir = rd / "raw" / "norm"
    if not in_dir.exists() or not any(in_dir.glob("*.json")):
        in_dir = rd / "raw"
    res = _run_py("dedup_merge.py", ["--input-dir", str(in_dir), "--output-dir", str(rd / "raw"), "--years", str(years)])
    prisma_path = rd / "raw" / "prisma_counts.json"
    prisma = json.loads(prisma_path.read_text(encoding="utf-8")) if prisma_path.exists() else {}
    return {**res, "prisma_counts": prisma}


def tool_run_forward_snowball_epmc(run_dir: str, max_core: int = 12, years: int = 6) -> dict[str, Any]:
    """Fetch forward citations & PMCID OA full-text plain files via Europe PMC for core papers."""
    rd = _resolve_run_dir(run_dir)
    inc_path = rd / "raw" / "included_papers.json"
    if not inc_path.exists():
        return {"error": "raw/included_papers.json not found. Complete Stage 4 screening first."}
    inc = json.loads(inc_path.read_text(encoding="utf-8"))
    seen_path = rd / "raw" / "screened_candidates.json"
    seen = json.loads(seen_path.read_text(encoding="utf-8")) if seen_path.exists() else inc
    seen_dois = {(r.get("doi") or "").strip().lower() for r in seen if r.get("doi")}
    seen_pmids = {str(r.get("pmid") or "").strip() for r in seen if r.get("pmid")}
    seen_titles = {(r.get("title") or "").strip().lower() for r in seen if r.get("title")}

    min_yr = dt.date.today().year - int(years)
    core = [r for r in inc if r.get("priority_tier") == "核心必读" or r.get("core_must_read")][: int(max_core)]
    ft_dir = rd / "raw" / "fulltexts"
    ft_dir.mkdir(parents=True, exist_ok=True)
    forward_cands: list[dict[str, Any]] = []
    ft_saved = 0

    for r in core:
        pmid = str(r.get("pmid") or "").strip()
        pmcid = str(r.get("pmcid") or "").strip()
        if pmcid and not (ft_dir / f"{pmcid}.txt").exists():
            try:
                _throttle("europepmc", 1.05)
                xml_bytes = _http_get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", timeout=30)
                txt = re.sub(r"<[^>]+>", " ", xml_bytes.decode("utf-8", errors="replace"))
                txt = re.sub(r"\s+", " ", txt)
                (ft_dir / f"{pmcid}.txt").write_text(txt, encoding="utf-8")
                ft_saved += 1
            except Exception:
                pass
        if pmid:
            try:
                _throttle("europepmc", 1.05)
                url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/MED/{pmid}/citations?page=1&pageSize=25&format=json"
                cdata = json.loads(_http_get(url, timeout=30).decode("utf-8"))
                for c in cdata.get("citationList", {}).get("citation", []):
                    yr = int(c.get("pubYear") or 0)
                    c_doi = (c.get("doi") or "").strip().lower()
                    c_pmid = str(c.get("id") or "").strip()
                    c_title = (c.get("title") or "").strip()
                    if yr < min_yr or (c_doi and c_doi in seen_dois) or (c_pmid and c_pmid in seen_pmids) or (c_title.lower() in seen_titles):
                        continue
                    seen_titles.add(c_title.lower())
                    forward_cands.append({
                        "title": c_title,
                        "authors": [a.strip() for a in (c.get("authorString") or "").split(",") if a.strip()],
                        "year": yr or dt.date.today().year,
                        "venue": c.get("journalAbbreviation") or "Journal",
                        "source_db": "Forward-Snowball (EuropePMC)",
                        "doc_type": "Journal",
                        "doi": c_doi,
                        "pmid": c_pmid,
                        "citing_anchor": r.get("citekey", ""),
                    })
            except Exception:
                pass

    out_path = rd / "raw" / "forward_candidates.json"
    out_path.write_text(json.dumps(forward_cands, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"core_checked": len(core), "new_forward_candidates": len(forward_cands), "fulltexts_saved": ft_saved, "output": str(out_path)}


def tool_fetch_oa_pdfs(run_dir: str) -> dict[str, Any]:
    """Download Open Access PDFs for included papers."""
    rd = _resolve_run_dir(run_dir)
    return _run_py(
        "fetch_oa_pdfs.py",
        ["--input", str(rd / "raw" / "included_papers.json"), "--pdf-dir", str(rd / "pdfs"), "--report", str(rd / "raw" / "pdf_download_report.json")],
    )


def tool_export_and_build_dashboard(run_dir: str, topic: str) -> dict[str, Any]:
    """Export BibTeX, RIS, CSV, Obsidian cards and build interactive light-theme visual_dashboard.html."""
    rd = _resolve_run_dir(run_dir)
    r1 = _run_py("export_outputs.py", ["--input", str(rd / "raw" / "included_papers.json"), "--output-dir", str(rd), "--topic", topic])
    r2 = _run_py("build_dashboard.py", ["--run-dir", str(rd), "--topic", topic])
    return {"export_outputs": r1, "build_dashboard": r2, "dashboard_path": str(rd / "visual_dashboard.html")}


def tool_list_runs() -> dict[str, Any]:
    """List all sys-search runs available in the shared sys-search-runs/ store."""
    if not RUNS_ROOT.exists():
        return {"runs": []}
    runs = []
    for d in sorted(RUNS_ROOT.iterdir(), reverse=True):
        if not d.is_dir():
            continue
        prisma_file = d / "raw" / "prisma_counts.json"
        prisma = json.loads(prisma_file.read_text(encoding="utf-8")) if prisma_file.exists() else {}
        runs.append({
            "id": d.name,
            "path": str(d),
            "has_dashboard": (d / "visual_dashboard.html").exists(),
            "has_protocols": (d / "protocols.md").exists(),
            "has_protocols_dashboard": (d / "protocols_dashboard.html").exists(),
            "has_synthesis": (d / "synthesis_report.md").exists(),
            "prisma": prisma,
        })
    return {"runs": runs}


TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "init_run_workspace",
        "description": "Initialize a sys-search run folder under sys-search-runs/<date>_<slug>/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Research topic in Chinese or English"},
                "slug": {"type": "string", "description": "Optional short ASCII slug"},
            },
            "required": ["topic"],
        },
        "handler": tool_init_run_workspace,
    },
    {
        "name": "search_pubmed",
        "description": "Search PubMed via NCBI E-utilities, fetch metadata/abstracts, and save normalized JSON.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer", "default": 60},
                "run_dir": {"type": "string", "description": "Target run directory path"},
            },
            "required": ["query"],
        },
        "handler": tool_search_pubmed,
    },
    {
        "name": "search_europepmc",
        "description": "Search Europe PMC Open Access journals or preprints (include_preprints=true).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer", "default": 60},
                "include_preprints": {"type": "boolean", "default": False},
                "run_dir": {"type": "string"},
            },
            "required": ["query"],
        },
        "handler": tool_search_europepmc,
    },
    {
        "name": "search_arxiv",
        "description": "Search arXiv preprints (cs.CV, cs.LG, cs.CL, q-bio) and save normalized JSON.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer", "default": 30},
                "run_dir": {"type": "string"},
            },
            "required": ["query"],
        },
        "handler": tool_search_arxiv,
    },
    {
        "name": "run_dedup_merge",
        "description": "Run deterministic cross-database deduplication, 6-year English filter, and venue tiering.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_dir": {"type": "string"},
                "years": {"type": "integer", "default": 6},
            },
            "required": ["run_dir"],
        },
        "handler": tool_run_dedup_merge,
    },
    {
        "name": "run_forward_snowball_epmc",
        "description": "Run forward citation tracking and OA XML fulltext retrieval via Europe PMC for core papers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_dir": {"type": "string"},
                "max_core": {"type": "integer", "default": 12},
                "years": {"type": "integer", "default": 6},
            },
            "required": ["run_dir"],
        },
        "handler": tool_run_forward_snowball_epmc,
    },
    {
        "name": "fetch_oa_pdfs",
        "description": "Download Open Access PDFs for included papers and verify %PDF headers.",
        "inputSchema": {
            "type": "object",
            "properties": {"run_dir": {"type": "string"}},
            "required": ["run_dir"],
        },
        "handler": tool_fetch_oa_pdfs,
    },
    {
        "name": "export_and_build_dashboard",
        "description": "Export BibTeX, RIS, CSV, Obsidian cards, and build interactive light-theme visual_dashboard.html.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_dir": {"type": "string"},
                "topic": {"type": "string"},
            },
            "required": ["run_dir", "topic"],
        },
        "handler": tool_export_and_build_dashboard,
    },
    {
        "name": "list_runs",
        "description": "List all systematic search runs stored in sys-search-runs/ with PRISMA and deliverable statuses.",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": tool_list_runs,
    },
]

HANDLERS = {t["name"]: t["handler"] for t in TOOLS_SPEC}


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    if name not in HANDLERS:
        raise ValueError(f"Unknown tool: {name}")
    return HANDLERS[name](**(arguments or {}))


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 stdio Loop (MCP 2024-11-05)
# ---------------------------------------------------------------------------


def _send(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params") or {}

        if method == "notifications/initialized" or req_id is None:
            continue

        if method == "initialize":
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "sys-search-mcp", "version": "1.0.0"},
                },
            })
        elif method == "ping":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
        elif method == "tools/list":
            _send({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [{"name": t["name"], "description": t["description"], "inputSchema": t["inputSchema"]} for t in TOOLS_SPEC]
                },
            })
        elif method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments") or {}
            try:
                res = call_tool(name, args)
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}], "isError": False},
                })
            except Exception as exc:
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": f"Tool error: {exc}"}], "isError": True},
                })
        else:
            _send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}})


if __name__ == "__main__":
    main()
