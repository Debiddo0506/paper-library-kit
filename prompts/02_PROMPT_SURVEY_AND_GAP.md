# 階段 1：Survey 與找缺口 Prompt 範本

包含兩組常用 Survey Prompt：**A. 外部廣度 Survey（給 Perplexity / Deep Research / 搜尋型 AI）** 與 **B. 針對缺口補齊（給具 Repo 讀取權限的輔助 AI）**。

---

## Prompt A：外部廣度 Survey（Perplexity / Deep Research）

> **使用時機**：剛開新題目需要做 SOTA 比較表，或針對某個卡關機制做近 5 年文獻掃描。
> **防幻覺關鍵**：收到回覆存成 `survey_raw.md` 後，立刻執行 `python papers/tools/lit_search.py verify survey_raw.md`，任何標 `DOI 錯` 或 `標題不太合` 的列整列作廢！

```markdown
你是我研究團隊的文獻調研助理。

【研究主題與系統背景】
<在這裡填寫你的研究主題、核心指標、目標平台／製程／資料集、要比較什麼>

【本次任務】
請針對以下 3 個子題做文獻調查（優先近 5–8 年頂會／頂刊，例如 <填寫你領域的頂會期刊，如 NeurIPS/ICML/CVPR 或 ISSCC/JSSC/TPEL>；開山經典可放更早）：
1. <子題 1，例如：SOTA 架構總表與關鍵指標比較>
2. <子題 2，例如：針對某個瓶頸機制的解法比較>
3. <子題 3，例如：可驗證／可重複的消融或失敗模式分析>

【嚴格規則】
1. **每篇論文必須提供真實可查的 DOI（或 arXiv ID）**，禁止憑記憶編造 DOI；查不到確切 DOI 就寫「無 DOI（附官網連結）」，不准猜測。
2. 數值必須標明測試條件（資料集／負載／製程／硬體平台），不可將不同條件的數字直接並排比較而不註明。
3. 找不到近期相關研究就直接說該子題缺乏公開文獻，不要硬湊。

【輸出格式】
先給一張彙整比較表：
| # | 子題 | 第一作者 et al. | 年 | 標題 | 刊物/會議 | DOI | 核心做法與關鍵數字（含條件） | 對本研究的用處（1 句） | 優先度(高/中/低) |

表後附上：
- 各子題的技術演進脈絡摘要（誰改善了誰、各自 trade-off）
- 「查過但未列入」的 3–5 篇與排除原因
```

---

## Prompt B：依庫內缺口補找新論文（搭配 `gap_scan.py`＋`cite_chain.py`）

> **前置步驟**（在本機或主導 AI 執行）：
> 1. `python papers/tools/gap_scan.py`（找出問題無覆蓋、詞彙少於 2 篇的缺口）
> 2. `python papers/tools/cite_chain.py --top 50`（用種子篇做前後引用鏈展開）
> 3. 把上面兩份輸出貼給 AI，執行下列 Prompt 產出待下載清單 `wanted_batchN.md`（每批 ≤ 15 篇）。

```markdown
請根據以下 `gap_scan.py` 的論文庫缺口與 `cite_chain.py` 的引用鏈候選，為我規劃下一批（≤ 15 篇）待下載論文清單。

【缺口列表】
<貼上 gap_scan.py 輸出，或指定 G1/G2/G3...>

【規則】
1. 每個缺口挑 2–3 篇最切題的候選，總數 ≤ 15 篇，分「高／中／低」優先級。
2. 先對照 `papers/triage/triage.tsv` 或執行 `python papers/tools/find_paper.py search <關鍵字>` 確認庫裡尚未收錄（若已有類似篇，寫出庫內 ID 並跳過）。
3. 若你有網頁／API 查詢能力，可用 `python papers/tools/lit_search.py search "..." --src oa` 實查並確認 DOI 與被引用數；每篇都必須確認 DOI 真實存在。
4. 輸出成 `papers/triage/wanted_batchN.md` 格式表格：
   `| ID | 優先 | 第一作者 | 年 | 標題（短） | 刊物 | DOI | 為什麼要（指出哪個機制或數據能解決哪個缺口） |`
5. 同時輸出對應的 `papers/triage/ingest_bN.tsv`（欄位：`id\tfolder\tbatch\tdoi\tfirst_author\tyear\tvenue\ttitle`），資料夾命名規則為 `papers/<topic>/ai_readable/<ID>_<FirstAuthor>_<VenueYear>_<ShortTopic>`。
```
