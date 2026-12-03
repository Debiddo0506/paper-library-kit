# 研究核心問題與解法紀錄 (Research Problems)

> 本檔案用來記錄研究中遇到的關鍵瓶頸、卡關問題與文獻對照；`gap_scan.py`、`find_paper.py`、`check_core_tags.py` 與 `paper_hint.py` 會直接讀取這裡的 `### <ID>` 標題。
> 標題格式：`### <分類縮寫>-P<兩位數> <問題簡述>（狀態：未解｜處理中｜已解）`

## 範例分類（請依你的研究主題替換）

### SYS-P01 範例問題：高負載下推論延遲或記憶體超出預算（未解）
- **現象**：當輸入序列超過 4K 時，記憶體佔用線性膨脹且延遲增加 3 倍。
- **可能機制**：`scalability`、`memory-footprint`、`latency-overhead`
- **文獻對照**：（建庫後用 `python papers/tools/find_paper.py search SYS-P01` 或寫本段時由 `paper_hint.py` 自動提示）
- **目前狀態**：未解
