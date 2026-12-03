#!/usr/bin/env python3
"""Auto-quote locator helper (`plk quote-find`): locate verbatim quote & page/line range for a paper ID.

Usage:
  python papers/tools/quote_find.py M03 "outperforms state-of-the-art" [--words 25] [--limit 3] [--json]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import lib_config as cfg  # noqa: E402
from check_core_tags import norm  # noqa: E402

ROOT = Path(cfg.ROOT)
TR = ROOT / "papers" / "triage"


def _resolve_paper_md(paper_id: str) -> tuple[str, Path] | None:
    tri_path = TR / "triage.tsv"
    if not tri_path.is_file():
        return None
    rows = list(csv.DictReader(open(tri_path, encoding="utf-8"), delimiter="\t"))
    match = next((r for r in rows if r["id"].lower() == paper_id.lower()), None)
    if match is None:
        match = next((r for r in rows if r["id"].lower().startswith(paper_id.lower())), None)
    if match is None:
        return None
    folder = ROOT / (match.get("path") or "").strip("`")
    if not folder.is_dir():
        return None
    mds = sorted(f for f in folder.iterdir() if f.suffix == ".md" and f.name != "summary.md")
    if not mds:
        return None
    return match["id"], mds[0]


def _trim_words(text: str, needle: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    low_words = [w.lower() for w in words]
    n_words = needle.lower().split()
    center = 0
    if n_words:
        for i in range(len(low_words)):
            if low_words[i : i + len(n_words)] == n_words:
                center = i + len(n_words) // 2
                break
        else:
            for i, w in enumerate(low_words):
                if n_words[0] in w:
                    center = i
                    break
    half = max(1, max_words // 2)
    start = max(0, center - half)
    end = min(len(words), start + max_words)
    if end - start < max_words:
        start = max(0, end - max_words)
    return " ".join(words[start:end])


def find_quotes(
    paper_id: str,
    phrase: str,
    max_words: int = 25,
    limit: int = 3,
) -> dict | None:
    resolved = _resolve_paper_md(paper_id)
    if resolved is None:
        return None
    canonical_id, md_path = resolved
    raw_lines = md_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    page = 0
    pages: list[int] = []
    for ln in raw_lines:
        m = re.match(r"===\s*p\.(\d+)\s*===", ln)
        if m:
            page = int(m.group(1))
        pages.append(page)

    target_norm = norm(phrase)
    if not target_norm:
        return {"id": canonical_id, "file": md_path.relative_to(ROOT).as_posix(), "matches": []}
    target_low = target_norm.lower()

    hits: list[dict] = []
    covered: set[int] = set()
    rel_file = md_path.relative_to(ROOT).as_posix()

    for span in (1, 2, 3):
        for i in range(len(raw_lines) - span + 1):
            if any(idx in covered for idx in range(i, i + span)):
                continue
            chunk = raw_lines[i : i + span]
            if any(re.match(r"===\s*p\.\d+\s*===", ln) for ln in chunk):
                continue
            cleaned_chunk = " ".join(re.sub(r"!\[[^\]]*\]\([^)]*\)|<img[^>]*>", "", ln) for ln in chunk)
            candidate = norm(cleaned_chunk)
            if not candidate or target_low not in candidate.lower():
                continue
            trimmed = _trim_words(candidate, target_norm, max_words)
            if target_low not in trimmed.lower():
                trimmed = candidate
            s_ln = i + 1
            e_ln = i + span
            pg = pages[i]
            line_tag = f"L{s_ln}" if s_ln == e_ln else f"L{s_ln}-L{e_ln}"
            page_tag = f"p.{pg}" if pg else "p.?"
            hits.append(
                {
                    "start_line": s_ln,
                    "end_line": e_ln,
                    "lines": line_tag,
                    "page": pg,
                    "page_marker": page_tag,
                    "quote": trimmed,
                    "formatted": f"[{page_tag}] «{trimmed}»",
                    "location": f"{rel_file}:{line_tag} ({page_tag})",
                }
            )
            for idx in range(i, i + span):
                covered.add(idx)
            if len(hits) >= limit:
                break
        if len(hits) >= limit:
            break

    hits.sort(key=lambda h: (h["start_line"], h["end_line"]))
    return {"id": canonical_id, "file": rel_file, "phrase": phrase, "matches": hits[:limit]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Find verbatim «...» quote, page marker, and line numbers for a paper ID.")
    ap.add_argument("paper_id", help="Paper ID from triage.tsv (e.g. M03 or A01)")
    ap.add_argument("phrase", help="Partial phrase or numeric snippet to locate verbatim")
    ap.add_argument("--words", type=int, default=25, help="Maximum words in returned quote snippet (default: 25)")
    ap.add_argument("--limit", type=int, default=3, help="Maximum matches to return (default: 3)")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--lang", choices=["en", "zh-TW"], default=None)
    args = ap.parse_args()

    en = cfg.get_lang(args.lang) == "en"
    res = find_quotes(args.paper_id, args.phrase, max_words=args.words, limit=args.limit)
    if res is None:
        sys.exit(f"Paper ID or Markdown file not found: {args.paper_id}" if en else f"找不到論文或易讀版：{args.paper_id}")

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["matches"] else 1

    if not res["matches"]:
        print(
            f"No verbatim match for {args.phrase!r} in {res['id']} ({res['file']})."
            if en
            else f"在 {res['id']}（{res['file']}）找不到與 {args.phrase!r} 相符的逐字片段。"
        )
        return 1

    header = (
        f"{res['id']} ({res['file']}): {len(res['matches'])} match(es)"
        if en
        else f"{res['id']}（{res['file']}）：找到 {len(res['matches'])} 處逐字引句"
    )
    print(header)
    for idx, m in enumerate(res["matches"], 1):
        print(f"{idx}. {m['lines']} ({m['page_marker']}): {m['formatted']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
