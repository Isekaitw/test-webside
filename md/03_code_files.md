# 03 程式檔案與職責

> 更新基準：PR #2 feature/exam-v2-storage。本文區分 main 與未合併分支；分支實作不代表正式網站已上線。

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[04 流程](04_workflows.md)、[05 資料與依賴](05_data_and_dependencies.md)

> 本文只描述職責，不複製程式碼。行號會隨修改變動，請以目前檔案為準`[程式碼]`。修改程式後請更新本文。

## 1. `exam_pipeline.py`（核心，解析版本 0.2）
單一 Python 檔，用標準函式庫＋`pdfplumber`（含其相依的 pdfminer）。入口為 `main()`，有兩個指令：`run`（下載＋解析）與 `parse`（只解析已下載的檔案）。

### 1.1 常數
| 名稱 | 作用 |
|---|---|
| `PARSER_VERSION = "0.2"` | **快取鍵的一部分**。改解析規則必須升版，否則舊快取會被沿用。 |
| `MK` / `MKALL` | 選項標記字元：`MK` 是 U+E18C～E18F（有些試卷把 A～D 做成這些隱形字元）；`MKALL` 另加 U+E1FF，那是腳本替「圖片版選項字母」補上的合成標記。 |
| `GAP = 8` | 同一行內，字與字間距超過 8 點視為「寬間距」（選項分隔或英文填空處）。 |
| `FIG_RE` | 偵測「如圖／下圖／下表…」等含圖表字樣的正則（排除「下表示」這類誤判）。 |
| `UA` | 下載時的 User-Agent。 |

### 1.2 下載相關
| 函式 | 職責 |
|---|---|
| `parse_url` | 從網址取出 `code`、`c`、`s`、`t` 參數。 |
| `fetch` | 用 urllib 下載；檢查內容以 `%PDF` 開頭且大於 2000 位元組；最多重試 3 次（等 5、10、15 秒）；成功後固定停頓 1.5 秒；失敗回傳 None。 |
| `load_manifest` / `save_manifest` | 讀寫 `manifest.csv`（網址、檔名、雜湊、位元組、時間、狀態）。 |
| `get_file` | 若 manifest 記為成功且檔案存在就略過；否則下載並登記。檔名為 `{code}_{c}_{s}_{t}.pdf`。 |
| `download_group` | 下載一份試卷（試題＋答案）；試題失敗就不試答案；`--verify` 時多抓第二個類科的檔案比對雜湊。 |

### 1.3 版面讀取
| 函式 | 職責 |
|---|---|
| `cluster_lines` | 以「垂直中心點」把同一視覺列的字合成一行（容差 3 點）。**不要改回四捨五入分桶**：那會把同一行拆開（見 07）。 |
| `read_lines` | 逐頁取字；把小圖片（寬 8～40、高 6～20 點）當成選項標記字插入；丟掉含「代號：」「頁次：」的頁首行；算出各頁右邊界，標記每行是否「寫到右邊界附近」（疑似折行）；回傳所有行與第一頁文字。 |
| `join_line` | 把一行的字接成文字，寬間距處放入 `\x00` 分隔符，英文字間補空格。 |
| `clean` / `norm` / `glue` | 清理空白、去空白比對、接回折行（中文結尾直接接，英文加空格）。 |
| `fill_blank` | 英文題幹裡的寬間距視為填空，補成 `_____`；中文題幹不動。 |

### 1.4 解析與合併
| 函式 | 職責 |
|---|---|
| `parse_exam` | 試題 PDF → 每題 {題幹、選項、旗標…} 與短文。細節見 [04](04_workflows.md) §C。 |
| `parse_answers` | 答案 PDF → 每題答案字母、更正備註的可接受答案、兩種讀法不一致的題號。 |
| `build_paper` | 合併題目與答案，檢查題數／答案字母，產生整份試卷 JSON 與紙卷層級旗標。 |
| `severity` | 旗標 → `REVIEW`（有任何 HARD）／`CAUTION`（僅 SOFT）／`OK`。 |

### 1.5 流程與輸出
| 函式 | 職責 |
|---|---|
| `read_csv` | 讀官方 CSV，依「科目名稱（去掉括號後的說明）」「試題型態」篩選，且必須有答案網址。 |
| `group_rows` | 以 (考試代碼, 節次代碼 `s`) 分組＝一份不同的試卷（去重）。 |
| `make_meta` | 組出試卷的來源資訊（考試名、等級、年度、網址、雜湊…）。 |
| `cache_path` | 快取檔名：`{key}_{試題雜湊前8碼}_{答案雜湊前8碼}_v{PARSER_VERSION}.json`。 |
| `parse_phase` | 先讀快取；沒快取的用 `ProcessPoolExecutor` 平行解析（預設最多 4 個處理程序）；寫入快取；呼叫 `write_outputs`。 |
| `write_outputs` | 寫每份試卷 JSON、`review_list.csv`、`summary.txt`。 |
| `cmd_run` | 兩階段：先下載（連續 3 份失敗就中止，且不進入解析、不覆蓋舊輸出），再解析。Ctrl+C 會先存下載進度。 |
| `cmd_parse` | 用 manifest 的雜湊與現有 PDF 重跑解析，不連網。 |
| `main` | 參數：`run`/`parse`、`--csv`、`--subject`（預設「法學知識與英文」）、`--type`（預設「測驗題」）、`--work`（預設 `work`）、`--limit`、`--verify`、`--workers`。 |

### 1.6 已知的程式碼瑕疵 `[程式碼]`
- `build_cached` 是舊版殘留的**未使用函式**（目前由 `parse_phase` 自己處理快取）。
- 檔案開頭的 docstring 使用說明**已過時**：沒提到快取資料夾與 `--workers`。
- `parse_phase` 裡有一個未使用的變數 `runner`。
- `FIG_RE`、`GAP`、各種門檻（寬間距 8、折行 18、群集容差 3、題號位置容差 8…）都是**經驗值**，只在手上看過的試卷上驗證過。
- 助理端與使用者電腦端的檔案是否逐位元組相同**未驗證**。

## 2. site/index.html（網站前端；PR #2 分支已擴充）
單頁靜態 HTML（CSS＋JavaScript），從 `site/data/index.json` 讀取試卷索引，再依需要載入 `site/data/papers/{試卷鍵}.json`。題庫由 `export_site.py` 產生。
- **主要功能：** 首頁選年度／考試等級／試卷；整份依序作答；隨機抽題；今日複習；錯題本；統計；關於。PR #2 分支另接入事件式統計、進步曲線、題目級待加強提示及規則推薦。
- **作答：** 可選「確定」或「用猜的」；選答案後即時批改並顯示官方答案；多個可接受答案均可判對。
- **main：** 使用 localStorage 的 exam_v1。
- **PR #2：** 使用 storage-v2.js 安全遷移至 exam_v2；備份原始 exam_v1 到 exam_v1_backup，保留原鍵不刪除。新資料包含 question_state、attempts、sessions、legacy_summary 與 migration metadata。
- **功能插槽：** `CONFIG.FEATURES` 與 `PLUGINS` 預留詳解、法條、考點熱度、雲端同步及進階功能，目前均關閉。
- **回報：** `REPORT_URL` 尚未設定，現階段只顯示題號。
- **限制：** 尚無 PWA manifest／service worker、帳號、雲端同步或付款功能；尚未完成手機與桌面瀏覽器驗收。

## 3. 資料檔案
| 檔案／資料夾 | 內容 |
|---|---|
| `ExamQandA_Csv.csv`（及使用者的重複副本 `_1`） | 考選部開放資料集，約 28 MB，一列＝一份「科目試卷×類科組別」。 |
| `work/pdf/` | 下載的 PDF，**不會自動刪除**。 |
| `work/manifest.csv` | 下載紀錄。與 `pdf/` 必須同時存在才會略過下載。 |
| `work/cache/` | 解析快取（0.2 版起）。 |
| `work/output/papers/` | 每份試卷一個 JSON。 |
| `work/output/review_list.csv`、`summary.txt` | 待確認清單與統計。 |
| `work/verify_report.csv` | 不同類科的檔案是否相同的抽查。 |

## 4. 網站匯出與自動化
- `export_site.py` 已存在：讀取解析 JSON、套用 `manual_fixes.json`、排除不可用題目，產生 `site/data/`、`site/excluded.csv` 與 `site/check_long_stems.csv`。
- `.github/workflows/rebuild-v02.yml` 手動觸發 v0.2 解析與網站匯出，成功後提交產出回 `main`。
- Actions run `48950475971` 已成功完成此流程。



## 5. PR #2 新增模組（未合併分支）

| 檔案 | 職責 | 狀態 |
|---|---|---|
| site/storage-v2.js | exam_v1 備份、schema 驗證、安全遷移、session／attempt 寫入及儲存保護；attempt 必須屬於場次題目清單且不超過場次題數 | 已接入 PR #2，Node 測試 |
| site/learning-analytics.js | 從 legacy baseline 與新 attempts 計算統計、時間序列、錯題、待加強提示及推薦；弱點彙整採單次分組，topic 分析再次排除非計分事件 | 已接入 PR #2，Node 測試 |
| site/data/taxonomy.json | 官方命題大綱分類樹及適用科目設定 | 已加入 PR #2；逐題標註尚未開始 |
| taxonomy_metadata.py | 科目名稱正規化及新題目 metadata 預設值 | 已加入 PR #2，Python 測試 |
| scripts/build_topic_review_queue.py | 產生可人工核對的計分題分類清單 | 已加入 PR #2 |
| scripts/import_topic_annotations.py | 驗證人工標註 CSV，要求時區、唯一題號及必要審查欄位，原子輸出 JSONL sidecar | 已加入 PR #2，Python 測試 |
| scripts/reconcile_topic_annotations.py | 比對已驗證 sidecar 與網站題庫，輸出 candidates／conflicts／unchanged 報告；保留既有非預設標籤，不改正式題庫 | 已加入 PR #2，Python 測試 |
| scripts/split_topic_review_batches.py | 按科目及穩定題號分割審核批次 | 已加入 PR #2 |
| tests/test_* | 儲存、分析、網站語法、taxonomy、匯入、reconciliation 及分批測試 | 最新 CI run 50007002760：Node 36 項、Python 32 項通過 |

PR #2 仍是 draft PR，尚未合併或部署。特殊給分題瀏覽專區屬 PR #1，不能描述為 PR #2 或 main 已有功能。
