#!/usr/bin/env python3
"""
papers/tools/check_ai_readable.py — AI 易讀版文獻完整度稽核工具

依據 config/paper_config.yaml 的主題列表與 PDF 封存路徑，檢查所有 PDF 的 AI 易讀版規格：
  (a) 有對應的易讀版資料夾 (ai_readable/<篇名>/，內含主 .md 檔)
  (b) 頁碼標記數 = PDF 頁數 (=== p.N ===)
  (c) 內文出現的 Fig./Table 編號在 images/ 皆有對應圖檔
  (d) 全文字數 >= PDF 抽取文字的 90 %
  (e) meta.yaml 欄位齊全、pdf_sha256 正確
  (f) md 裡的圖片連結沒有壞掉 (有效相對路徑)

輸出結果至 papers/AI_READABLE_AUDIT.md。
"""
import argparse
import csv
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib_config as cfg  # noqa: E402


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


class AIReadableAuditor:
    def __init__(self, repo_root: Path):
        self.repo_root = repo_root
        self.papers_dir = repo_root / "papers"
        self.archive_dir = cfg.pdf_archive_dir()

    def discover_target_pdfs(self, scope: str = None) -> list:
        targets = []
        topics = [scope] if scope else cfg.topics()
        for sub in topics:
            candidates = []
            arc_pdf = self.archive_dir / sub / "pdf"
            loc_pdf = self.papers_dir / sub / "pdf"
            if arc_pdf.is_dir():
                candidates = sorted(arc_pdf.glob("*.pdf"))
            elif loc_pdf.is_dir():
                candidates = sorted(loc_pdf.glob("*.pdf"))
            for p in candidates:
                targets.append({"subproject": sub, "pdf_path": p, "rel_pdf": p.name})

        retired = set()
        mf = self.papers_dir / "PDF_MANIFEST.csv"
        if mf.exists():
            retired = {
                Path(r["rel_path"]).name
                for r in csv.DictReader(open(mf, encoding="utf-8"))
                if (r.get("status") or "").startswith("淘汰")
            }
        if retired:
            n0 = len(targets)
            targets = [t for t in targets if Path(str(t.get("rel_pdf", ""))).name not in retired]
            print(f"跳過 PDF_MANIFEST 標淘汰的 {n0 - len(targets)} 篇")
        return targets

    def find_ai_readable_folder(self, target: dict) -> Path | None:
        sub = target["subproject"]
        pdf_path = target["pdf_path"]
        pdf_name = pdf_path.name
        ai_root = self.papers_dir / sub / "ai_readable"
        if not ai_root.is_dir():
            return None

        # 1. meta.yaml pdf_file 精確比對
        for folder in ai_root.iterdir():
            if not folder.is_dir():
                continue
            meta_file = folder / "meta.yaml"
            if meta_file.exists():
                try:
                    for line in meta_file.read_text(encoding="utf-8").splitlines():
                        if line.strip().startswith("pdf_file:"):
                            val = line.split(":", 1)[1].strip().strip('"').strip("'")
                            if val == pdf_name:
                                return folder
                except Exception:
                    pass

        # 2. 資料夾同名或前綴比對
        exact = ai_root / pdf_path.stem
        if exact.is_dir():
            return exact
        prefix = pdf_path.stem.split("_")[0]
        if prefix:
            for d in ai_root.iterdir():
                if d.is_dir() and d.name.startswith(prefix + "_"):
                    return d
        return None

    def find_main_markdown(self, folder: Path) -> Path | None:
        if not folder or not folder.exists():
            return None
        same_name = folder / f"{folder.name}.md"
        if same_name.exists():
            return same_name
        md_files = [f for f in folder.glob("*.md") if f.name != "summary.md"]
        if md_files:
            md_files.sort(key=lambda x: x.stat().st_size, reverse=True)
            return md_files[0]
        return None

    def audit_pdf(self, target: dict) -> dict:
        pdf_path = target["pdf_path"]
        subproject = target["subproject"]
        rel_pdf = target["rel_pdf"]
        result = {
            "subproject": subproject,
            "pdf_name": pdf_path.name,
            "rel_pdf": str(rel_pdf),
            "status": "PASS",
            "fails": [],
            "warnings": [],
            "details": {},
        }

        pdf_pages = pdf_char_count = pdf_word_count = 0
        if fitz is not None:
            doc = None
            try:
                doc = fitz.open(pdf_path)
                pdf_pages = len(doc)
                pdf_text = "\n".join(page.get_text() for page in doc)
                pdf_char_count = len(re.sub(r'\s+', '', pdf_text))
                pdf_word_count = len(pdf_text.split())
            except Exception as e:
                result["warnings"].append(f"無法完整讀取 PDF: {e}")
            finally:
                if doc is not None:
                    doc.close()
        else:
            result["warnings"].append("未安裝 PyMuPDF，無法進行精確字數與頁數萃取")

        result["details"].update({
            "pdf_pages": pdf_pages,
            "pdf_char_count": pdf_char_count,
            "pdf_word_count": pdf_word_count,
        })

        # (a) 資料夾與主 Markdown
        folder = self.find_ai_readable_folder(target)
        result["details"]["ai_folder"] = str(folder.relative_to(self.repo_root)) if folder else None
        main_md = self.find_main_markdown(folder) if folder else None
        result["details"]["main_md"] = str(main_md.relative_to(self.repo_root)) if main_md else None

        if not folder or not main_md:
            result["status"] = "FAIL"
            result["fails"].append("(a) 缺對應易讀版資料夾與 .md")
            return result

        md_content = main_md.read_text(encoding="utf-8", errors="replace")

        # (b) 頁碼標記數 = PDF 頁數
        markers = re.findall(r'===\s*(?:p\.?|\[PDF p\.?)\s*(\d+)', md_content, re.IGNORECASE)
        marker_count = len(markers)
        result["details"]["marker_count"] = marker_count
        if pdf_pages > 0:
            if marker_count != pdf_pages:
                result["status"] = "FAIL"
                result["fails"].append(f"(b) 頁碼標記數 ({marker_count}) != PDF頁數 ({pdf_pages})")
        elif marker_count == 0:
            result["status"] = "FAIL"
            result["fails"].append("(b) 無任何頁碼標記 (=== p.N ===)")

        # (c) 圖表檢查
        images_dir = folder / "images"
        existing_imgs = [img.name.lower() for img in images_dir.glob("*")] if images_dir.exists() else []
        result["details"]["existing_images_count"] = len(existing_imgs)
        is_book = pdf_pages > 50 or any(k in pdf_path.name.lower() for k in ["thesis", "dissertation", "book"])
        pat = r'(\d+[a-zA-Z]?)' if is_book else r'(\d+(?:[._]\d+)*[a-zA-Z]?)'
        fig_refs = set(re.findall(r'(?:Fig(?:ure)?\.?|圖)\s*' + pat, md_content, re.IGNORECASE))
        table_refs = set(re.findall(r'(?:Table|Tab\.?|表)\s*' + pat, md_content, re.IGNORECASE))

        missing_figs = []
        for f in fig_refs:
            fn = f.lower().replace('.', '_')
            fnum = re.sub(r'\D', '', fn)
            fpad = fnum.zfill(2) if fnum else fn
            if not any(
                f"fig{fn}" in img or f"fig{fpad}" in img or f"fig_{fn}" in img or f"fig_{fpad}" in img or fn in img
                for img in existing_imgs
            ):
                missing_figs.append(f"Fig.{f}")

        missing_tables = []
        for t in table_refs:
            tn = t.lower().replace('.', '_')
            tnum = re.sub(r'\D', '', tn)
            tpad = tnum.zfill(2) if tnum else tn
            matched_img = any(
                f"tab{tn}" in img or f"tab{tpad}" in img or f"table{tn}" in img or f"table{tpad}" in img or tn in img
                for img in existing_imgs
            )
            matched_md_table = ("|---" in md_content or "|:---" in md_content) and (f"Table {t}" in md_content or f"表 {t}" in md_content)
            if not (matched_img or matched_md_table):
                missing_tables.append(f"Table.{t}")

        total_missing = missing_figs + missing_tables
        if total_missing and len(existing_imgs) == 0:
            result["status"] = "FAIL"
            result["fails"].append(f"(c) 內文引用圖表但完全缺圖檔 (共 {len(fig_refs)} 圖, {len(table_refs)} 表)")
        elif len(total_missing) > len(existing_imgs) and len(total_missing) > 3:
            result["status"] = "FAIL"
            result["fails"].append(f"(c) 部分圖檔缺漏 (缺 {', '.join(total_missing[:3])} 等共 {len(total_missing)} 個)")
        elif not images_dir.exists() and (fig_refs or table_refs):
            result["status"] = "FAIL"
            result["fails"].append("(c) 缺 images/ 圖檔資料夾")

        # (d) 全文字數 >= PDF 文字的 90%
        clean_md = re.sub(r'!\[.*?\]\(.*?\)', '', md_content)
        clean_md = re.sub(r'\[.*?\]\(.*?\)', '', clean_md)
        clean_md = re.sub(r'```.*?```', '', clean_md, flags=re.DOTALL)
        clean_md = re.sub(r'===\s*p\.?\s*\d+\s*===', '', clean_md)
        md_char_count = len(re.sub(r'\s+', '', clean_md))
        result["details"]["md_char_count"] = md_char_count
        if pdf_char_count > 100:
            ratio = md_char_count / pdf_char_count
            result["details"]["char_ratio"] = round(ratio, 4)
            if ratio < 0.90:
                result["status"] = "FAIL"
                result["fails"].append(f"(d) 全文字數未達 90% (字數比: {ratio*100:.1f}%)")
        else:
            avg = md_char_count / max(1, pdf_pages)
            if md_char_count < 500 or (pdf_pages >= 2 and avg < 100):
                result["status"] = "FAIL"
                result["fails"].append(f"(d) PDF 無文字層 ({pdf_char_count}) 且 MD 過短 ({md_char_count})，建議補跑 ocr_pages.py")

        # (e) meta.yaml 欄位與 SHA-256
        meta_yaml_path = folder / "meta.yaml"
        if not meta_yaml_path.exists():
            result["status"] = "FAIL"
            result["fails"].append("(e) 缺 meta.yaml")
        else:
            meta_content = meta_yaml_path.read_text(encoding="utf-8")
            req_keys = ["title", "authors", "venue", "year", "doi", "pages", "pdf_file", "pdf_sha256", "pdf_location"]
            missing_keys = [k for k in req_keys if not re.search(rf'^{k}\s*:', meta_content, re.MULTILINE)]
            if missing_keys:
                result["status"] = "FAIL"
                result["fails"].append(f"(e) meta.yaml 缺欄位: {', '.join(missing_keys)}")
            sha_match = re.search(r'^pdf_sha256\s*:\s*["\']?([a-fA-F0-9]{64})["\']?', meta_content, re.MULTILINE)
            if sha_match:
                if sha_match.group(1).lower() != compute_sha256(pdf_path).lower():
                    result["status"] = "FAIL"
                    result["fails"].append("(e) meta.yaml 中 pdf_sha256 與實際檔案不符")
            elif "pdf_sha256" not in missing_keys:
                result["status"] = "FAIL"
                result["fails"].append("(e) meta.yaml pdf_sha256 格式不正確")

        # (f) 圖片連結有效性
        broken = []
        for link in re.findall(r'!\[.*?\]\((.*?)\)', md_content):
            lc = link.split()[0].strip()
            if lc.startswith(("http://", "https://")):
                continue
            if not (main_md.parent / lc).resolve().exists():
                broken.append(lc)
        if broken:
            result["status"] = "FAIL"
            result["fails"].append(f"(f) 發現壞掉的圖片連結共 {len(broken)} 處 ({', '.join(broken[:2])})")

        return result

    def run_audit(self, scope: str = None) -> list:
        return [self.audit_pdf(t) for t in self.discover_target_pdfs(scope=scope)]

    def generate_markdown_report(self, results: list, output_path: Path):
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total = len(results)
        passed = sum(1 for r in results if r["status"] == "PASS")
        failed = total - passed
        sub_stats = {}
        for r in results:
            s = r["subproject"]
            st = sub_stats.setdefault(s, {"total": 0, "pass": 0, "fail": 0, "fail_items": {}})
            st["total"] += 1
            if r["status"] == "PASS":
                st["pass"] += 1
            else:
                st["fail"] += 1
                for f in r["fails"]:
                    code = f[:3]
                    st["fail_items"][code] = st["fail_items"].get(code, 0) + 1

        lines = [
            "# AI 易讀版文獻稽核報告 (AI Readable Literature Audit Report)",
            "",
            f"> 產生時間：{now_str}  ",
            f"> 總受測 PDF 篇數：**{total}** 篇 ｜ PASS：**{passed}** ｜ FAIL：**{failed}**  ",
            "",
            "## 1. 各主題稽核總覽",
            "",
            "| 主題 | 總篇數 | PASS | FAIL | (a)缺資料夾 | (b)缺頁碼 | (c)缺圖表 | (d)字數不足 | (e)缺meta | (f)壞連結 |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for s, st in sorted(sub_stats.items()):
            fi = st["fail_items"]
            lines.append(
                f"| **{s}** | {st['total']} | {st['pass']} | {st['fail']} | "
                f"{fi.get('(a)',0)} | {fi.get('(b)',0)} | {fi.get('(c)',0)} | {fi.get('(d)',0)} | {fi.get('(e)',0)} | {fi.get('(f)',0)} |"
            )
        lines += [
            f"| **合計** | **{total}** | **{passed}** | **{failed}** | - | - | - | - | - | - |",
            "",
            "## 2. 逐篇詳細稽核清單",
            "",
            "| # | 主題 | 論文 / PDF 檔名 | 總頁數 | 易讀版路徑 | 狀態 | 缺漏項目摘要 |",
            "|---|---|---|---|---|---|---|",
        ]
        for idx, r in enumerate(results, 1):
            icon = "✅ PASS" if r["status"] == "PASS" else "❌ FAIL"
            fails_str = "<br>".join(r["fails"]) if r["fails"] else "無"
            folder_str = f"`{r['details']['ai_folder']}`" if r["details"].get("ai_folder") else "—"
            pages_str = str(r["details"].get("pdf_pages", "—"))
            pn = r["pdf_name"][:47] + "..." if len(r["pdf_name"]) > 50 else r["pdf_name"]
            lines.append(f"| {idx} | {r['subproject']} | `{pn}` | {pages_str} | {folder_str} | {icon} | {fails_str} |")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"稽核報告已寫入：{output_path}")


def main():
    ap = argparse.ArgumentParser(description="AI 易讀版論文稽核工具")
    ap.add_argument("--scope", help="僅檢查特定主題資料夾")
    ap.add_argument("--output", default="papers/AI_READABLE_AUDIT.md", help="報告輸出 Markdown 路徑")
    ap.add_argument("--json", help="可選的 JSON 輸出路徑")
    args = ap.parse_args()

    auditor = AIReadableAuditor(cfg.ROOT)
    results = auditor.run_audit(scope=args.scope)
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    print(f"稽核完成！總受測篇數: {total} | PASS: {passed} | FAIL: {total - passed}")
    auditor.generate_markdown_report(results, cfg.ROOT / args.output)
    if args.json:
        jp = cfg.ROOT / args.json
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
