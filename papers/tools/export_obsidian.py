#!/usr/bin/env python3
"""Export paper library cards and relation graph into an Obsidian vault with [[wikilinks]].

Usage:
  python papers/tools/export_obsidian.py [--out obsidian_vault] [--no-cites] [--no-hubs] [--lang en|zh-TW]
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import lib_config as cfg  # noqa: E402
from paper_graph import Graph, label as rel_label  # noqa: E402

ROOT = Path(cfg.ROOT)
TR = ROOT / "papers" / "triage"
EXPORT_MARK = "<!-- exported_by: paper-library-kit export_obsidian -->"


def _yaml_scalar(value: object) -> str:
    s = str(value if value is not None else "")
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()
    return f'"{s}"'


def _read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _read_meta(folder: Path) -> dict:
    mp = folder / "meta.yaml"
    if not mp.is_file():
        return {}
    txt = mp.read_text(encoding="utf-8", errors="ignore")
    if yaml is not None:
        try:
            data = yaml.safe_load(txt) or {}
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return cfg.parse_simple_kv(txt)


def _problem_titles() -> dict[str, str]:
    out: dict[str, str] = {}
    dp = cfg.problems_path()
    if dp.is_file():
        for ln in dp.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^###\s+([A-Z]{2,6}-P?\d+)\s*(.*)", ln)
            if m:
                out[m.group(1)] = m.group(2).strip()
    return out


def _clean_summary_body(summary_path: Path) -> str:
    if not summary_path.is_file():
        return ""
    lines = summary_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    out = []
    for ln in lines:
        if ln.strip() == "<!-- cards_from_yaml -->":
            continue
        out.append(ln)
    body = "\n".join(out).strip()
    body = re.sub(r"\A#\s+[^\n]+\n*", "", body).strip()
    return body


def export_vault(
    out_dir: Path,
    include_cites: bool = True,
    include_hubs: bool = True,
    include_noise: bool = False,
    lang: str | None = None,
) -> dict[str, int]:
    en = cfg.get_lang(lang) == "en"
    lang_code = "en" if en else "zh-TW"

    tri_rows = _read_tsv(TR / "triage.tsv")
    tag_map = {r["id"]: r for r in _read_tsv(TR / "core_tags.tsv")}
    probs_map = _problem_titles()
    themes_cfg = cfg.themes()
    folder_theme = cfg.folder_theme()

    def infer_theme(blocks: list[str], path_str: str) -> str:
        parts = Path(path_str).parts
        if len(parts) >= 2 and parts[1] in folder_theme:
            return folder_theme[parts[1]]
        for key, _name, blks in themes_cfg:
            if any(b in blks for b in blocks):
                return key
        return themes_cfg[0][0] if themes_cfg else "other"

    graph = Graph.load(cites=include_cites)
    out_dir = out_dir.resolve()
    papers_dir = out_dir / "Papers"
    problems_dir = out_dir / "Problems"
    papers_dir.mkdir(parents=True, exist_ok=True)
    if include_hubs:
        problems_dir.mkdir(parents=True, exist_ok=True)

    papers_by_id: dict[str, dict] = {}
    for r in tri_rows:
        pid = r["id"]
        tier = (r.get("tier") or "").strip()
        if tier == "noise" and not include_noise:
            continue
        t = tag_map.get(pid, {})
        folder = ROOT / (r.get("path") or "")
        meta = _read_meta(folder) if folder.is_dir() else {}
        blocks = [b for b in (r.get("blocks") or "").split(";") if b and b != "none"]
        symptoms = [s for s in (t.get("symptoms") or "").split(";") if s and s not in ("-", "none")]
        problems = [x for x in (t.get("problems") or "").split(";") if x and x != "-"]
        key_numbers = [k.strip() for k in (t.get("key_numbers") or "").split(";") if k.strip() and k.strip() != "-"]
        core_a = int(t["core_a"]) if (t.get("core_a") or "").isdigit() else 0
        papers_by_id[pid] = {
            "id": pid,
            "year": str(meta.get("year") or r.get("year") or ""),
            "title": str(meta.get("title") or r.get("title_short") or pid),
            "title_short": str(r.get("title_short") or pid),
            "authors": str(meta.get("authors") or ""),
            "venue": str(meta.get("venue") or ""),
            "doi": str(meta.get("doi") or ""),
            "tier": tier or "background",
            "core_a": core_a,
            "theme": infer_theme(blocks, r.get("path") or ""),
            "blocks": blocks,
            "symptoms": symptoms,
            "problems": problems,
            "key_numbers": key_numbers,
            "reason": str(t.get("core_a_reason") or r.get("reason") or ""),
            "path": r.get("path") or "",
            "folder": folder,
        }

    written_papers = 0
    for pid, p in sorted(papers_by_id.items()):
        tags = ["paper", f"tier/{p['tier']}", f"theme/{p['theme']}"] + [f"vocab/{s}" for s in p["symptoms"]]
        fm = [
            "---",
            f"id: {_yaml_scalar(pid)}",
            f"title: {_yaml_scalar(p['title'])}",
            f"authors: {_yaml_scalar(p['authors'])}",
            f"year: {p['year'] if p['year'].isdigit() else _yaml_scalar(p['year'])}",
            f"venue: {_yaml_scalar(p['venue'])}",
            f"doi: {_yaml_scalar(p['doi'])}",
            f"tier: {_yaml_scalar(p['tier'])}",
            f"core_a: {p['core_a']}",
            "aliases:",
            f"  - {_yaml_scalar(p['title_short'])}",
        ]
        if p["title"] != p["title_short"]:
            fm.append(f"  - {_yaml_scalar(p['title'])}")
        fm.append("tags:")
        for tg in tags:
            fm.append(f"  - {_yaml_scalar(tg)}")
        fm.append("problems:")
        for pr in p["problems"]:
            fm.append(f"  - {_yaml_scalar(pr)}")
        fm.append(f"source_path: {_yaml_scalar(p['path'])}")
        fm.extend(["---", ""])

        lines = list(fm)
        lines.append(f"# {pid}: {p['title']}")
        meta_bits = [b for b in (p["authors"], f"{p['venue']} ({p['year']})" if p["venue"] or p["year"] else "") if b]
        if p["doi"]:
            meta_bits.append(f"DOI: [{p['doi']}](https://doi.org/{p['doi']})")
        if meta_bits:
            lines.append(" · ".join(meta_bits))
        lines.append("")

        if p["problems"]:
            prob_links = ", ".join(f"[[{pr}]]" for pr in p["problems"])
            lines.append(("**Target Problems:** " if en else "**對應問題：** ") + prob_links)
            lines.append("")

        edges = graph.edges(pid, cites=include_cites)
        curated_edges = [e for e in edges if e[1] != "cite"]
        cite_edges = [e for e in edges if e[1] == "cite"]

        lines.append("## Evolution & Relations" if en else "## 演進與關係網")
        if curated_edges:
            for other, typ, dr, src in curated_edges:
                lbl = rel_label(typ, dr, lang_code)
                other_p = papers_by_id.get(other)
                yr = other_p["year"] if other_p else graph.year.get(other, "")
                short = other_p["title_short"] if other_p else ""
                ev = f" *[{src}]*" if src else ""
                yr_txt = f" ({yr})" if yr else ""
                short_txt = f" — {short}" if short else ""
                lines.append(f"- **{lbl}** (`{typ}`): [[{other}]]{yr_txt}{short_txt}{ev}")
        else:
            lines.append("- *(none curated yet)*" if en else "- *（尚未建立人工關係）*")
        lines.append("")

        if cite_edges:
            lines.append("### Verified In-Library Citations" if en else "### 查核通過的庫內引用")
            for other, typ, dr, src in cite_edges:
                lbl = rel_label(typ, dr, lang_code)
                other_p = papers_by_id.get(other)
                yr = other_p["year"] if other_p else graph.year.get(other, "")
                short = other_p["title_short"] if other_p else ""
                yr_txt = f" ({yr})" if yr else ""
                short_txt = f" — {short}" if short else ""
                lines.append(f"- {lbl}: [[{other}]]{yr_txt}{short_txt}")
            lines.append("")

        summary_body = _clean_summary_body(p["folder"] / "summary.md") if p["folder"] else ""
        if summary_body:
            lines.append("## Summary Card" if en else "## 文獻速覽卡")
            lines.append(summary_body)
            lines.append("")
        else:
            lines.append("## Summary" if en else "## 摘要筆記")
            if p["reason"]:
                lines.append(f"- **{'Rationale' if en else '收錄理由'}**: {p['reason']}")
            if p["key_numbers"]:
                lines.append(f"- **{'Key Numbers' if en else '關鍵數字'}**:")
                for kn in p["key_numbers"]:
                    lines.append(f"  - {kn}")
            lines.append("")

        lines.append(EXPORT_MARK)
        (papers_dir / f"{pid}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        written_papers += 1

    written_hubs = 0
    if include_hubs:
        by_prob: dict[str, list[dict]] = {k: [] for k in probs_map}
        for p in papers_by_id.values():
            for pr in p["problems"]:
                by_prob.setdefault(pr, []).append(p)
        for pr, plist in sorted(by_prob.items()):
            plist_sorted = sorted(plist, key=lambda x: (-x["core_a"], -(int(x["year"]) if x["year"].isdigit() else 0), x["id"]))
            title = probs_map.get(pr, "")
            h_lines = [
                "---",
                f"id: {_yaml_scalar(pr)}",
                f"title: {_yaml_scalar(title or pr)}",
                'tags: ["problem-hub"]',
                "---",
                "",
                f"# {pr}" + (f": {title}" if title else ""),
                "",
                f"## {'Related Papers' if en else '相關文獻'} ({len(plist_sorted)})",
            ]
            if plist_sorted:
                for p in plist_sorted:
                    h_lines.append(f"- [[{p['id']}]] ({p['year'] or '?'}, tier={p['tier']}, core_a={p['core_a']}) — {p['title_short']}")
            else:
                h_lines.append("- *(no papers mapped yet)*" if en else "- *（尚無對應文獻）*")
            h_lines.extend(["", EXPORT_MARK, ""])
            (problems_dir / f"{pr}.md").write_text("\n".join(h_lines), encoding="utf-8")
            written_hubs += 1

    proj = cfg.project_name()
    idx_lines = [
        "---",
        f"title: {_yaml_scalar(proj + ' — Obsidian Research Vault')}",
        'tags: ["moc", "index"]',
        "---",
        "",
        f"# {proj} — {'Research Knowledge Graph' if en else '研究文獻知識圖譜'}",
        "",
        f"> {'Exported by' if en else '匯出工具：'} `paper-library-kit` (`export_obsidian.py`). "
        f"{'Papers' if en else '文獻數'}: **{written_papers}** · {'Problem Hubs' if en else '問題樞紐'}: **{written_hubs}**.",
        "",
    ]
    if include_hubs and probs_map:
        idx_lines.append("## Problem Hubs" if en else "## 研究問題樞紐")
        for pr, title in sorted(probs_map.items()):
            idx_lines.append(f"- [[{pr}]]" + (f" — {title}" if title else ""))
        idx_lines.append("")

    idx_lines.append("## Core Papers" if en else "## 核心文獻")
    core_papers = sorted(
        (p for p in papers_by_id.values() if p["tier"] == "core"),
        key=lambda x: (-x["core_a"], -(int(x["year"]) if x["year"].isdigit() else 0), x["id"]),
    )
    for p in core_papers:
        idx_lines.append(f"- [[{p['id']}]] ({p['year'] or '?'}, score={p['core_a']}) — {p['title_short']}")
    bg_papers = sorted((p for p in papers_by_id.values() if p["tier"] != "core"), key=lambda x: x["id"])
    if bg_papers:
        idx_lines.extend(["", "## Background Papers" if en else "## 背景參考文獻"])
        for p in bg_papers:
            idx_lines.append(f"- [[{p['id']}]] ({p['year'] or '?'}) — {p['title_short']}")
    idx_lines.extend(["", EXPORT_MARK, ""])
    (out_dir / "00_Library_Index.md").write_text("\n".join(idx_lines), encoding="utf-8")

    return {"papers": written_papers, "problems": written_hubs, "out": str(out_dir)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Export paper cards & [[wikilinks]] to an Obsidian vault.")
    ap.add_argument("--out", type=Path, default=Path("obsidian_vault"), help="Target Obsidian vault folder (default: ./obsidian_vault)")
    ap.add_argument("--no-cites", action="store_true", help="Exclude verified citation edges (keep curated semantic relations only)")
    ap.add_argument("--no-hubs", action="store_true", help="Skip generating Problems/*.md hub notes")
    ap.add_argument("--include-noise", action="store_true", help="Include papers marked tier=noise")
    ap.add_argument("--lang", choices=["en", "zh-TW"], default=None)
    args = ap.parse_args()

    out_path = args.out if args.out.is_absolute() else (ROOT / args.out)
    res = export_vault(
        out_path,
        include_cites=not args.no_cites,
        include_hubs=not args.no_hubs,
        include_noise=args.include_noise,
        lang=args.lang,
    )
    en = cfg.get_lang(args.lang) == "en"
    if en:
        print(f"Obsidian vault exported to {res['out']}: {res['papers']} paper note(s), {res['problems']} problem hub(s).")
    else:
        print(f"已匯出 Obsidian Vault 至 {res['out']}：共 {res['papers']} 篇論文筆記、{res['problems']} 個問題樞紐。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
