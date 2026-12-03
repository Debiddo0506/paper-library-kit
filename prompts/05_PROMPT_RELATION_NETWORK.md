# 階段 4：論文關係網（演進圖／知識網路）建置與查核 Prompt

這套流程把孤立的論文連成「誰建立在誰之上、誰改善了誰、誰跟誰做 trade-off」的知識網路，並編譯出互動式網頁 `evo_graph.html` 與多跳檢索圖。

---

## 步驟 1：分批補填 `relations`（給輔助 AI 的關係網工單）

先執行工具把還沒填關係的論文拆批（每份 ≤ 25 篇），並自動附上引文線索與正文引用上下文：
```bash
python papers/tools/cite_audit.py --offline   # 若有快取／網路可跑不加 --offline
python papers/tools/backfill_seed.py rel --size 25
python papers/tools/rel_context.py --tsv papers/triage/backfill/rel_<topic>_01.tsv > /tmp/rel_ctx.txt
```

把 `/tmp/rel_ctx.txt` 與 `rel_<topic>_01.tsv` 交給 AI，貼上以下 Prompt：

```markdown
請完成 `papers/triage/backfill/rel_<topic>_01.tsv`（共 ≤ 25 篇）的 `proposed_relations` 欄位，補齊論文庫關係網。

【欄位參考】
- `cites_in_lib` / `cited_by_in_lib` 是程式比對出的庫內引用線索，可直接參考上下文輸出（`rel_context`）。
- 針對每一列，請打開該篇 `path` 下的全文 `.md`，看正文如何引用庫內其他論文。

【填寫規則】
1. 關係類型只有三種：
   - `builds_on:<對方ID>[出處]`：沿用對方的理論、架構、公式或基準模型
   - `improves:<對方ID>[出處]`：明確指出對方的缺點並提出改善／超越（附 §／Fig／Table／refN）
   - `tradeoff:<對方ID>[出處]`：與對方屬於平行方案或實驗指標對比（例如 Table II benchmark）
2. 只有在該篇**真的引用或實質討論**了對方時才寫；多條用 `;` 分隔。
3. 若該篇是早期開山作、或庫內確實沒有相關前人／對標文獻，填 `none[理由]`（例如 `none[2005年早於庫內其餘同主題文獻]`）。
4. 輸出格式：回傳完整 TSV 區塊（含表頭，填好 `proposed_relations` 與 `note` 欄）。
```

回收後執行寫回與驗收：
```bash
python papers/tools/backfill_seed.py merge papers/triage/backfill/rel_<topic>_01.tsv
python papers/tools/check_relations.py
python papers/tools/check_core_tags.py papers/triage/core_tags.tsv
```

---

## 步驟 2：四源交叉引用查核（抓出漏連或誤連）

```bash
python papers/tools/cite_audit.py
```
這會比對 **H（人工關係）× T（全文標題）× O（OpenAlex）× Y（作者年份）**，把需要人工／AI 確認的列輸出到 `papers/triage/cite_review.tsv`。用以下 Prompt 讓 AI 快速核對：

```markdown
請核對 `papers/triage/cite_review.tsv` 的每一列，判斷：A（`A_path` 下的全文 `.md`，不是 `summary.md`）的參考文獻段裡，是否真的引用了 B（`B_title`, `B_year`, `B_author`）。

【做法】
1. 打開 `A_path` 下的全文 `.md` 搜尋 References／Bibliography 段；`hint_ref` 與 `hint_line` 只是程式猜測的線索，務必回原文確認。
2. 標題可能有縮寫、斷字或會議版／期刊版差異：只要是「同一作者同一作品」就算「是」，在 `note` 註明 `版本不同` 或 `標題縮寫`。
3. 若該列 `H` 欄不是空的（人工標過關係），除了答是否引用，若未引用請在 `note` 寫正文是否有討論 B 的方法。

【回覆格式】
只輸出一個 TSV 區塊，欄位為：`n\tanswer\tref_no\tnote`
- `n`：對應原檔 `n` 欄，一列都不能少
- `answer`：只能填 `是`、`否` 或 `不確定`
- `ref_no`：填引用編號（例如 `[24]` 寫 `24`；無編號寫 `-`）
- `note`：簡短說明（≤ 30 字）
```

把 AI 回覆存成 `resp_cite.md` 後執行：
```bash
python papers/tools/cite_audit.py --merge resp_cite.md
```

---

## 步驟 3：檢查並編譯互動式「技術演進圖」

```bash
python papers/tools/evo_graph.py check
python papers/tools/evo_graph.py build
```
用瀏覽器打開 `papers/triage/evo_graph.html`，即可看到：
- 依你自訂泳道（`config/paper_config.yaml` `themes`）與年份排列的時間軸
- 彩色演進連線（`builds_on` / `improves` / `tradeoff`）＋淡灰引用線
- 點擊任一篇可展開 **2 層上下游**、**完整演進鏈（可直接複製進論文 Related Work）**、關鍵數字與原文引句！
- 平時 AI 也能直接用 CLI 查詢：
  ```bash
  python papers/tools/find_paper.py neighbors <ID> --depth 2
  python papers/tools/find_paper.py path <起點ID> <終點ID>
  ```
