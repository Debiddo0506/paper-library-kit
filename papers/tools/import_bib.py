#!/usr/bin/env python3
"""Import BibTeX (.bib) references into paper-library-kit ingest TSV and folder stubs.

Usage:
  python papers/tools/import_bib.py refs.bib [--topic architecture] [--batch bib1] [--out papers/triage/ingest_bib.tsv]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib_config as cfg  # noqa: E402

ROOT = cfg.ROOT
ENTRY_RE = re.compile(r"@([A-Za-z]+)\s*[({]\s*([^,\s]+)\s*,", re.S)


def _clean_latex(val: str) -> str:
    val = re.sub(r"\s+", " ", val).strip()
    val = re.sub(r"\\(?:text[a-z]+|emph)\{([^{}]*)\}", r"\1", val)
    val = re.sub(r"\\['\"`^~=.uHvck]\{?([A-Za-z])\}?", r"\1", val)
    val = val.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", val).strip()


def _split_top_fields(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    i, n = 0, len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        eq = body.find("=", i)
        if eq == -1:
            break
        key = body[i:eq].strip().lower()
        i = eq + 1
        while i < n and body[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        parts: list[str] = []
        while i < n:
            while i < n and body[i] in " \t\r\n":
                i += 1
            if i >= n or body[i] == ",":
                break
            if body[i] == "{":
                depth = 1
                start = i + 1
                i += 1
                while i < n and depth > 0:
                    if body[i] == "{":
                        depth += 1
                    elif body[i] == "}":
                        depth -= 1
                    i += 1
                parts.append(body[start : i - 1 if depth == 0 else i])
            elif body[i] == '"':
                start = i + 1
                i += 1
                while i < n:
                    if body[i] == '"' and body[i - 1] != "\\":
                        i += 1
                        break
                    i += 1
                parts.append(body[start : i - 1])
            else:
                start = i
                while i < n and body[i] not in ",#":
                    i += 1
                parts.append(body[start:i].strip())
            while i < n and body[i] in " \t\r\n":
                i += 1
            if i < n and body[i] == "#":
                i += 1
                continue
            break
        if key:
            fields[key] = _clean_latex(" ".join(parts))
        while i < n and body[i] != ",":
            i += 1
        if i < n and body[i] == ",":
            i += 1
    return fields


def parse_bibtex(text: str) -> list[dict[str, str]]:
    """Parse a BibTeX string into normalized entry dicts."""
    entries: list[dict[str, str]] = []
    pos, n = 0, len(text)
    while pos < n:
        m = ENTRY_RE.search(text, pos)
        if not m:
            break
        etype = m.group(1).lower()
        citekey = m.group(2).strip()
        if etype in ("comment", "preamble", "string"):
            pos = m.end()
            continue
        open_idx = text.find("{", m.start())
        paren_idx = text.find("(", m.start())
        use_paren = paren_idx != -1 and (open_idx == -1 or paren_idx < open_idx)
        close_ch = ")" if use_paren else "}"
        open_ch = "(" if use_paren else "{"
        depth = 1
        i = m.end()
        while i < n and depth > 0:
            if text[i] == open_ch:
                depth += 1
            elif text[i] == close_ch:
                depth -= 1
            i += 1
        body = text[m.end() : i - 1 if depth == 0 else i]
        pos = i
        fields = _split_top_fields(body)
        title = fields.get("title", "")
        if not title:
            continue
        author_raw = fields.get("author", "") or fields.get("editor", "") or "Unknown"
        first_chunk = author_raw.split(" and ")[0].strip()
        if "," in first_chunk:
            first_author = first_chunk.split(",", 1)[0].strip()
        else:
            first_author = first_chunk.split()[-1] if first_chunk.split() else "Unknown"
        year = re.search(r"\d{4}", fields.get("year", ""))
        yr = year.group(0) if year else ""
        venue = (
            fields.get("booktitle")
            or fields.get("journal")
            or fields.get("archiveprefix")
            or ("arXiv" if fields.get("eprint") else "Unknown")
        )
        doi = fields.get("doi", "").strip()
        if doi.lower().startswith("https://doi.org/"):
            doi = doi[16:]
        elif doi.lower().startswith("http://doi.org/"):
            doi = doi[15:]
        if not doi and fields.get("eprint"):
            doi = f"10.48550/arxiv.{fields['eprint'].strip()}"
        entries.append(
            {
                "citekey": citekey,
                "type": etype,
                "title": title,
                "authors": author_raw,
                "first_author": first_author,
                "year": yr,
                "venue": venue,
                "doi": doi.lower(),
            }
        )
    return entries


def _norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _slug(s: str, max_words: int = 3) -> str:
    words = [w for w in re.findall(r"[A-Za-z0-9]+", s) if len(w) >= 2]
    return "".join(w.capitalize() for w in words[:max_words]) or "Paper"


def _clean_tok(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "", s) or "Unknown"


def import_bib(
    bib_path: Path,
    topic: str,
    prefix: str = "B",
    batch: str = "bib",
    out_tsv: Path | None = None,
    dry_run: bool = False,
) -> list[dict[str, str]]:
    entries = parse_bibtex(bib_path.read_text(encoding="utf-8", errors="ignore"))
    triage_path = ROOT / "papers" / "triage" / "triage.tsv"
    existing_titles: set[str] = set()
    existing_ids: set[str] = set()
    if triage_path.is_file():
        with triage_path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                existing_ids.add(r["id"])
                existing_titles.add(_norm_title(r.get("title_short", "")))

    dest_tsv = out_tsv or (ROOT / "papers" / "triage" / "ingest_bib.tsv")
    existing_rows: list[dict[str, str]] = []
    if dest_tsv.is_file():
        with dest_tsv.open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                existing_rows.append(r)
                existing_ids.add(r["id"])
                existing_titles.add(_norm_title(r.get("title", "")))

    idx = 1
    added: list[dict[str, str]] = []
    for pos_in_file, e in enumerate(entries, 1):
        nt = _norm_title(e["title"])
        if nt in existing_titles:
            continue
        while f"{prefix}{idx:02d}" in existing_ids:
            idx += 1
        pid = f"{prefix}{idx:02d}"
        existing_ids.add(pid)
        existing_titles.add(nt)
        folder_name = f"{pid}_{_clean_tok(e['first_author'])}_{_clean_tok(e['venue'])[:12]}{e['year']}_{_slug(e['title'])}"
        rel_folder = f"papers/{topic}/ai_readable/{folder_name}"
        row = {
            "id": pid,
            "folder": rel_folder,
            "batch": f"{batch}#{pos_in_file:02d}",
            "doi": e["doi"],
            "first_author": e["first_author"],
            "year": e["year"],
            "venue": e["venue"],
            "title": e["title"],
        }
        added.append(row)
        if not dry_run:
            fdir = ROOT / rel_folder
            (fdir / "images").mkdir(parents=True, exist_ok=True)
            yv = int(e["year"]) if e["year"].isdigit() else json.dumps(e["year"])
            (fdir / "meta.yaml").write_text(
                f"title: {json.dumps(e['title'], ensure_ascii=False)}\n"
                f"authors: {json.dumps(e['authors'], ensure_ascii=False)}\n"
                f"venue: {json.dumps(e['venue'], ensure_ascii=False)}\n"
                f"year: {yv}\n"
                f"doi: {json.dumps(e['doi'])}\n"
                f"citekey: {json.dumps(e['citekey'])}\n",
                encoding="utf-8",
            )

    if added and not dry_run:
        dest_tsv.parent.mkdir(parents=True, exist_ok=True)
        hdr = ["id", "folder", "batch", "doi", "first_author", "year", "venue", "title"]
        all_rows = existing_rows + added
        with dest_tsv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=hdr, delimiter="\t")
            w.writeheader()
            w.writerows(all_rows)
    return added


def main() -> None:
    topics = cfg.topics()
    default_topic = topics[0] if topics else "general"
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bib", type=Path, help="Path to BibTeX (.bib) file")
    ap.add_argument("--topic", default=default_topic, help=f"Target topic folder (default: {default_topic})")
    ap.add_argument("--prefix", default="B", help="Paper ID prefix (default: B -> B01, B02...)")
    ap.add_argument("--batch", default="bib", help="Batch label in ingest TSV")
    ap.add_argument("--out", type=Path, default=None, help="Output ingest TSV path (default: papers/triage/ingest_bib.tsv)")
    ap.add_argument("--dry-run", action="store_true", help="Parse and preview without writing files")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lang", choices=["en", "zh-TW"], default=None)
    args = ap.parse_args()

    en = cfg.get_lang(args.lang) == "en"
    if not args.bib.is_file():
        sys.exit(f"BibTeX file not found: {args.bib}" if en else f"找不到 BibTeX 檔案：{args.bib}")
    added = import_bib(args.bib, args.topic, args.prefix, args.batch, args.out, args.dry_run)
    if args.json:
        print(json.dumps(added, ensure_ascii=False, indent=1))
        return
    if en:
        action = "Would import" if args.dry_run else "Imported"
        print(f"{action} {len(added)} BibTeX entry(ies) into topic '{args.topic}':")
    else:
        action = "預計匯入" if args.dry_run else "已匯入"
        print(f"{action} {len(added)} 筆 BibTeX 書目至主題 '{args.topic}'：")
    for r in added:
        print(f"  {r['id']}  {r['year']}  {r['first_author']}  {r['title'][:65]} ({r['doi'] or '-'})")


if __name__ == "__main__":
    main()
