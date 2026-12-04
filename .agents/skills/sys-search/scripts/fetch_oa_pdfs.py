#!/usr/bin/env python3
"""Download Open Access full-text PDFs for confirmed included papers."""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "sys-search-skill/1.0 (mailto:research-assistant@example.org)"


def safe_filename(paper: dict[str, Any]) -> str:
    yr = str(paper.get("year") or "ND")
    authors = paper.get("authors") or []
    first = str(authors[0]) if isinstance(authors, list) and authors else str(authors or "Unknown")
    parts = [p for p in re.split(r"[\s,;]+", first.strip()) if p]
    surname = re.sub(r"[^A-Za-z0-9]", "", parts[-1] if parts else "Unknown") or "Unknown"
    words = re.findall(r"[A-Za-z0-9]+", str(paper.get("title") or "Paper"))[:5]
    short_title = "_".join(words) or "Paper"
    return f"{yr}_{surname}_{short_title}.pdf"


def resolve_pdf_url(paper: dict[str, Any]) -> str:
    if paper.get("pdf_url"):
        return str(paper["pdf_url"]).strip()
    arxiv_id = str(paper.get("arxiv_id") or "").strip()
    if arxiv_id:
        return f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    doi = str(paper.get("doi") or "").strip()
    if doi:
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
        url = f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi, safe='')}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            oa = data.get("best_oa_location") or {}
            if oa.get("pdf_url"):
                return str(oa["pdf_url"]).strip()
        except Exception:
            pass
    return ""


def download_pdf(url: str, dest: Path) -> tuple[bool, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        if not data.startswith(b"%PDF"):
            return False, "Response is not a valid PDF (likely paywall/HTML landing page)"
        dest.write_bytes(data)
        return True, f"Downloaded ({len(data) // 1024} KB)"
    except Exception as exc:
        return False, str(exc)


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch OA PDFs for included papers.")
    ap.add_argument("--input", required=True, help="Path to included_papers.json")
    ap.add_argument("--pdf-dir", required=True, help="Directory to save downloaded PDFs")
    ap.add_argument("--report", required=True, help="Path to write pdf_download_report.json")
    args = ap.parse_args()

    in_path = Path(args.input)
    pdf_dir = Path(args.pdf_dir)
    pdf_dir.mkdir(parents=True, exist_ok=True)

    papers = json.loads(in_path.read_text(encoding="utf-8-sig"))
    report: list[dict[str, Any]] = []
    ok_count = 0

    for paper in papers:
        pdf_url = resolve_pdf_url(paper)
        fname = safe_filename(paper)
        dest = pdf_dir / fname
        if dest.exists() and dest.stat().st_size > 1024:
            paper["pdf_local"] = f"pdfs/{fname}"
            ok_count += 1
            report.append({"citekey": paper.get("citekey"), "status": "cached", "file": f"pdfs/{fname}"})
            continue
        if not pdf_url:
            paper["pdf_local"] = ""
            report.append({"citekey": paper.get("citekey"), "status": "no_oa_pdf", "url": paper.get("url", "")})
            continue

        ok, msg = download_pdf(pdf_url, dest)
        if ok:
            paper["pdf_local"] = f"pdfs/{fname}"
            paper["pdf_url"] = pdf_url
            ok_count += 1
            report.append({"citekey": paper.get("citekey"), "status": "downloaded", "file": f"pdfs/{fname}", "detail": msg})
        else:
            paper["pdf_local"] = ""
            report.append({"citekey": paper.get("citekey"), "status": "failed", "pdf_url": pdf_url, "detail": msg})
        time.sleep(0.2)

    in_path.write_text(json.dumps(papers, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[fetch_oa_pdfs] total={len(papers)} | downloaded_or_cached={ok_count}")


if __name__ == "__main__":
    main()
