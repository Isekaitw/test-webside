# PROJECT_INDEX：國考練習站專案知識庫

> 最新文件快照：2026-12-17。請先讀本檔及 09、08、07，再依工作讀相關文件。所有「PR 分支」狀態均不代表已合併或部署。

## 1. 專案概述

建立台灣國家考試測驗題練習網站。現有題庫範圍是考選部來源中「法學知識與英文／測驗題」，民國 101–115 年，183 份試卷。網站採靜態前端與瀏覽器 localStorage；AI 詳解、帳號、雲端同步、付款及訂閱尚未實作。

## 2. 文件標記

| 標記 | 意義 |
|---|---|
| [程式碼] | 可由目前程式直接驗證 |
| [資料] | 可由來源 CSV／輸出檔驗證 |
| [實測] | 曾以實際官方 PDF 或執行輸出驗證；仍須注意涵蓋範圍 |
| [搜尋] | 外部查證；價格、條款及法規需重查 |
| [使用者] | 使用者明確決定或提供 |
| [建議]／[推測] | 尚未成為已確認決策或事實 |
| [僅對話] | 目前檔案無法獨立驗證的歷史資訊 |

## 3. 文件地圖

| 文件 | 內容 |
|---|---|
| [01_overview.md](01_overview.md) | 產品目的、範圍與商業概念 |
| [02_architecture.md](02_architecture.md) | 系統架構與分支差異 |
| [03_code_files.md](03_code_files.md) | 程式檔案職責 |
| [04_workflows.md](04_workflows.md) | 解析、匯出、作答及分析流程 |
| [05_data_and_dependencies.md](05_data_and_dependencies.md) | 資料欄位、ID、儲存及依賴 |
| [06_decisions.md](06_decisions.md) | 技術與產品決策 |
| [07_known_issues.md](07_known_issues.md) | 已知問題、限制及最新分支狀態 |
| [08_status_and_todo.md](08_status_and_todo.md) | 最新進度、待辦及禁止事項 |
| [09_ai_onboarding.md](09_ai_onboarding.md) | 新對話 AI 必讀事項與合作方式 |
| [10_conversation_only_knowledge.md](10_conversation_only_knowledge.md) | 對話實測紀錄及無法由檔案驗證的資訊 |
| [11_external_facts.md](11_external_facts.md) | 法規、授權、平台及外部事實 |
| [12_quality_audit.md](12_quality_audit.md) | 題庫品質稽核、答案模式及法律界線 |
| [13_ai_review_pipeline.md](13_ai_review_pipeline.md) | AI 品質稽核資料包流程 |
| [14_coverage_audit.md](14_coverage_audit.md) | 來源 CSV 與題庫涵蓋範圍比對 |
| [15_manual_fix_verification.md](15_manual_fix_verification.md) | 人工修正官方 PDF 核對紀錄 |
| [16_project_audit.md](16_project_audit.md) | 專案整體盤點與風險 |
| [17_learning_data_architecture.md](17_learning_data_architecture.md) | exam_v2、attempt/session、分析演算法規格與實作狀態 |
| [18_learning_metadata_inventory.md](18_learning_metadata_inventory.md) | 試卷 metadata、題目分類及遷移盤點 |
| [19_official_taxonomy.md](19_official_taxonomy.md) | 官方命題大綱 taxonomy 與人工標註工具鏈 |

建議閱讀順序：本檔 → 09 → 08 → 07 → 01 → 02 → 17／18／19；改程式時再讀 03／04／05。

## 4. 題庫與品質基準（main）

- 183 份試卷、9,150 題解析；網站一般題庫 9,142 題；8 題全選項給分題排除於一般計分。
- 解析旗標：OK 8,777、CAUTION 338、REVIEW 題目 35，另有 1 筆試卷層級警示。
- 人工修正 41 筆均對應網站題目；官方 PDF 已核對 37/41；102140_0220#44～47 維持 CANNOT_VERIFY。
- 33 題多答案／組合答案備註已使用 27 份實際官方答案 PDF 進行 parser 端到端測試；8 題 ALL 已確認官方一律給分。
- 183 份試卷涵蓋民國 101–115 年，僅代表目前來源 CSV 中符合指定科目與題型的範圍，不代表所有國考完整。

## 5. PR 分支狀態（2026-12-17）

### PR #1：特殊給分題瀏覽專區

- 分支 feature/parser-v03-multiselect；[PR #1](https://github.com/Isekaitw/test-webside/pull/1)。
- Parser v0.3.1；33 題多答案給分與 8 題全選項給分，共 41 題特殊題瀏覽分類，並分開 ALL 子類。
- 預覽 workflow 已成功；183 份、9,109 題一般題及 41 題特殊題。
- draft、未合併、未部署；不提供官方 PDF 連結；特殊題不加入一般計分、SRS 或弱點分析。

### PR #2：學習資料 v2 與分析

- 分支 feature/exam-v2-storage；[PR #2](https://github.com/Isekaitw/test-webside/pull/2)。
- exam_v1 安全備份遷移至 exam_v2；新增 attempt/session、事件式統計、進步曲線、錯題本、題目級待加強提示、SRS、規則推薦及 JSON 匯出。
- 新增 183 份試卷 subject／subject_id、官方 taxonomy、人工分類 queue、annotation importer、reconciliation 衝突報告與分批工具。
- 最新 CI run 50007002760 已通過（Node 36 項、Python 32 項及 Python 語法編譯），涵蓋計分資格、場次邊界、importer 與 reconciliation 測試。
- draft、未合併、未部署；沒有 AI API、帳號、雲端同步、付款或訂閱。

兩個 PR 是不同分支；不得把 PR #1 特殊瀏覽專區寫成 PR #2 或 main 已有功能。

## 6. 法律與資料使用提醒

著作權法第 9 條第 1 項第 5 款的排除範圍是依法令舉行之考試試題及備用試題。不可延伸成同一 PDF 的其他文字、另行撰寫的解析、第三方素材或所有政府網站內容均不受保護。考試法源與 PDF 內素材仍須逐項確認。詳見 11、12。

## 7. 最新待辦

1. 已完成 annotation importer 邊界補強：時區 offset、空白檔、重複 queue ID、原子輸出，且最新 CI 已通過。
2. reconciliation 工具已完成並通過 CI，會分開輸出 candidates／conflicts／unchanged，保留既有非預設標籤且不修改正式題庫；待逐題人工標註後再實際執行。
3. 逐題知識點人工標註尚未開始；不得呈現正式知識點弱點排名。
4. 完成可行的瀏覽器整合驗收與手機／桌面操作驗收。
5. 保留 4 題 CANNOT_VERIFY，持續品質抽樣與法律依據確認。

## 8. 不可自行執行

- 不合併 PR #1／PR #2、不部署公開網站，除非使用者明確要求。
- 不支付費用、不呼叫付費 AI API、不啟用金流或收款。
- 不刪除 PDF、manifest、cache、exam_v1 或備份。
- 不將 AI 建議或未審核分類自動寫回正式題庫。

## 9. 維護規則

- 重要進展更新 08 與對應文件，並更新本檔快照。
- 修改 parser 規則必須提高 PARSER_VERSION，並以實際官方 PDF 做回歸測試。
- 外部事實、價格、法規及授權標明查證日期；使用前重新查證。
- 明確區分 main、PR 分支、CI 通過、預覽與正式部署。

## 變更紀錄

- 2026-12-17：重新整理文件地圖與專案快照，納入 PR #1／PR #2 分支狀態、學習資料 v2、taxonomy、annotation 工具及最新待辦。