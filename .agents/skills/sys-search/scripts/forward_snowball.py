#!/usr/bin/env python3
"""Forward snowballing (citing-paper discovery) via OpenAlex API for confirmed core papers."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

OPENALEX_BASE = "https://api.openalex.org/works"
USER_AGENT = "sys-search-skill/1.0 (mailto:research-assistant@example.org)"


def normalize_doi(doi: str | None) -> str:
    if not doi:
        return ""
    d = doi.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return re.sub(r"^doi:\s*", "", d).strip()


def normalize_title(title: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(title or "").lower())).strip()


def http_get_json(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def reconstruct_abstract(inv_idx: dict[str, list[int]] | None) -> str:
    if not inv_idx:
        return ""
    words: list[tuple[int, str]] = []
    for word, positions in inv_idx.items():
        for pos in positions:
            words.append((pos, word))
    words.sort(key=lambda x: x[0])
    return " ".join(w for _, w in words)


def resolve_openalex_id(paper: dict[str, Any]) -> str | None:
    doi = normalize_doi(paper.get("doi"))
    if doi:
        url = f"{OPENALEX_BASE}/https://doi.org/{urllib.parse.quote(doi, safe='')}"
        try:
            data = http_get_json(url)
            if data.get("id"):
                return str(data["id"]).split("/")[-1]
        except Exception:
            pass
    title = str(paper.get("title") or "").strip()
    if title:
        q = urllib.parse.urlencode({"search": title, "per-page": 1})
        try:
            data = http_get_json(f"{OPENALEX_BASE}?{q}")
            results = data.get("results") or []
            if results:
                return str(results[0]["id"]).split("/")[-1]
        except Exception:
            pass
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Forward snowballing via OpenAlex API.")
    ap.add_argument("--included", required=True, help="Path to included_papers.json")
    ap.add_argument("--seen", default="", help="Optional path to screened_candidates.json to exclude already-seen papers")
    ap.add_argument("--output", required=True, help="Output path for forward_candidates.json")
    ap.add_argument("--years", type=int, default=6, help="Rolling year window (default: 6)")
    ap.add_argument("--current-year", type=int, default=dt.date.today().year)
    ap.add_argument("--max-per-seed", type=int, default=20, help="Max top-cited forward papers per core paper")
    args = ap.parse_args()

    included = json.loads(Path(args.included).read_text(encoding="utf-8-sig"))
    cores = [p for p in included if p.get("core_must_read")] or included

    seen_dois: set[str] = set()
    seen_titles: set[str] = set()
    for src_path in [args.included, args.seen]:
        if src_path and Path(src_path).exists():
            for p in json.loads(Path(src_path).read_text(encoding="utf-8-sig")):
                d = normalize_doi(p.get("doi"))
                t = normalize_title(p.get("title"))
                if d:
                    seen_dois.add(d)
                if t:
                    seen_titles.add(t)

    min_year = args.current_year - args.years
    discovered: list[dict[str, Any]] = []

    for seed in cores:
        oa_id = resolve_openalex_id(seed)
        if not oa_id:
            continue
        params = urllib.parse.urlencode({
            "filter": f"cites:{oa_id},publication_year:>={min_year},language:en",
            "sort": "cited_by_count:desc",
            "per-page": args.max_per_seed,
        })
        try:
            data = http_get_json(f"{OPENALEX_BASE}?{params}")
        except Exception as exc:
            print(f"[forward_snowball] warn: failed for {seed.get('citekey')}: {exc}")
            continue

        for w in data.get("results") or []:
            doi = normalize_doi(w.get("doi"))
            title = str(w.get("title") or "").strip()
            nt = normalize_title(title)
            if (doi and doi in seen_dois) or (nt and nt in seen_titles):
                continue
            if doi:
                seen_dois.add(doi)
            if nt:
                seen_titles.add(nt)

            loc = w.get("primary_location") or {}
            src = loc.get("source") or {}
            best_oa = w.get("best_oa_location") or {}
            authors = [
                a.get("author", {}).get("display_name", "")
                for a in (w.get("authorships") or [])
                if a.get("author", {}).get("display_name")
            ]
            discovered.append({
                "title": title,
                "authors": authors,
                "year": w.get("publication_year"),
                "venue": src.get("display_name") or "",
                "doc_type": "Preprint" if w.get("type") == "preprint" else ("Review" if w.get("type") == "review" else "Journal"),
                "source_db": "forward_snowball_openalex",
                "cited_seed": seed.get("citekey") or seed.get("title"),
                "doi": doi,
                "url": (f"https://doi.org/{doi}" if doi else (loc.get("landing_page_url") or w.get("id") or "")),
                "pdf_url": best_oa.get("pdf_url") or "",
                "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
                "language": "en",
                "cited_by_count": int(w.get("cited_by_count") or 0),
            })
        time.sleep(0.15)

    discovered.sort(key=lambda r: (-(r["cited_by_count"] or 0), -(r["year"] or 0)))
    Path(args.output).write_text(json.dumps(discovered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[forward_snowball] seeds={len(cores)} | new_candidates={len(discovered)}")


if __name__ == "__main__":
    main()
