#!/usr/bin/env python3
"""一鍵初始化論文庫資料夾與索引骨架（依 config/paper_config.yaml）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "papers" / "tools"))
import lib_config as cfg  # noqa: E402


INDEX_HEADER = """# {topic} AI 易讀版文獻總索引

> **文獻總數**：0 篇

| ID | 作者與年份 | 核心技術分類 | 關鍵亮點 | 全文 | 圖庫 |
|---|---|---|---|---|---|
"""


def main():
    topics = cfg.topics()
    archive = cfg.pdf_archive_dir()
    print(f"專案名稱：{cfg.project_name()}")
    print(f"主題資料夾：{', '.join(topics)}")
    print(f"本機 PDF 封存位置：{archive}")

    for t in topics:
        ai_dir = ROOT / "papers" / t / "ai_readable"
        ai_dir.mkdir(parents=True, exist_ok=True)
        idx = ai_dir / "00_CATALOG_INDEX.md"
        if not idx.exists():
            idx.write_text(INDEX_HEADER.format(topic=t), encoding="utf-8")
            print(f"  + 建立 {idx.relative_to(ROOT)}")
        readme = ROOT / "papers" / t / "README.md"
        if not readme.exists():
            readme.write_text(
                f"# {t} 參考文獻\n\n- 總索引：[`ai_readable/00_CATALOG_INDEX.md`](ai_readable/00_CATALOG_INDEX.md)\n",
                encoding="utf-8",
            )
            print(f"  + 建立 {readme.relative_to(ROOT)}")

    for sub in ("inbox", "wanted_batch1"):
        (archive / sub).mkdir(parents=True, exist_ok=True)
    for t in topics:
        (archive / t / "pdf").mkdir(parents=True, exist_ok=True)

    gitkeep_ignore = ROOT / ".gitignore"
    ignore_lines = [
        "# 原始 PDF 不進 Git（封存於本機桌面資料夾）",
        "*.pdf",
        "papers/**/pages/",
        "__pycache__/",
        ".cache/",
    ]
    if not gitkeep_ignore.exists():
        gitkeep_ignore.write_text("\n".join(ignore_lines) + "\n", encoding="utf-8")
        print("  + 建立 .gitignore")

    print("\n初始化完成！下一步：")
    print("  1. 確認 config/paper_config.yaml 裡的 topics、vocab、aliases、themes")
    print("  2. 編輯 docs/research_problems.md 填入你的研究核心問題")
    print("  3. 依 prompts/02_PROMPT_SURVEY_AND_GAP.md 開始 Survey 與建庫")


if __name__ == "__main__":
    main()
