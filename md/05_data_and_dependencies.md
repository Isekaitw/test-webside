# 05 資料格式、傳遞與依賴

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[03 檔案職責](03_code_files.md)、[04 流程](04_workflows.md)

## 1. 官方 CSV（`ExamQandA_Csv.csv`）
- 來源：考選部「國家考試試題」開放資料集（data.gov.tw，資料集編號 170565）。`[搜尋]`
- 一列＝一份「科目試卷 × 類科組別」。**同一份試卷會因類科不同重複出現多列**（例如民國 115 年某場「法學知識與英文」在一個考試代碼下出現 61 列）。`[資料]`
- 共 67,368 列，民國 101～115 年。試題型態：申論題 34,749、混合題 16,612、測驗題 15,919、實地考試 88；備註「更正答案」6,786 列。`[資料]`
- **腳本寫死的欄位名稱（中文）：** `考試名稱`、`等級分類`、`類科組別`、`節次`、`科目全名`、`試題網址`、`測驗式試題答案網址`、`備註`、`考試代碼`、`類科代碼`、`考試年度`、`試題型態`。官方若改欄名，腳本會壞。CSV 的全部欄位名稱與確切欄數**未存檔**，僅確認以上欄位存在。`[程式碼]`
- 答案網址的 `t=S` 全部沒有備註、`t=M` 全部標「更正答案」。`[資料]`

### 網址參數與識別碼（容易混淆）
| 名稱 | 來源 | 例 | 意義 |
|---|---|---|---|
| `code` | 網址／`考試代碼` | 115080 | 一場考試（同一場考試含多個等級與科目） |
| `s` | 網址 | 0114 | 節次／科目代碼，與 `code` 合起來決定一份試卷 |
| `c` | 網址／`類科代碼` | 461 | 類科；同一份試卷不同類科只差這個參數 `[推測：內容相同，僅抽查]` |
| `t` | 網址 | Q／S／M | 試題／標準答案／更正後答案 |
| 試題代號 | 試卷首頁「代號：4401」 | 4401 | **不是** `s`。使用者手動下載的檔名（如 `115080_4401.pdf`）用的是試題代號 |

**試卷鍵（paper key）＝`{code}_{s}`**，如 `115080_0114`。腳本下載的檔名為 `{code}_{c}_{s}_{t}.pdf`。

## 2. 腳本輸出

### v0.4 內容去重補充（已合併至 parser-v0.4）

- `work/manifest.csv` 仍以官方 URL 為鍵；多個 URL 可以指向同一個 `work/pdf/sha256/<hash>.pdf`。
- 試題與答案 PDF 各自以 SHA-256 識別；只有兩者雜湊都相同，才共用同一份解析結果。
- 解析 JSON 的 `meta.sources[]` 保留所有官方考試／類科來源列；`meta.key` 是該內容配對的 canonical key。
- `site/data/index.json` 以 `source_keys[]` 將所有來源 key 對應到唯一網站試卷，並以 `sources[]` 保存完整官方來源列；exam catalog 依此保留所有類科。
- 年度 archive 內相同 PDF 只封存一次，manifest 仍逐 URL 保留紀錄。
- 詳細規則見 [23_content_hash_dedup.md](23_content_hash_dedup.md)。此設計已合併至 `parser-v0.4`（PR #16）；尚未重建完整題庫，也未合併至 `main` 或部署正式網站。


### `work/manifest.csv`
欄位：`url, file, sha256, bytes, downloaded_at, status`（`ok`／`failed`）。以網址為鍵。

### `work/cache/{key}_{試題雜湊8}_{答案雜湊8}_v{版本}.json`
就是 `build_paper` 的結果。**鍵由檔案內容雜湊與 `PARSER_VERSION` 決定**。

### `work/output/papers/{key}.json`（每份試卷）
- `meta`：`key, exam, level, year, subject, question_url, answer_url, question_sha256, answer_sha256, note, sources[]`。`sources[]` 保留所有對應的官方考試／類科來源列；頂層欄位代表 canonical 來源。`level` 取該組第一列，同一份試卷若在多個等級重複，只記第一個。
- `expected_count`、`parser_version`、`paper_flags[]`。
- `questions[]`：`n`（題號）、`stem`、`options[]`、`labels[]`（A～E）、`method`（切選項方法：`marker`／`marker_cluster`／`lines`／`lines_single`）、`flags[]`、`answer`（單一字母或 null）、`accepted_answers[]`（可接受答案；更正題可多個或 `["ALL"]`）、可選的 `answer_set`（複選題）、可選的 `passage`（短文）、失敗時的 `raw`（原始文字前 300 字）。
- 目前**沒有** `exp`（詳解）、`law`（法條）、`topic`（考點）欄位；網站原型的資料結構預留了這些位置的概念，但 JSON 尚未有。

### `work/output/review_list.csv`
欄位：`paper, question, severity, flags, stem_preview, options_preview, answer, exam, level, year, question_pdf_url, answer_pdf_url`。只列 REVIEW 與 CAUTION；REVIEW 在前。整份試卷層級的問題以題號「(整份試卷)」列出。沒有「在 PDF 第幾頁」欄位，也沒有「人工已確認」欄位。

### `work/output/summary.txt`
試卷數、題目數、五選項題數、OK／CAUTION／REVIEW 題數、解析版本。

### `work/verify_report.csv`
欄位：`paper, 類科A, 類科B, 試題檔相同, 答案檔相同`。

## 3. 網站資料與前端狀態

### 3.1 網站索引與題目 JSON

PR #2 分支的 site/data/index.json 每筆試卷包含 k、exam、level、year、n、subject、subject_id。183 份試卷正規化為一般「法學知識與英文」159 份，以及含原住民族行政及法規 24 份；原始科目文字仍保留。

題目 JSON 保留 n/s/o/a，可選 p/c，並預留／輸出分類欄位 topic_ids=[]、topic_status=unclassified、difficulty=unknown 及 scoring_status。只有單一正解的一般題可計分；特殊給分題不進一般練習統計。逐題 topic 標籤目前尚未人工驗證。

### 3.2 作答資料：main 與 PR #2

- main：localStorage 鍵 exam_v1，以 question ID 保存 box/due/w/r/last 等累計摘要；沒有逐次 attempt 或完整持久化 session。
- PR #2：新增 site/storage-v2.js，使用 exam_v2，包含 schema_version、question_state、attempts、sessions、legacy_summary、migration。首次遷移先備份原始 v1 字串至 exam_v1_backup，保留 v1 不刪除；舊累計不轉造為逐次事件。
- PR #2 的統計模組 site/learning-analytics.js 以 legacy baseline 加新 attempts 計算；進步曲線只呈現新事件期間。統計頁提供 JSON 匯出，但沒有雲端同步。

### 3.3 題目分類 sidecar

- site/data/taxonomy.json 保存官方命題大綱節點與 subject 適用範圍；英文無直接適用官方大綱時明確標記未找到，不自行創造官方考點。
- scripts/build_topic_review_queue.py 產生人工審核清單；scripts/split_topic_review_batches.py 按科目與題號分批；scripts/import_topic_annotations.py 驗證人工填寫 CSV 並輸出 JSONL sidecar。
- 匯入器不直接改寫正式題庫。只有後續明確整合並驗證的 verified 標籤才可用於知識點分析；目前未宣稱已有逐題 verified 標註。

### 3.4 特殊給分題分支邊界

PR #1 的 33 題多答案給分與 8 題全選項給分瀏覽專區仍是獨立未合併分支；PR #2 的一般計分保護會排除多個可接受答案的題目。不能把 PR #1 的瀏覽專區寫成 main 或 PR #2 已上線功能。

## 4. 依賴關係
```
ExamQandA_Csv.csv ──(欄名寫死)──▶ read_csv ─▶ group_rows ─▶ download_group ─▶ work/pdf + manifest
                                                                   │
                                  PDF 版面假設（見 07）◀────────────┤
                                                                   ▼
        pdfplumber ──▶ read_lines ─▶ parse_exam ─┐
                                                 ├▶ build_paper ─▶ cache / papers/*.json / review_list.csv
                       parse_answers ───────────┘
                                                                   ▼
                                   export_site.py ─▶ site/data ─▶ site/index.html ─▶ main：localStorage exam_v1；PR #2：storage-v2.js → exam_v2（question_state／attempts／sessions／legacy_summary）
```
**版本耦合：**
- `PARSER_VERSION` ↔ 快取檔名：改規則不升版＝沿用舊結果（最容易犯的錯）。
- 網站題目 ID ↔ 使用者進度：改 ID＝進度失效。
- 官方欄位名／網址格式 ↔ 腳本：官方改版＝腳本壞。
- 網站 `a` 欄位語意 ↔ 批改邏輯：`["ALL"]` 與多答案陣列都有特殊意義。
