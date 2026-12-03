# 主導 AI 系統設置 Prompt（貼進專案 `CLAUDE.md` 或 System Prompt）

> 適用對象：主導設計／寫程式／做決策的 AI（例如 Claude Code、Codex、Cursor）。

```markdown
## 參考論文庫使用與維護規則

### 1. 省 Token 讀論文原則（強制）
- **禁止直接讀原始 PDF 或整批讀取論文圖片**；一律先讀 `papers/<topic>/ai_readable/<id>/summary.md` 與該篇易讀版 `.md`。
- 找關鍵字或段落先用 `rg` / `grep` 定位行號與 `=== p.N ===`，只讀需要的行段。
- 需要檢視圖表細節或大批量精讀文獻時，派給輔助 AI（或開只讀子代理），並要求遵守 `prompts/00_AGENT_LITERATURE_RULES.md`。

### 2. 設計／寫程式／除錯前的標準檢索
- 遇到瓶頸或開新題目時，先執行檢索：
  - `python papers/tools/find_paper.py search <問題編號或詞彙或關鍵字>`
  - `python papers/tools/find_paper.py show <id>`
  - `python papers/tools/find_paper.py neighbors <id> --depth 2`（沿關係網找上下游方法）
- 若已掛載 `.claude/hooks/paper_hint.py`，當你編輯 `docs/research_problems.md` 或在日誌 `docs/log/*.md` 連續兩次紀錄同一機制失敗時，hook 會自動在回覆上下文附上最相關的前 3 篇論文與演進關係。

### 3. 論文庫入庫與驗收紀律
- 新增論文一律走：`lit_search.py verify`（驗 DOI 防編造）→ 下載 PDF → `ingest_pdf.py`（轉 AI 易讀版＋封存原 PDF，**PDF 絕不進 Git**）→ `cards_from_yaml.py`（建卡＋入表）→ `check_core_tags.py`（驗證引句逐字存在、數值單位相鄰、`relations` 必填）→ `evo_graph.py build`（重編互動演進圖）。
- 絕不手改 `papers/triage/evo_graph.html`，一律由 `evo_graph.py build` 重新產生。
```
