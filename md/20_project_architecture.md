# 20 專案架構總覽與文件治理

> 整理日期：2026-12-17。本文以 GitHub `main`、PR #1、PR #2 的實際差異為準。
> **重要：** PR #1／PR #2 都是 draft，未合併、未部署。本文提到「分支已有」不代表 main 或正式網站已有。

## 1. 專案定位與目前範圍

本專案是台灣國家考試「法學知識與英文／測驗題」歷屆題庫與練習網站。現有資料涵蓋民國 101–115 年、183 份試卷。

| 資料層 | 目前基準 |
|---|---:|
| 解析器處理題目 | 9,150 題 |
| main 一般題庫 | 9,142 題 |
| main 排除清單 | 8 題全選項給分題 |
| PR #1 特殊瀏覽專區 | 41 題（33 題多答案給分＋8 題全選項給分） |
| 解析旗標 | OK 8,777、CAUTION 338、REVIEW 35 |
| 人工修正 | 41 筆；官方 PDF 已核對 37 筆，4 筆仍 CANNOT_VERIFY |

以上數字代表目前指定資料範圍，不代表涵蓋所有國考、所有科目或所有年度的官方試題。OK 只代表沒有觸發程式旗標，不等於逐字人工驗證。

## 2. Git 分支與版本基準

| 位置 | 內容 | 狀態 |
|---|---|---|
| `main` | parser v0.2、靜態題庫、基本練習、exam_v1 | 目前基準；未包含兩個 PR 的完整功能 |
| `feature/parser-v03-multiselect`（PR #1） | parser v0.3.1、特殊給分題 41 題瀏覽專區、答案邏輯與測試 | draft、未合併、未部署 |
| `feature/exam-v2-storage`（PR #2） | exam_v2、attempt/session、分析初版、taxonomy 與人工標註工具 | draft、未合併、未部署 |

### 2.1 兩個 PR 的整合風險

PR #1 與 PR #2 都修改以下共用檔案：
- `export_site.py`
- `site/index.html`

PR #1 另外修改 `exam_pipeline.py`、`README.md`、答案邏輯與相關 workflow；PR #2 的基礎則仍是 main 的 parser v0.2。兩個 PR 不能被視為已經整合，也不應假設可直接依序合併而沒有衝突。

**建議整合策略：** 以 PR #2 的學習資料 v2 分支作為暫時整合基底，將 PR #1 的 parser v0.3.1、特殊題資料契約、瀏覽專區及測試有序移植進整合分支；逐檔處理共用檔案，完成整合 CI 與實際 PDF 預覽後，才提出整合完成版本。此策略只是在開發分支整合，不代表授權合併到 main 或部署。

## 3. 系統架構

```
考選部 CSV／試題 PDF／答案 PDF
              │
              ▼
 exam_pipeline.py（離線下載、解析、答案註記解析、品質旗標）
              │
              ├── work/pdf、manifest、cache
              └── work/output/papers、review_list、summary
                           │
                           ▼
                    export_site.py
                           │
                           ▼
        site/data/index.json + papers/*.json
        + taxonomy.json（PR #2 分支）
        + special-credit archive（PR #1 分支）
                           │
                           ▼
                    site/index.html
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
       題庫／作答 UI                學習紀錄與分析
       紙卷／隨機／複習             storage-v2.js
       錯題本／分類                 learning-analytics.js
             │                           │
             └─────────────┬─────────────┘
                           ▼
                    瀏覽器 localStorage
                 main：exam_v1
                 PR #2：exam_v2
```

目前採靜態網站＋本機瀏覽器儲存。題庫 JSON 與使用者學習資料分離；PR #2 沒有新增伺服器、帳號、雲端同步、AI API 或金流。

## 4. 目錄與主要檔案責任

以下以 PR #2 分支的程式樹為完整開發視角；main 尚未包含所有分支新增檔案。

| 路徑 | 責任 |
|---|---|
| `ExamQandA_Csv.csv` | 考選部來源清單 |
| `exam_pipeline.py` | 官方 PDF 下載、解析、答案及更正備註處理、品質旗標 |
| `export_site.py` | 將離線解析結果轉成網站正式題庫資料 |
| `prepare_ai_review.py` | 產生品質審查資料包；不自動覆寫正式題庫 |
| `coverage_audit.py` | 來源試卷涵蓋範圍盤點 |
| `manual_fixes.json` | 人工修正；須保留來源與核對紀錄 |
| `upload/` | 已提交的少量 PDF 重現樣本及舊版腳本副本 |
| `work/pdf/`、`work/cache/`、`work/manifest.csv` | 本機 PDF、快取、下載清單；不可任意刪除 |
| `work/output/` | 解析、品質、審核與 coverage 產物；多數為生成資料，不應隨意提交 |
| `site/index.html` | 靜態網站單頁前端與頁面流程 |
| `site/data/index.json` | 183 份試卷索引與中繼資料 |
| `site/data/papers/*.json` | 每份試卷的題目、選項與答案 |
| `site/data/taxonomy.json` | 官方命題大綱分類樹（PR #2） |
| `site/data/search_index.json` | 一般可計分題的題幹／閱讀內容搜尋索引（整合分支） |
| `site/storage-v2.js` | exam_v1 備份、遷移、exam_v2 schema、session／attempt 儲存（PR #2） |
| `site/learning-analytics.js` | 統計、進步曲線、錯題、待加強提示與規則推薦（PR #2） |
| `scripts/build_topic_review_queue.py` | 產生逐題人工分類待審清單（PR #2） |
| `scripts/split_topic_review_batches.py` | 依科目分批，穩定排序（PR #2） |
| `scripts/import_topic_annotations.py` | 驗證人工標註 CSV，輸出 JSONL sidecar（PR #2） |
| `scripts/reconcile_topic_annotations.py` | 產生候選、衝突及一致資料報告，不覆寫正式題庫（PR #2） |
| `tests/` | Python parser／匯出測試、Node 前端／儲存／分析測試 |
| `.github/workflows/` | parser rebuild、特殊題預覽、回歸測試與 storage-v2 CI |

### 4.1 主要資料流

1. CSV 決定可處理的試卷與 PDF 來源。
2. parser 下載 PDF、解析題目與答案，產生旗標及快取。
3. exporter 套用經核對的人工修正，輸出網站題庫與索引。
4. 前端載入索引，依使用者選擇載入試卷 JSON。
5. 作答結果寫入瀏覽器儲存；PR #2 以事件方式記錄 attempts／sessions。
6. 分析只使用真實作答事件與已核實 metadata，不從舊累計紀錄捏造歷史。

## 5. 前端目前功能分層

### 5.1 main／PR #2 已有的基礎功能

整合分支的 `site/index.html` 已包含：
- 年度、考試等級、試卷篩選與試卷選擇。
- 整份依序作答、隨機抽題。
- 題幹／閱讀內容關鍵字搜尋、搜尋結果單題練習入口。
- 今日到期複習與錯題重做。
- 作答、答案回饋、信心標記、完成結果頁及本次錯題重做。
- 錯題本、基本學習統計、JSON 學習紀錄匯出。
- 官方命題大綱樹與知識點分析的空資料狀態提示。
- 關於頁、資料儲存提醒及本機資料說明。

以上是程式碼盤點，不等於已完成手機／桌面瀏覽器操作驗收。現有篩選不應誤稱為完整站內全文搜尋；搜尋體驗仍列入後續工作。

### 5.2 分支新增但尚未整合的功能

- PR #1：特殊給分題獨立瀏覽專區；41 題不得進入一般作答計分、錯題、SRS 或弱點分析。
- PR #2：exam_v2、事件式統計、日／週進度、錯題與待加強提示、SRS／規則推薦、taxonomy 與標註工具。

## 6. 資料與學習紀錄原則

- 題目 ID 與 paper key 必須穩定，否則既有學習紀錄可能對不到題目。
- main 的 exam_v1 是逐題累計狀態，沒有完整逐次作答歷史。
- PR #2 遷移前先保存 exam_v1 原始字串至 exam_v1_backup，保留原 exam_v1；舊累計只作 legacy baseline，不轉造 attempts。
- exam_v2 保存 question_state、attempts、sessions、legacy_summary 與 migration metadata。
- 作答事件必須屬於有效場次及其預定題目；未作答題不可當成答錯。
- 特殊給分、ALL、多答案、無效答案與瀏覽題不得進入一般計分分析。
- taxonomy 的 topic_status 只有 verified 可用於知識點分析；目前逐題人工標註尚未開始。
- localStorage 只在目前瀏覽器，匯出備份不等於雲端同步。

## 7. 文件分工與單一事實來源

`PROJECT_INDEX.md` 是文件入口；本文件是高層架構與跨分支事實基準。各文件分工如下：

| 文件 | 應維護的內容 | 避免重複的內容 |
|---|---|---|
| 01_overview | 產品目的、目標使用者、範圍、非目標 | 不維護每日進度 |
| 02_architecture | 模組關係、執行位置、系統邊界 | 不複製所有函式細節 |
| 03_code_files | 每個程式檔案責任 | 不重複完整架構 |
| 04_workflows | 解析、匯出、作答、遷移的實際流程 | 不放長期產品待辦 |
| 05_data_and_dependencies | schema、ID、資料來源、依賴 | 不維護 PR 狀態 |
| 06_decisions | 已確認決策、被否決方案與理由 | 建議需標記為建議 |
| 07_known_issues | 風險、限制、未解問題 | 不當作歷史日誌 |
| 08_status_and_todo | 當前狀態、下一步、阻塞事項 | 不複製整份架構 |
| 09_ai_onboarding | 新對話合作規則與重要限制 | 不取代專案技術文件 |
| 10_conversation_only_knowledge | 只存在對話中的歷史紀錄 | 不當作程式已實作證據 |
| 11_external_facts | 法規、授權、外部服務等查證 | 不放未查證推測 |
| 12_quality_audit | 題庫品質、答案模式、人工核對證據 | 不混入產品功能進度 |
| 13_ai_review_pipeline | AI 品質審查流程 | 不等同網站 AI 詳解 |
| 14_coverage_audit | 來源涵蓋範圍與統計 | 不宣稱所有國考完整 |
| 15_manual_fix_verification | 每筆人工修正核對結果 | 不自動猜測未驗證答案 |
| 16_project_audit | 階段性風險盤點快照 | 不取代最新 08 |
| 17_learning_data_architecture | 學習資料模型、分析定義、測試條件 | 不維護 PR 每日狀態 |
| 18_learning_metadata_inventory | 現有 metadata 與遷移盤點 | 不重複完整 taxonomy 樹 |
| 19_official_taxonomy | 官方分類依據與標註治理 | 不把未標註題目說成已分類 |
| 20_project_architecture | 本文件：跨模組架構與文件治理 | 作為高層索引，不取代模組細節 |
| 21_development_roadmap | 階段、依賴、完成條件與驗收 | 不作為實際完成紀錄 |

### 7.1 文件更新規則

1. 每次開發完成後，先更新對應模組文件，再更新 08，最後更新 PROJECT_INDEX 的快照。
2. 只在一個地方維護「最新進度」；其他文件引用 08 或保留有日期的歷史快照。
3. 明確標示 main、PR 分支、CI 通過、預覽與正式部署的差別。
4. 過期文件不直接刪除歷史，而是標記歷史基準並加上目前狀態連結。
5. 外部法規／授權與價格等資訊要有查證日期，使用前重新確認。

## 8. 已知限制與不可破壞的原則

- 4 題 `102140_0220#44–47` 維持 CANNOT_VERIFY，不猜答案。
- 338 題 CAUTION、35 題 REVIEW 仍需依品質稽核流程分層處理。
- 圖表題圖片內容、部分 PDF 版面及答案更正措辭仍有解析盲點。
- 不把 AI 品質審查結果自動覆寫正式題庫。
- 不把未 verified 的 topic 用於弱點排名。
- 不刪除 PDF、manifest、cache、exam_v1 或備份。
- 不合併 PR、不公開部署、不支付費用、不啟用 AI API／金流，除非使用者另行明確指示。

## 9. 目前結論

專案已具備題庫資料管線、靜態前端、基本練習，以及兩個未合併分支中的特殊題瀏覽與學習資料 v2 初版。**目前最大的工程風險不是缺少更多計分演算法，而是兩個功能分支尚未整合、前端完整使用流程尚未驗收，以及搜尋／篩選與手機版體驗仍需補齊。**

下一步以 [21_development_roadmap.md](21_development_roadmap.md) 為準。


## 10. 整合分支執行狀態（2026-12-17）

依本文件第 2.1 節策略，已建立 `integration/exam-v2-parser-v03`，以 PR #2 head 為基底。parser v0.3.1、特殊題答案契約／測試、特殊題匯出及瀏覽入口已移植；exporter 已合併 subject_id 與 question taxonomy defaults。整合 PR #3 的 parser／特殊題 CI、exam_v2／taxonomy CI 及真實 PDF artifact preview 均已通過：183 份試卷、9,109 題一般題、41 題特殊瀏覽題；缺官方原因、格式異常及答案控制均為 0。v0.3.1 生成的 9,109 題一般題與 41 題特殊瀏覽資料已提交至此整合分支。此分支不是 main，沒有合併或部署；仍需最終差異審查與瀏覽器操作驗收。
