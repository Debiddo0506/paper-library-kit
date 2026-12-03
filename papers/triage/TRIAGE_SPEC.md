# 論文分級規格 (TRIAGE_SPEC)

> 用途：把收進來的文獻分成 `core`／`background`／`noise` 三級，避免雜訊浪費 AI token，同時保留寫論文用的背景文獻。

## 1. 三級定義

| tier | 定義 | 處理方式 |
|---|---|---|
| `core` | **研究設計、演算法推導或除錯會直接用到**：架構、方法、公式、量測／實驗數據能直接拿來改進本作或作為核心比較基準 | 保留全文、建立 `summary.md` 與 `core_tags.tsv` 完整標籤＋原文引句＋關係網 |
| `background` | 設計／實作不一定直接套用，但**寫論文導論或 Related Work 會引**（領域綜述、相關競品、經典教科書章節） | 保留全文與 `triage.tsv` 紀錄；可選填關係網以便演進圖呈現脈絡 |
| `noise` | **兩者都用不到**（與本題無關的應用／條件、重複收錄、僅有 1 頁廣告或資訊過時且無引用價值） | 列出候選清單給人工勾選；確認後用 `triage_apply.py` 從 repo 移除易讀版並留 `REDIRECTS.md` |

拿不準的一律標 `background` 並在 `note` 寫 `?`＋原因，**寧可留、不要誤刪**。

## 2. `triage.tsv` 欄位（Tab 分隔、UTF-8）

| 欄 | 說明 |
|---|---|
| `id` | 庫內唯一編號（例 `P01`、`A01`、`S01`，或 `<作者>_<年>_<短名>`） |
| `path` | 相對專案根目錄的資料夾路徑（例 `papers/algorithms/ai_readable/A01_...`） |
| `year` | 出版年份 |
| `title_short` | ≤ 10 個英文字的短標題 |
| `tier` | `core` / `background` / `noise` |
| `blocks` | 技術子模組／主題標籤，用 `;` 分隔（對應 `config/paper_config.yaml` 的 `themes`） |
| `process_v` | 實驗條件／製程／資料集／平台規模（不明寫 `?`） |
| `reason` | ≤ 35 字中文：為什麼屬於這一級（`core` 寫出具體可用之處） |
| `evidence` | 依據出處：`summary.md:L12` 或全文檔名與行號 |
| `dup_of` | 若與另一篇重複收錄，填保留方的 `id`；否則留空 |
| `note` | 拿不準寫 `?`＋原因 |

## 3. `core_tags.tsv` 欄位（Tab 分隔、UTF-8）

| 欄 | 說明 |
|---|---|
| `id` | 對應 `triage.tsv` 的 `id` |
| `symptoms` | 受控詞彙（`config/paper_config.yaml` 的 `vocab`），用 `;` 分隔 |
| `problems` | 對應 `docs/research_problems.md` 的問題編號（例 `SYS-P01`），無則寫 `-` |
| `key_numbers` | 格式：`數值 單位 @ 條件 [§/Fig/Table/p.N] «原文逐字引句»`；多條用 `; ` 分隔 |
| `relations` | 關係網必填：`builds_on:<id>[出處]`／`improves:<id>[出處]`／`tradeoff:<id>[出處]`，庫內確無相關篇寫 `none[理由]` |
| `core_a` | 核心度 0–3（3＝直接核心方法/對標；2＝重要參考；1＝局部可用；0＝僅背景） |
| `core_a_reason` | 一句中文說明為什麼給這個核心度 |
| `evidence` | 全文檔名起訖行號與 `summary.md` 行號（例 `A01_xxx.md:45-120;summary.md:14-20`） |
| `batch` | 入庫批次（例 `B1#01`） |
