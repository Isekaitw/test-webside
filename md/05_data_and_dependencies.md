# 05 資料格式、傳遞與依賴

返回 [PROJECT_INDEX](../PROJECT_INDEX.md)｜相關：[03 檔案職責](03_code_files.md)、[04 流程](04_workflows.md)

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
### `work/manifest.csv`
欄位：`url, file, sha256, bytes, downloaded_at, status`（`ok`／`failed`）。以網址為鍵。

### `work/cache/{key}_{試題雜湊8}_{答案雜湊8}_v{版本}.json`
就是 `build_paper` 的結果。**鍵由檔案內容雜湊與 `PARSER_VERSION` 決定**。

### `work/output/papers/{key}.json`（每份試卷）
- `meta`：`key, exam, level, year, subject, question_url, answer_url, question_sha256, answer_sha256, note`。`level` 取該組第一列，同一份試卷若在多個等級重複，只記第一個。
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
### 原型內嵌資料 `DATA`
`{papers:[{id, label, qs:[{n, s, o[], a[], p?}]}]}`
- `id`＝試卷鍵；`label` 是**手動指定**的顯示名稱（如「115年 普通考試　法學知識與英文」），不是自動產生。`[程式碼]`
- `s` 題幹（克漏字題可為空字串，改顯示短文）、`o` 選項、`a` 可接受答案字母陣列（`["ALL"]` 表全對）、`p` 短文。
- **由 pipeline JSON 轉出的規則（臨時腳本，未存檔）：** 剔除任何帶 HARD 旗標的題；`a`＝`accepted_answers`，若為空則 `[answer]`；`p`＝`passage`。`[僅對話]`

### 題目 ID 與使用者進度
- 網站題目 ID＝`{試卷鍵}-{題號}`。使用者進度（localStorage 鍵 `eb:v1`）以此 ID 為索引：`cards[id]={b,d,w,g,t}`（熟練度、到期時間、答錯次數、猜對次數、作答次數）、`log[]={id,p,ok,s,t}`。
- **一旦上線有人使用，就不能再改試卷鍵或題號規則**，否則進度會對不上。`[程式碼]`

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
                                   （缺：匯出腳本）─▶ 網站 DATA ─▶ localStorage 進度（以題目 ID 為鍵）
```
**版本耦合：**
- `PARSER_VERSION` ↔ 快取檔名：改規則不升版＝沿用舊結果（最容易犯的錯）。
- 網站題目 ID ↔ 使用者進度：改 ID＝進度失效。
- 官方欄位名／網址格式 ↔ 腳本：官方改版＝腳本壞。
- 網站 `a` 欄位語意 ↔ 批改邏輯：`["ALL"]` 與多答案陣列都有特殊意義。
