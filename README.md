# Paper Library Kit — 給 AI Coding Agent 的零幻覺文獻知識庫與演進圖工具包

> **Stop letting AI agents hallucinate DOIs and burn tokens reading raw PDFs.**  
> A Git-native, verbatim-verified literature knowledge graph, PDF-to-Markdown pipeline, and proactive debugging hook for **Claude Code, Codex, Cursor, and Gemini/Perplexity workflows**.

這套工具包整理自實際研究專案（累積 500+ 篇論文與專書章節的實戰驗證），將「**Survey 找文獻 → PDF 轉 AI 易讀版 → 分級建卡防幻覺 → 論文關係網／演進圖 → 主動檢索與 Hook 提醒**」整合成任何研究領域都能一鍵套用的開源工作流。

---

## 為什麼需要這套工具？（Why This Exists）

傳統文獻管理工具（Zotero）是給人類看的，而一般的 RAG 向量庫常常在工程與學術研究上翻車：

| 常見痛點 | 本工具包的解法 |
|---|---|
| AI 做 Survey 時會編造不存在的 DOI | `lit_search.py verify` 直接拿輸出接 Crossref API 實查標題相似度 |
| AI 每次讀 PDF 燒掉數萬 Token、雙欄排版亂序 | `ingest_pdf.py` 轉成含 `=== p.N ===` 頁碼的平整 Markdown ＋自動切圖；原 PDF 封存本機不進 Git |
| AI 總結數據時偷換單位、把常識混充成論文寫的 | `cards_from_yaml.py` ＋ `check_core_tags.py` **逐字核對 `«原文引句»` 與數值單位相鄰**，找不到就拒絕寫入 |
| 論文越囤越多，不知道誰改善了誰、寫 Related Work 沒骨架 | `cite_audit.py` 四源核對＋`evo_graph.py` 編譯單檔互動演進圖 `evo_graph.html` |
| 除錯卡關時忘記自己其實存過解法論文 | `.claude/hooks/paper_hint.py` 在寫問題紀錄或同機制失敗 2 次時自動推送前 3 篇文獻 |

---

## 五階段工作流架構

```mermaid
flowchart LR
    S1["1. Survey 與找缺口\nlit_search / cite_chain / gap_scan"] --> S2["2. PDF 轉 AI 易讀版\ningest_pdf / ocr_pages / check_ai_readable"]
    S2 --> S3["3. 分級建卡與防幻覺\ncards_from_yaml / check_core_tags"]
    S3 --> S4["4. 論文關係網與演進圖\nbackfill_seed / cite_audit / evo_graph"]
    S4 --> S5["5. 檢索與主動 Hook 提醒\nfind_paper / paper_hint.py"]
```

---

## 5 分鐘快速開始（Quick Start）

### 1. Clone 與安裝依賴
```bash
git clone https://github.com/Debiddo0506/paper-library-kit.git
cd paper-library-kit
pip install -r requirements.txt
```
> 若要對純圖片掃描版 PDF 做 OCR，請額外安裝系統套件 `poppler-utils` 與 `tesseract-ocr`。  
> 若需高頻呼叫 OpenAlex API，可選設定環境變數 `OPENALEX_API_KEY`（勿寫入 Git）。

### 2. 設定你的研究領域
編輯 [`config/paper_config.yaml`](config/paper_config.yaml)：
- `project_name`：專案名稱
- `pdf_archive_dir_win` / `pdf_archive_dir_unix`：本機封存原始 PDF 的桌面資料夾
- `topics`：文獻主題分類資料夾
- `themes`：互動演進圖由上到下的泳道分類
- `vocab` & `aliases`：你領域的受控關鍵詞與中文別名

### 3. 一鍵初始化
```bash
python init_library.py
```
這會依 `config/paper_config.yaml` 建立 `papers/<topic>/ai_readable/00_CATALOG_INDEX.md`、本機 PDF 收件匣與 `.gitignore`。

### 4. 先看互動演進圖 Demo
直接執行下方指令生成 4 篇 Transformer 範例論文的互動演進圖，用瀏覽器打開 [`examples/demo_evo_graph.html`](examples/demo_evo_graph.html)：
```bash
python examples/demo_build.py
```

---

## 工具與 Prompt 完整對照表

### 工具鏈（`papers/tools/`）
| 階段 | 腳本 | 功能說明 |
|---|---|---|
| **1. Survey** | [`lit_search.py`](papers/tools/lit_search.py) | Crossref／OpenAlex 搜尋、DOI 驗真（`verify`）、參考文獻與被引用查詢、庫內查重 |
| | [`cite_chain.py`](papers/tools/cite_chain.py) | 從種子篇往回＋往前一層引用鏈展開候選文獻 |
| | [`gap_scan.py`](papers/tools/gap_scan.py) | 掃描 `docs/research_problems.md` 未解問題 × 論文庫覆蓋缺口 |
| **2. 轉換與稽核** | [`ingest_pdf.py`](papers/tools/ingest_pdf.py) | PDF → 雙欄 Markdown＋`=== p.N ===`＋自動切圖＋`meta.yaml`（SHA-256）＋搬移 PDF 封存 |
| | [`ocr_pages.py`](papers/tools/ocr_pages.py) | 對無文字層掃描頁補 Tesseract OCR |
| | [`check_ai_readable.py`](papers/tools/check_ai_readable.py) | 6 大項完整度稽核（資料夾／頁碼／圖表／字數≥90%／`meta.yaml`／圖檔連結） |
| **3. 建卡防幻覺** | [`cards_from_yaml.py`](papers/tools/cards_from_yaml.py) | 從 YAML 產生 `summary.md`、`triage.tsv`、`core_tags.tsv` 與索引（引句逐字核對才寫入） |
| | [`check_core_tags.py`](papers/tools/check_core_tags.py) | 檢查詞彙、問題編號、`relations` 必填、`key_numbers` 引句逐字存在＋數值單位相鄰 |
| | [`summary_from_resp.py`](papers/tools/summary_from_resp.py) | 將 AI 讀論文回覆轉為 `summary.md` |
| | [`meta_health.py`](papers/tools/meta_health.py) | OpenAlex 書目健檢與自動補 DOI |
| | [`retag_candidates.py`](papers/tools/retag_candidates.py) | 新增詞彙後掃全文找出補標候選篇 |
| | [`triage_apply.py`](papers/tools/triage_apply.py) | 套用刪除（`noise`）與合併重複（`dup_of`），留下 [`REDIRECTS.md`](papers/triage/REDIRECTS.md) |
| **4. 關係網／演進圖** | [`backfill_seed.py`](papers/tools/backfill_seed.py) | 拆批（≤ 25 篇/份）派工補填 `relations` / 標籤並 `merge` 寫回 |
| | [`rel_context.py`](papers/tools/rel_context.py) | 抽出正文 `[refN]` 引用上下文句子，判斷 `builds_on`／`improves`／`tradeoff` |
| | [`check_relations.py`](papers/tools/check_relations.py) | 檢查指向篇第一作者姓氏是否出現在參考文獻與對應 `[refN]` |
| | [`cite_audit.py`](papers/tools/cite_audit.py) | 四源（人工關係 × 全文標題 × OpenAlex × 作者年份）交叉核對引用真偽 |
| | [`paper_graph.py`](papers/tools/paper_graph.py) | 建立雙向關係圖，提供多跳 `neighbors` 與最短 `path` |
| | [`evo_graph.py`](papers/tools/evo_graph.py) | 編譯單檔互動式技術演進圖 `papers/triage/evo_graph.html` |
| **5. 檢索與提醒** | [`find_paper.py`](papers/tools/find_paper.py) | 多訊號精準檢索（問題／詞彙／子題／中文別名／`--fulltext`／`neighbors`／`path`） |
| | [`paper_hint.py`](.claude/hooks/paper_hint.py) | Claude Code `PostToolUse` hook：寫問題或同機制失敗 2 次時自動附上前 3 篇 |

### 可複製 Prompt 範本（`prompts/`）
- [`00_AGENT_LITERATURE_RULES.md`](prompts/00_AGENT_LITERATURE_RULES.md)：讀文獻防幻覺鐵律（路徑＋行號＋頁碼＋≤25 字短引用＋`【原文】/【推論】/【一般經驗】`三分法＋自檢表）
- [`01_CLAUDE_SYSTEM_PROMPT.md`](prompts/01_CLAUDE_SYSTEM_PROMPT.md)：主導 AI 系統設置與省 Token 原則
- [`02_PROMPT_SURVEY_AND_GAP.md`](prompts/02_PROMPT_SURVEY_AND_GAP.md)：Perplexity／Deep Research 廣度 Survey ＋ 依缺口補論文 Prompt
- [`03_PROMPT_TRIAGE_AND_CONVERT.md`](prompts/03_PROMPT_TRIAGE_AND_CONVERT.md)：既有論文清倉分級 ＋ PDF 轉換／OCR 指令
- [`04_PROMPT_CARDS_AND_TAGS.md`](prompts/04_PROMPT_CARDS_AND_TAGS.md)：讓 AI 寫 `cards_bN.yaml` 並通過逐字檢查的 Prompt
- [`05_PROMPT_RELATION_NETWORK.md`](prompts/05_PROMPT_RELATION_NETWORK.md)：建立關係網、四源引用核對與編譯演進圖 Prompt

---

## 測試（Tests）

```bash
python -m unittest discover -s tests -v
```

## 授權（License）

MIT License — 歡迎 Fork 並依你的研究領域客製化使用。**請注意切勿將受版權保護的論文原始 PDF 推送到公開 GitHub repository。**
