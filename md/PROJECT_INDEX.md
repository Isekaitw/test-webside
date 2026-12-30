# PROJECT_INDEX：國考練習站專案知識庫

> 文件快照：2026-12-17。新對話與開發工作先讀本檔、[20 專案架構](20_project_architecture.md)、[21 開發路線圖](21_development_roadmap.md) 及 [08 最新進度](08_status_and_todo.md)。

## 1. 專案目標與範圍

建立台灣國家考試測驗題練習網站。現有題庫涵蓋考選部來源中「法學知識與英文／測驗題」，民國 101–115 年、183 份試卷。網站採靜態前端，使用者學習資料目前存於瀏覽器 localStorage。AI 詳解、帳號、雲端同步、付款與訂閱尚未實作。

## 2. 唯一重要現況

- `main`：parser v0.2、183 份試卷、9,142 題一般題；8 題全選項給分題排除於一般計分。
- PR #1：parser v0.3.1 與 41 題特殊給分題瀏覽專區（33 題多答案給分＋8 題 ALL）；draft、未合併、未部署。
- PR #2：exam_v2、attempt/session、分析初版、taxonomy 與人工標註工具；draft、未合併、未部署。
- PR #1／#2 都修改 `export_site.py` 與 `site/index.html`，而 PR #2 仍以 main parser v0.2 為基底；兩個 PR 尚未整合。
- PR #2 CI run 50007002760 通過 Node 36 項、Python 32 項及 Python 語法編譯。這是 PR #2 分支的自動化測試，不等於瀏覽器驗收或正式網站部署。

## 3. 文件地圖

### 先讀與專案總覽
| 文件 | 責任 |
|---|---|
| [20_project_architecture.md](20_project_architecture.md) | 跨分支系統架構、目錄樹、資料流、文件治理與目前功能邊界 |
| [21_development_roadmap.md](21_development_roadmap.md) | 開發階段、依賴順序、交付物與驗收條件 |
| [01_overview.md](01_overview.md) | 產品定位、範圍與商業構想 |
| [02_architecture.md](02_architecture.md) | 系統模組架構 |
| [08_status_and_todo.md](08_status_and_todo.md) | 唯一最新進度與下一步 |
| [07_known_issues.md](07_known_issues.md) | 已知風險與限制 |
| [09_ai_onboarding.md](09_ai_onboarding.md) | 新對話合作規則與重要限制 |

### 工程與資料
| 文件 | 責任 |
|---|---|
| [03_code_files.md](03_code_files.md) | 程式檔案職責 |
| [04_workflows.md](04_workflows.md) | PDF 解析、匯出、作答與分析流程 |
| [05_data_and_dependencies.md](05_data_and_dependencies.md) | 資料欄位、ID、儲存與相依性 |
| [17_learning_data_architecture.md](17_learning_data_architecture.md) | exam_v2、attempt/session、統計演算法與測試條件 |
| [18_learning_metadata_inventory.md](18_learning_metadata_inventory.md) | 題庫 metadata 缺口與遷移盤點 |
| [19_official_taxonomy.md](19_official_taxonomy.md) | 官方命題大綱、分類治理與人工標註工具 |
| [06_decisions.md](06_decisions.md) | 已確認決策與被否決方案 |

### 題庫品質、來源與歷史
| 文件 | 責任 |
|---|---|
| [11_external_facts.md](11_external_facts.md) | 法規、授權及外部事實查證 |
| [12_quality_audit.md](12_quality_audit.md) | 題庫品質、答案模式與核對證據 |
| [13_ai_review_pipeline.md](13_ai_review_pipeline.md) | AI 品質審查資料包流程（不是網站 AI 詳解） |
| [14_coverage_audit.md](14_coverage_audit.md) | 來源 CSV 與題庫涵蓋範圍 |
| [15_manual_fix_verification.md](15_manual_fix_verification.md) | 人工修正與官方 PDF 核對 |
| [16_project_audit.md](16_project_audit.md) | 有日期的階段性專案風險盤點 |
| [10_conversation_only_knowledge.md](10_conversation_only_knowledge.md) | 僅存在對話中的歷史資訊 |

## 4. 題庫與品質基準

- 解析器處理 9,150 題；main 一般題庫 9,142 題；8 題 ALL 排除於一般計分。
- 解析旗標：OK 8,777、CAUTION 338、REVIEW 題目 35，另有 1 筆試卷層級警示。
- 人工修正 41 筆；官方 PDF 已核對 37 筆；`102140_0220#44–47` 仍為 CANNOT_VERIFY。
- PR #1 將 33 題多答案給分及 8 題 ALL 分流至特殊瀏覽專區，總計 41 題；預覽資料為 9,109 題一般題＋41 題特殊題。
- 此範圍只代表來源 CSV 中符合指定科目與題型的 183 份試卷，不代表所有國考完整。

## 5. 開發現況與下一步

當前主要工作不是繼續擴充計分細節，而是先整合 PR #1／#2，再完成使用者可直接操作的搜尋、篩選、作答、結果、錯題與複習流程。詳細階段與驗收條件以 [21_development_roadmap.md](21_development_roadmap.md) 為準。

## 6. 不可自行執行

- 不合併 PR、不部署正式網站，除非使用者明確要求。
- 不支付費用、不呼叫付費 AI API、不啟用金流或收款。
- 不刪除 PDF、manifest、cache、exam_v1 或其備份。
- 不將 AI 建議或未經人工核對的分類自動寫回正式題庫。
- 不猜測 4 題 CANNOT_VERIFY 的答案。

## 7. 文件維護規則

1. 最新狀態只維護於 08；專案入口只維護文件地圖與基準。
2. 架構／路線圖的長期內容分別維護於 20／21。
3. 修改程式後更新對應的 03／04／05／17／18／19，再更新 08 與本檔。
4. 保留有日期的歷史文件，但明確標示其快照日期，不把歷史狀態當作現在。
5. 明確區分 main、PR 分支、CI 通過、預覽成功與正式部署。

## 變更紀錄

- 2026-12-17：新增 20／21，統一文件地圖、分支狀態與開發優先順序。


## 整合開發分支（2026-12-17）

目前正在 `integration/exam-v2-parser-v03` 整合 PR #1 的 parser v0.3.1／特殊給分題與 PR #2 的 exam_v2／taxonomy。已移植 parser、特殊題答案契約與測試、特殊題匯出及瀏覽入口；尚待 CI、真實 PDF 預覽與端到端驗收。最新細節見 [08_status_and_todo.md](08_status_and_todo.md)。


## v0.4 完整題庫重建狀態（2026-12-30）

- Parser：`parser-v0.4`，版本 v0.4.0；PR #11 的官方 CSV 重試與已提交快照備援已合併。
- 完整重建 workflow：位於 `main`，PR #12 已修正生成資料回寫至 `parser-v0.4`，不會寫入 `main`。
- 101–115 年完整重建尚未啟動；需由 GitHub Actions 手動選擇 year=`all`。目前工具連線無法送出 workflow_dispatch。
- 最新細節與完成條件以 [08_status_and_todo.md](08_status_and_todo.md) 第 25 節為準。


## v0.2／v0.4 對照與內容去重（2026-12-30）

- v0.4 在歷史共同基準 183 份、9,150 題上與 v0.2 完全一致：8,777 OK、338 CAUTION、35 REVIEW；0 題幹／選項／答案／旗標差異。
- 發現民國 115 年 5 組不同來源 URL 的試題與答案 PDF 位元組完全相同，合計造成 250 題重複計入。
- 使用者同意採用「官方考試／類科來源全部保留，PDF 內容與解析結果依 SHA-256 去重」方案。
- PR #16 已合併至 parser-v0.4，加入內容定址 PDF 儲存、來源別名 metadata、跨年度 artifact 合併、網站 catalog／coverage 對應與回歸測試；CI 全數通過。
- 程式碼已合併至 parser-v0.4，但尚未重建 101–115 年完整題庫、更新 main 或部署；詳細設計見 [23_content_hash_dedup.md](23_content_hash_dedup.md)，最新狀態見 [08_status_and_todo.md](08_status_and_todo.md)。
