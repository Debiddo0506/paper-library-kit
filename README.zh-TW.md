# Paper Library Kit — 給 AI Coding Agent 的零幻覺文獻知識庫與演進圖工具包

> [English README](README.md) ｜ **繁體中文說明（本頁）** ｜ [互動演進圖線上 Demo](https://debiddo0506.github.io/paper-library-kit/)

**別再讓 AI 編造假 DOI、或每次開工就讀幾十 MB 的原始 PDF 燒光 Token。**  
這套工具包將「**Survey 找文獻 → PDF 轉 AI 易讀版 → 分級建卡防幻覺 → 論文關係網／演進圖 → 主動檢索與 Hook 提醒**」整合成 Git 原生、可驗證、低 Token 消耗的開源工作流，支援 **Claude Code、Codex、Cursor、Gemini 與 Perplexity**。

---

![示範：編造的引句被擋下，真正的原文逐字引句通過](assets/demo/demo.gif)

## 為什麼需要這套工具？

| 常見痛點 | 本工具包的解法 |
|---|---|
| AI 做 Survey 時會編造不存在的 DOI | `plk verify` 直接拿輸出接 Crossref API 實查標題相似度 |
| AI 每次讀 PDF 燒掉數萬 Token、雙欄排版亂序 | `plk ingest` 轉成含 `=== p.N ===` 頁碼的平整 Markdown＋自動切圖；原 PDF 封存本機不進 Git |
| AI 總結數據時偷換單位、把常識混充成論文寫的 | `plk cards` ＋ `plk check` **逐字核對 `«原文引句»` 與數值單位相鄰**，找不到就拒絕寫入 |
| 論文越囤越多，不知道誰改善了誰、寫 Related Work 沒骨架 | `plk cites` 四源核對＋`plk graph build` 編譯單檔互動演進圖 `evo_graph.html` |
| 除錯卡關時忘記自己其實存過解法論文 | `.claude/hooks/paper_hint.py` 在寫問題紀錄或同機制失敗 2 次時自動推送前 3 篇文獻 |

---

## 5 分鐘快速開始

### 方式 A：30 秒免 PDF 試玩 16 篇真實 AI Agent / RAG 論文 Demo
```bash
pip install paper-library-kit
plk demo                    # 自動建立範例知識庫＋互動演化圖（亦支援 plk mcp --demo）
```

### 方式 B：從 PyPI 安裝建立自己的論文庫
```bash
pip install "paper-library-kit[all]"   # 或只裝核心 CLI：pip install paper-library-kit
plk init ./my-research --preset analog_power --agents all  # 支援 ml_llm / analog_power / bioinfo 與 Cursor/Windsurf/Codex
cd my-research
plk import-bib refs.bib                # 匯入現有 Zotero / Overleaf .bib 書目
plk ingest --arxiv 2310.06770          # 或直接抓 arXiv PDF 與書目（支援 --lang en 切換全英文輸出）
```

### 方式 C：直接用 `uvx` 啟動 MCP Server（免手動 Clone）
已登錄至 Official MCP Registry（`io.github.Debiddo0506/paper-library-kit`）與 [Glama MCP Servers](https://glama.ai/mcp/servers/Debiddo0506/paper-library-kit)：
```bash
uvx --from "paper-library-kit[mcp]" plk mcp --demo
# 或指定自己的研究專案目錄：
uvx --from "paper-library-kit[mcp]" plk mcp --project-dir /absolute/path/to/my-research
```

---

## 五階段工作流與對應工具／Prompt

| 階段 | `plk` 指令（或 `papers/tools/*.py`） | 對應 Prompt（繁中 / EN） |
|---|---|---|
| **1. Survey 與找缺口** | `plk lit`、`plk verify`、`plk chain`、`plk gap`、`plk import-bib` | [`prompts/02_PROMPT_SURVEY_AND_GAP.md`](prompts/02_PROMPT_SURVEY_AND_GAP.md) |
| **2. PDF 轉 AI 易讀版** | `plk ingest`、`plk ocr`、`plk audit-pdfs` | [`prompts/03_PROMPT_TRIAGE_AND_CONVERT.md`](prompts/03_PROMPT_TRIAGE_AND_CONVERT.md) |
| **3. 分級建卡防幻覺** | `plk quote-find`、`plk cards`、`plk check`、`plk meta-health` | [`prompts/04_PROMPT_CARDS_AND_TAGS.md`](prompts/04_PROMPT_CARDS_AND_TAGS.md)<br>＋[`prompts/adapters/`](prompts/adapters/)＋[`config/presets/`](config/presets/) |
| **4. 關係網、演進圖與匯出** | `plk backfill`、`plk cites`、`plk graph`、`plk export-obsidian` | [`prompts/05_PROMPT_RELATION_NETWORK.md`](prompts/05_PROMPT_RELATION_NETWORK.md) |
| **5. 檢索與主動提醒** | `plk search`（含 BM25 `--fulltext`）、`plk show`、`plk neighbors`、`plk path`、`plk mcp` | [`prompts/01_CLAUDE_SYSTEM_PROMPT.md`](prompts/01_CLAUDE_SYSTEM_PROMPT.md) |

---

## 測試與貢獻

```bash
python -m unittest discover -s tests -v
```

歡迎前往瀏覽 [開放認領的 `good first issue`](https://github.com/Debiddo0506/paper-library-kit/issues?q=is%3Aopen+label%3A%22good+first+issue%22)，或參考 [`ROADMAP.md`](ROADMAP.md) 與 [`CONTRIBUTING.md`](CONTRIBUTING.md)。  
**授權**：MIT License（切勿將受版權保護的論文原始 PDF 推送到公開 GitHub）。
