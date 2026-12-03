# 階段 3：建卡與標籤入庫 Prompt（防幻覺 YAML → `cards_from_yaml.py`）

> **核心設計**：不要叫 AI 手寫散落各處的 `summary.md` 和 TSV！讓 AI 寫一份結構化的 `cards_bN.yaml`，再用 `cards_from_yaml.py` 自動產生 `summary.md`、`triage.tsv`、`core_tags.tsv` 與索引——**程式會逐字比對每條原文引句，找不到就拒絕寫入！**

---

## Prompt：請 AI 為新入庫批次寫 `cards_bN.yaml`

```markdown
請為 `papers/triage/ingest_bN.tsv` 這批已轉成 AI 易讀版的論文，撰寫卡片檔 `papers/triage/cards_bN.yaml`（格式參考 `papers/triage/cards_template.yaml`）。

【必讀參考檔】
- `config/paper_config.yaml`（確認可用的 `vocab` 詞彙與 `themes`／`blocks` 名稱）
- `docs/research_problems.md`（確認研究問題編號，如 `SYS-P01`）
- `papers/triage/triage.tsv`（查詢庫內現有論文 ID，用來填寫 `relations`）

【嚴格規範（每條都會被腳本檢查，違反會報錯）】
1. **symptoms**：只能使用 `config/paper_config.yaml` `vocab` 裡的詞彙（分號分隔）；不夠用不要自創，在回覆最後另列「建議新增詞彙」。
2. **problems**：填入真正對應的 `docs/research_problems.md` 問題編號；沒有則寫 `-`。
3. **relations（關係網必填，不可留空或 `-`）**：
   - 先讀每篇易讀版 `.md` 的正文與 References 段，檢查是否與庫內既有論文相關。
   - 格式：`builds_on:<id>[§/Fig/ref出處]`、`improves:<id>[出處]`、`tradeoff:<id>[出處]`，多條用 `;` 分隔。
   - 確實庫內沒有任何相關篇時，寫 `none[具體理由，例如本領域最早基線，參考文獻均早於庫內收錄]`。
4. **kn（key_numbers）引句防幻覺規則**：
   - 每條格式：
     - `v`: `"數值 單位 @ 條件 [§/Fig/Table]"`（注意數值與單位必須在原文相鄰出現，不可跨句拼湊）
     - `src`: `"Fig.3"` 或 `"§4.2"` 或 `"Table 2"`
     - `q`: `"從易讀版 .md 逐字複製的原文英文句子"`（不要自己改寫、不要帶 LaTeX 圖片註解）
5. **use / infer 分離**：
   - `use`：只寫【原文】明確證實對本研究有何用處（附 `p.N` 或 `§N`）。
   - `infer`：明確標註【推論】，說明從原文如何延伸到本研究。

【寫完後必跑驗證】
1. 產生卡片並寫入總表：
   `python papers/tools/cards_from_yaml.py papers/triage/cards_bN.yaml --ingest papers/triage/ingest_bN.tsv --source wanted_batchN`
2. 執行防幻覺全庫檢查（詞彙、問題編號、引句逐字存在、數值單位相鄰、行號範圍）：
   `python papers/tools/check_core_tags.py papers/triage/core_tags.tsv`
3. 確認輸出最後為 `錯誤統計：無` 才算完成。
```
