#!/usr/bin/env python3
"""Deterministic multi-database merge, deduplication, 6-year/English filter,
venue-tier tagging, and PRISMA counter for the sys-search skill."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import json
import re
from pathlib import Path
from typing import Any

SKIP_FILES = {
    "screened_candidates.json",
    "prisma_counts.json",
    "included_papers.json",
    "forward_candidates.json",
    "pdf_download_report.json",
}

T1_VENUES = [
    # Clinical & Epidemiology
    "new england journal of medicine", "n engl j med", "nejm",
    "the lancet", "lancet", "jama", "bmj", "nature medicine",
    "annals of internal medicine", "ann intern med", "circulation",
    "european heart journal", "international journal of epidemiology",
    "american journal of epidemiology", "epidemiology",
    "european journal of epidemiology", "plos medicine",
    # Bioinformatics
    "nature", "science", "cell", "nature methods", "nature biotechnology",
    "nature genetics", "nature computational science", "nature communications",
    "science advances", "cell systems", "cell genomics", "genome biology",
    "genome research", "nucleic acids research", "bioinformatics",
    "briefings in bioinformatics", "plos computational biology",
    "gigascience", "bmc bioinformatics",
    # Medical AI & CS/Engineering Top Venues
    "npj digital medicine", "nature biomedical engineering",
    "medical image analysis", "ieee transactions on medical imaging", "ieee tmi",
    "ieee journal of biomedical and health informatics", "ieee jbhi",
    "ieee transactions on pattern analysis and machine intelligence", "ieee tpami",
    "journal of the american medical informatics association", "jamia",
    "journal of biomedical informatics", "artificial intelligence in medicine",
    "radiology", "miccai", "ipmi", "midl", "neurips", "nips", "icml", "iclr",
    "cvpr", "iccv", "eccv", "aaai", "acl", "emnlp", "kdd", "acm chil", "mlhc", "amia",
]


def normalize_doi(doi: str | None) -> str:
    if not doi:
        return ""
    d = doi.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    d = re.sub(r"^doi:\s*", "", d)
    return d.strip()


def normalize_title(title: str | None) -> str:
    if not title:
        return ""
    t = title.lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def parse_year(val: Any) -> int | None:
    if val is None:
        return None
    if isinstance(val, int):
        return val if 1900 <= val <= 2100 else None
    m = re.search(r"(19|20)\d{2}", str(val))
    return int(m.group(0)) if m else None


def is_english(lang: str | None, title: str) -> bool:
    if lang:
        l = lang.strip().lower()
        if l in {"en", "eng", "english"}:
            return True
        if l and not l.startswith("en"):
            return False
    # Heuristic fallback: reject if >20% CJK characters in title
    if title:
        cjk = sum(1 for ch in title if "\u4e00" <= ch <= "\u9fff")
        if cjk / max(len(title), 1) > 0.2:
            return False
    return True


def infer_doc_type(rec: dict[str, Any]) -> str:
    raw = str(rec.get("doc_type") or "").strip().lower()
    venue = str(rec.get("venue") or "").strip().lower()
    src = str(rec.get("source_db") or "").strip().lower()
    if "review" in raw or "systematic review" in raw or "meta-analysis" in str(rec.get("title") or "").lower():
        return "Review"
    if "preprint" in raw or "arxiv" in venue or "biorxiv" in venue or "medrxiv" in venue or src in {"arxiv", "biorxiv"}:
        return "Preprint"
    if "abstract" in raw:
        return "Abstract"
    if "conf" in raw or "proc" in venue or any(c in venue for c in ["miccai", "neurips", "icml", "iclr", "cvpr", "iccv", "aaai", "acl", "kdd"]):
        return "Conference"
    return "Journal"


def infer_venue_tier(venue: str | None, doc_type: str) -> str:
    if doc_type == "Preprint":
        return "Preprint"
    v = re.sub(r"[^a-z0-9\s]", " ", str(venue or "").lower())
    v = re.sub(r"\s+", " ", v).strip()
    if not v:
        return "Other"
    for tv in T1_VENUES:
        if tv == v or f" {tv} " in f" {v} ":
            return "T1-Top"
    return "Other"


def make_citekey(authors: Any, year: int | None, title: str, used: set[str]) -> str:
    if isinstance(authors, list) and authors:
        first = str(authors[0])
    elif isinstance(authors, str) and authors.strip():
        first = re.split(r"[;,]| and ", authors.strip())[0]
    else:
        first = "Unknown"
    # Take surname (last token if space-separated, else before comma)
    parts = [p for p in re.split(r"[\s,]+", first.strip()) if p]
    surname = re.sub(r"[^A-Za-z]", "", parts[-1] if parts else "Unknown") or "Unknown"
    yr = str(year or "ND")
    words = [w for w in re.findall(r"[A-Za-z]{4,}", title or "") if w.lower() not in {"with", "from", "that", "this", "using", "based", "study", "analysis"}]
    kw = words[0].capitalize() if words else "Paper"
    base = f"{surname}{yr}{kw}"
    key = base
    suffix = ord("a")
    while key in used:
        key = f"{base}{chr(suffix)}"
        suffix += 1
    used.add(key)
    return key


def load_records(input_dir: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    records: list[dict[str, Any]] = []
    per_db_counts: dict[str, int] = {}
    for p in sorted(input_dir.iterdir()):
        if p.name in SKIP_FILES or p.suffix.lower() not in {".json", ".jsonl"}:
            continue
        db_name = p.stem
        batch: list[dict[str, Any]] = []
        text = p.read_text(encoding="utf-8-sig").strip()
        if not text:
            continue
        if p.suffix.lower() == ".jsonl":
            for line in text.splitlines():
                line = line.strip()
                if line:
                    batch.append(json.loads(line))
        else:
            obj = json.loads(text)
            if isinstance(obj, list):
                batch = obj
            elif isinstance(obj, dict) and isinstance(obj.get("records"), list):
                batch = obj["records"]
            elif isinstance(obj, dict):
                batch = [obj]
        for r in batch:
            r.setdefault("source_db", db_name)
        per_db_counts[db_name] = per_db_counts.get(db_name, 0) + len(batch)
        records.extend(batch)
    return records, per_db_counts


def merge_record(existing: dict[str, Any], incoming: dict[str, Any]) -> None:
    dbs = set(existing.get("source_dbs") or [existing.get("source_db", "")])
    if incoming.get("source_db"):
        dbs.add(incoming["source_db"])
    existing["source_dbs"] = sorted(d for d in dbs if d)
    # Prefer non-preprint over preprint metadata if formal publication exists
    if existing.get("doc_type") == "Preprint" and incoming.get("doc_type") != "Preprint":
        for fld in ("venue", "venue_tier", "doc_type", "doi", "pmid", "url"):
            if incoming.get(fld):
                existing[fld] = incoming[fld]
    for fld in ("doi", "pmid", "arxiv_id", "pdf_url", "abstract", "url"):
        if not existing.get(fld) and incoming.get(fld):
            existing[fld] = incoming[fld]
    if (incoming.get("cited_by_count") or 0) > (existing.get("cited_by_count") or 0):
        existing["cited_by_count"] = incoming["cited_by_count"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Deduplicate and pre-filter multi-DB literature records.")
    ap.add_argument("--input-dir", required=True, help="Directory with raw <db>.json or .jsonl files")
    ap.add_argument("--output-dir", required=True, help="Directory to write merged outputs")
    ap.add_argument("--years", type=int, default=6, help="Rolling year window (default: 6)")
    ap.add_argument("--current-year", type=int, default=dt.date.today().year, help="Reference current year")
    args = ap.parse_args()

    in_dir = Path(args.input_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_records, per_db_counts = load_records(in_dir)
    min_year = args.current_year - args.years

    seen_doi: dict[str, int] = {}
    seen_pmid: dict[str, int] = {}
    seen_arxiv: dict[str, int] = {}
    seen_titles: list[tuple[str, int | None, int]] = []
    deduped: list[dict[str, Any]] = []
    duplicates_removed = 0
    auto_excluded_year = 0
    auto_excluded_lang = 0

    for rec in raw_records:
        title = str(rec.get("title") or "").strip()
        doi = normalize_doi(rec.get("doi"))
        pmid = str(rec.get("pmid") or "").strip()
        arxiv_id = str(rec.get("arxiv_id") or "").strip().lower()
        arxiv_id = re.sub(r"v\d+$", "", arxiv_id)
        year = parse_year(rec.get("year"))
        doc_type = infer_doc_type(rec)
        venue_tier = infer_venue_tier(rec.get("venue"), doc_type)

        norm_rec = {
            "title": title,
            "authors": rec.get("authors") or [],
            "year": year,
            "venue": str(rec.get("venue") or "").strip(),
            "venue_tier": venue_tier,
            "doc_type": doc_type,
            "source_db": str(rec.get("source_db") or "").strip(),
            "source_dbs": [str(rec.get("source_db") or "").strip()] if rec.get("source_db") else [],
            "doi": doi,
            "pmid": pmid,
            "arxiv_id": arxiv_id,
            "url": str(rec.get("url") or (f"https://doi.org/{doi}" if doi else "")).strip(),
            "pdf_url": str(rec.get("pdf_url") or "").strip(),
            "abstract": str(rec.get("abstract") or "").strip(),
            "language": str(rec.get("language") or "en").strip(),
            "cited_by_count": int(rec.get("cited_by_count") or 0),
        }

        dup_idx: int | None = None
        if doi and doi in seen_doi:
            dup_idx = seen_doi[doi]
        elif pmid and pmid in seen_pmid:
            dup_idx = seen_pmid[pmid]
        elif arxiv_id and arxiv_id in seen_arxiv:
            dup_idx = seen_arxiv[arxiv_id]
        else:
            nt = normalize_title(title)
            if nt:
                for prev_nt, prev_yr, idx in seen_titles:
                    if nt == prev_nt:
                        dup_idx = idx
                        break
                    if (prev_yr == year or prev_yr is None or year is None) and abs(len(nt) - len(prev_nt)) <= 12:
                        if difflib.SequenceMatcher(None, nt, prev_nt).ratio() >= 0.93:
                            dup_idx = idx
                            break

        if dup_idx is not None:
            merge_record(deduped[dup_idx], norm_rec)
            duplicates_removed += 1
            continue

        idx = len(deduped)
        deduped.append(norm_rec)
        if doi:
            seen_doi[doi] = idx
        if pmid:
            seen_pmid[pmid] = idx
        if arxiv_id:
            seen_arxiv[arxiv_id] = idx
        nt = normalize_title(title)
        if nt:
            seen_titles.append((nt, year, idx))

    # Apply 6-year and English-only hard filters
    screened: list[dict[str, Any]] = []
    used_keys: set[str] = set()
    for rec in deduped:
        if rec["year"] is not None and rec["year"] < min_year:
            auto_excluded_year += 1
            continue
        if not is_english(rec.get("language"), rec.get("title", "")):
            auto_excluded_lang += 1
            continue
        rec["citekey"] = make_citekey(rec["authors"], rec["year"], rec["title"], used_keys)
        rec["priority_tier"] = "备选"
        rec["core_must_read"] = False
        rec["paradigm_tags"] = []
        rec["screening_status"] = "pending"
        rec["exclusion_code"] = ""
        rec["exclusion_reason"] = ""
        screened.append(rec)

    # Sort: T1-Top first, then higher citations, then newer year
    tier_rank = {"T1-Top": 0, "Preprint": 1, "Other": 2}
    screened.sort(key=lambda r: (tier_rank.get(r["venue_tier"], 3), -(r["cited_by_count"] or 0), -(r["year"] or 0)))

    (out_dir / "screened_candidates.json").write_text(
        json.dumps(screened, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    csv_fields = [
        "citekey", "year", "venue_tier", "doc_type", "venue", "title",
        "authors", "cited_by_count", "source_dbs", "doi", "url", "pdf_url",
    ]
    with (out_dir / "screened_candidates.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for r in screened:
            row = {k: r.get(k, "") for k in csv_fields}
            if isinstance(row["authors"], list):
                row["authors"] = "; ".join(str(a) for a in row["authors"])
            if isinstance(row["source_dbs"], list):
                row["source_dbs"] = ", ".join(row["source_dbs"])
            w.writerow(row)

    prisma = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "year_window": f"{min_year}-{args.current_year}",
        "per_database_raw": per_db_counts,
        "identified_total": len(raw_records),
        "duplicates_removed": duplicates_removed,
        "auto_excluded_out_of_window": auto_excluded_year,
        "auto_excluded_non_english": auto_excluded_lang,
        "records_to_screen": len(screened),
    }
    (out_dir / "prisma_counts.json").write_text(
        json.dumps(prisma, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"[dedup_merge] raw={len(raw_records)} | dup_removed={duplicates_removed} | "
        f"out_of_window={auto_excluded_year} | non_en={auto_excluded_lang} | "
        f"to_screen={len(screened)}"
    )


if __name__ == "__main__":
    main()
