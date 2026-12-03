# 參考論文 AI 易讀庫總索引

> **文獻封存與保存規範**：
> 為節省版本庫容量與維護著作權，**原始 PDF 檔案不進 Git repo**，統一封存於本機目錄（設定於 `config/paper_config.yaml`，清冊記錄在 [`PDF_MANIFEST.csv`](PDF_MANIFEST.csv)）。
> Repo 內部一律以 **AI 易讀版（`ai_readable/`）** 提供完整平整 Markdown 全文、頁碼標記（`=== p.N ===`）、高清切圖（`images/`）、書目（`meta.yaml`）與速覽卡片（`summary.md`）。

## 五階段工具鏈一覽

| 階段 | 工具 | 用途 |
|---|---|---|
| 1. Survey 與找缺口 | [`lit_search.py`](tools/lit_search.py) | Crossref／OpenAlex 搜尋、DOI 防編造驗真（`verify`）、參考文獻／被引用查詢、庫內查重 |
| | [`cite_chain.py`](tools/cite_chain.py) | 從種子篇（`core_a ≥ 3` 或 `--seeds`）往回＋往前一層引用鏈找新論文 |
| | [`gap_scan.py`](tools/gap_scan.py) | 比對 `docs/research_problems.md` 與論文庫，掃出無／弱覆蓋的研究問題與詞彙缺口 |
| 2. PDF 轉換與稽核 | [`ingest_pdf.py`](tools/ingest_pdf.py) | PDF → AI 易讀版 `.md`＋`=== p.N ===`＋自動切圖＋`meta.yaml`（SHA-256）＋搬移 PDF 封存 |
| | [`ocr_pages.py`](tools/ocr_pages.py) | 對無文字層之掃描頁補 Tesseract OCR |
| | [`check_ai_readable.py`](tools/check_ai_readable.py) | 6 大完整度稽核（資料夾／頁碼／圖表／字數／`meta.yaml`／圖檔連結），輸出 `AI_READABLE_AUDIT.md` |
| 3. 分級、建卡與驗證 | [`cards_from_yaml.py`](tools/cards_from_yaml.py) | 由手寫 YAML 產生 `summary.md`、`triage.tsv`、`core_tags.tsv` 與索引（引句逐字核對才寫檔） |
| | [`check_core_tags.py`](tools/check_core_tags.py) | 防幻覺驗證：檢查詞彙、問題編號、`relations` 出處、原文引句逐字存在、數值單位相鄰 |
| | [`summary_from_resp.py`](tools/summary_from_resp.py) | 將 AI 讀論文回覆轉成各篇 `summary.md` |
| | [`meta_health.py`](tools/meta_health.py) | 用 OpenAlex 健檢 `meta.yaml` 的標題／年份／作者／補 DOI |
| | [`retag_candidates.py`](tools/retag_candidates.py) | 新增詞彙後掃描全文找出補標候選篇 |
| | [`triage_apply.py`](tools/triage_apply.py) | 套用刪除（`noise`）與合併重複（`dup_of`），留下 [`triage/REDIRECTS.md`](triage/REDIRECTS.md) |
| 4. 論文關係網（演進圖） | [`backfill_seed.py`](tools/backfill_seed.py) | 依主題分批（≤ 25 篇）產生關係網／標籤補填派工單與 `merge` 寫回 |
| | [`rel_context.py`](tools/rel_context.py) | 抽出正文引用 `[refN]` 的上下文句子，判斷 `builds_on`／`improves`／`tradeoff` |
| | [`check_relations.py`](tools/check_relations.py) | 檢查 `relations` 指向篇的第一作者姓氏是否出現在參考文獻與對應 `[refN]` |
| | [`cite_audit.py`](tools/cite_audit.py) | 四源（人工關係 × 全文標題 × OpenAlex × 作者年份）交叉核對引用真偽 |
| | [`paper_graph.py`](tools/paper_graph.py) | 將關係與已核引用建為雙向圖，支援多跳鄰居與最短路徑查詢 |
| | [`evo_graph.py`](tools/evo_graph.py) | 編譯生成互動式技術演進圖網頁 `papers/triage/evo_graph.html` |
| 5. 檢索與主動提醒 | [`find_paper.py`](tools/find_paper.py) | 依問題編號、詞彙、方塊、中文別名、自由文字查最相關論文與關係網上下游 |
| | `.claude/hooks/paper_hint.py` | Claude Code hook：寫問題、建卡、或同機制失敗 2 次時自動提醒前 3 篇 |
