# 階段 2–3：PDF 轉換與既有多篇文獻分級 Prompt

---

## 一、PDF 轉 AI 易讀版標準指令（本機執行）

1. 把下載好的 PDF 放進本機封存目錄下的 `wanted_batchN/`（或 `inbox/`），檔名不限。
2. 準備好 `papers/triage/ingest_bN.tsv`（可參考 `ingest_template.tsv`）。
3. 先做 dry-run 檢查 DOI 與標題對應：
   ```bash
   python papers/tools/ingest_pdf.py --map papers/triage/ingest_bN.tsv --src wanted_batchN --dry-run
   ```
4. 確認全部對上後正式轉換（自動產 `.md`、`=== p.N ===`、`images/` 切圖、`meta.yaml`，並把 PDF 搬到 `<封存根>/<topic>/pdf/`、更新 `PDF_MANIFEST.csv`）：
   ```bash
   python papers/tools/ingest_pdf.py --map papers/triage/ingest_bN.tsv --src wanted_batchN
   ```
5. 執行 6 大項完整度稽核：
   ```bash
   python papers/tools/check_ai_readable.py
   ```
6. 若稽核報 `(d) PDF 無文字層`（掃描版 PDF），用 `ocr_pages.py` 補 OCR：
   ```bash
   python papers/tools/ocr_pages.py <PDF路徑> <ai_readable/*.md路徑>
   ```
7. 書目健檢與自動補 DOI：
   ```bash
   python papers/tools/meta_health.py
   python papers/tools/meta_health.py --apply
   ```

---

## 二、既有大量論文庫「分級清倉」Prompt（產出 `triage.tsv`）

> **使用時機**：你原本就囤了幾十到上百篇論文，想一次分出 `core` / `background` / `noise`，清掉無關雜訊與重複收錄。

```markdown
請依照 `papers/triage/TRIAGE_SPEC.md` 與 `config/paper_config.yaml`，將 `papers/*/ai_readable/` 底下的所有論文逐篇分級。

【做法（省 token 原則）】
- 每篇只讀 `summary.md`（若有）＋全文 `.md` 的 Abstract、Introduction 末段、Conclusion，不必全文精讀，並記下行號作為 `evidence`。
- 三級判準：
  - `core`：本研究的方法推導、實驗對標或除錯會直接用到
  - `background`：實作用不到，但寫論文導論／Related Work 會引用
  - `noise`：兩者都用不到，或與另一篇完全重複收錄（填 `dup_of`）
- **拿不準的一律標 `background` 並在 `note` 寫 `?`＋原因，寧可留不要誤刪。**

【產出要求】
1. 完整的 TSV 區塊（欄位：`id\tpath\tyear\ttitle_short\ttier\tblocks\tprocess_v\treason\tevidence\tdup_of\tnote`，Tab 分隔，一篇不能漏）。
2. 各主題資料夾 × tier 的篇數統計表。
3. `noise` 候選清單（另列一表，附一句淘汰理由，讓我勾選確認後再用 `triage_apply.py` 移除）。
4. 疑似重複收錄的配對（例如同一篇的會議版與期刊版）。
```
