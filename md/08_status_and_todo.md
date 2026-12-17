# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)、[12 題庫品質稽核](12_quality_audit.md)、[16 專案盤點](16_project_audit.md)、[17 學習資料架構](17_learning_data_architecture.md)、[19 官方分類](19_official_taxonomy.md)

> 快照：2026-12-17。以 GitHub main 及未合併 PR 分支實際內容為準。分支已實作不等於正式網站已上線。

## 1. 正式 main 的基準

- 題庫來源範圍：考選部資料中「法學知識與英文／測驗題」，民國 101–115 年，183 份試卷。
- 解析 9,150 題；一般網站題庫 9,142 題；8 題全選項給分題排除於一般計分。
- 品質摘要：OK 8,777、CAUTION 338、REVIEW 題目 35，另有 1 筆試卷層級警示。
- 人工修正 41 筆均對應題庫；官方 PDF 已核對 37/41，102140_0220#44～47 仍為 CANNOT_VERIFY。
- 33 題官方多答案／組合答案備註已用 27 份實際 PDF 進行 parser 端到端測試；8 題 ALL 不納入一般計分。
- 法律文件已補充著作權法第 9 條第 1 項第 5 款範圍限制；不得延伸成 PDF 其他文字、解析、第三方素材或所有政府內容都可自由使用。考試法源與素材權利仍需逐項確認。

## 2. PR #1：特殊給分題瀏覽專區

- 分支 feature/parser-v03-multiselect；[PR #1](https://github.com/Isekaitw/test-webside/pull/1)。
- 解析器 v0.3.1 與特殊給分題瀏覽分類；33 題多答案給分、8 題全選項給分，8 題 ALL 獨立子類。
- 41 題僅供瀏覽，不加入一般作答、計分、SRS 或弱點分析；不提供官方 PDF 連結。
- 預覽 workflow 已成功產生 183 份、9,109 題一般題及 41 題特殊給分題的預覽資料。
- PR #1 仍是 draft、未合併、未部署。

## 3. PR #2：學習資料 v2 與分析

- 分支 feature/exam-v2-storage；[PR #2](https://github.com/Isekaitw/test-webside/pull/2)。
- 安全遷移 exam_v1 至 exam_v2；保留原始 v1 及 exam_v1_backup，不製造舊作答事件。
- 新增逐次 attempts、sessions、錯題本、日／週進步曲線、題目級待加強提示、規則式推薦、SRS 純函式與 JSON 匯出。
- 新增官方 taxonomy、183 份試卷科目 metadata、逐題人工審核 queue、標註 CSV 驗證匯入器、reconciliation 衝突報告工具及分批工具。
- 特殊給分題不進入一般計分 attempt；只有單一合法 A–E 正解、且未標記瀏覽專區的題目可作答計分；新增場次題目清單與題數上限驗證；只有單一合法 A–E 正解且選項存在的題目能進入計分。
- 最新 CI run 50007002760 已通過；Node 20 測試 36 項、Python 測試 32 項（含 importer 與 reconciliation 測試），並通過 Python 語法編譯。
- PR #2 仍是 draft、未合併、未部署；不包含 AI API、帳號、雲端同步、金流或訂閱。

## 4. 目前明確未完成

1. 人工修正最後 4 題官方 PDF 核對；保持 CANNOT_VERIFY，不猜答案。
2. 逐題知識點人工標註尚未開始；目前題目預設 unclassified，不能做正式知識點弱點排名。
3. 標註匯入器已補強時區、空白檔、重複 ID 與原子輸出；另新增 reconciliation 工具，將候選、衝突、已一致項目分開輸出，保留所有既有非預設標籤且不修改正式題庫。最新 CI 49986657898 已通過。因逐題人工標註尚未開始，reconciliation 尚未對實際標註資料執行。
4. 瀏覽器端實際操作及手機／桌面驗收尚未完成；不要求使用者逐階段下載預覽 artifact。
5. 全站品質分層抽樣及法律依據逐一確認尚未完成。
6. AI 詳解、選項分析、帳號、雲端同步、付費試用、付款／金流、正式部署均未實作。

## 5. 下一步工作順序

1. 依照既定審核批次開始逐題人工標註，保留來源版本與審查紀錄。
2. 規劃 annotation reconciliation／衝突報告 sidecar，先明確處理已 verified 標籤的衝突優先序與稽核紀錄。
3. 產生 annotation reconciliation／衝突報告 sidecar；規則與測試明確前不將標籤寫入正式題庫。
4. 再做整合測試與可行的瀏覽器驗收；保持 PR draft。

## 6. 不得自行執行的動作

- 不合併 PR #1 或 PR #2，不部署公開網站，除非使用者明確要求。
- 不建立付費依賴、不呼叫付費 AI API、不啟用金流或收款。
- 不刪除 PDF、manifest、cache、原始 exam_v1 或其備份。
- 不將 AI 建議或未審核 topic 標籤自動寫回正式題庫。

## 7. 最近 CI 與版本說明

- PR #2 最新分支 head（本快照前）：7a814286608d64c60f76e1a90e4dd6d650c2dae8；其後僅文件更新。
- 成功 CI：run 50007002760（Node 36 項、Python 32 項，含計分資格、場次邊界、importer 與 reconciliation 測試）；job 所有步驟均成功。
- PR #1 預覽成功 run：49779626679。
- 本快照只代表 GitHub 分支，不保證使用者 Windows 本機資料夾已同步。