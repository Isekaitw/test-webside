# 08 目前進度與待辦

> 快照：2026-12-17。這是唯一最新狀態頁；架構細節見 [20](20_project_architecture.md)，開發順序見 [21](21_development_roadmap.md)。

## 1. 正式 main

- 題庫範圍：法學知識與英文／測驗題，民國 101–115 年，183 份試卷。
- 解析 9,150 題；一般網站題庫 9,142 題；8 題 ALL 排除於一般計分。
- 品質旗標：OK 8,777、CAUTION 338、REVIEW 題目 35，另有 1 筆試卷層級警示。
- 人工修正 41 筆；官方 PDF 已核對 37 筆；`102140_0220#44–47` 維持 CANNOT_VERIFY。
- main 解析器為 v0.2；main 使用 exam_v1 localStorage；main 尚未包含 PR #1／#2 的完整功能。

## 2. PR #1：特殊給分題瀏覽專區

- [PR #1](https://github.com/Isekaitw/test-webside/pull/1)，分支 `feature/parser-v03-multiselect)。
- parser v0.3.1；33 題多答案給分＋8 題全選項給分，共 41 題特殊瀏覽題。
- 預覽 workflow 曾成功：183 份、9,109 題一般題＋41 題特殊題。
- 特殊題僅供瀏覽，不進一般作答、計分、錯題、SRS 或弱點分析；不提供官方 PDF 連結。
- draft、未合併、未部署。

## 3. PR #2：學習資料 v2 與分析

- [PR #2](https://github.com/Isekaitw/test-webside/pull/2)，分支 `feature/exam-v2-storage`。
- exam_v1 安全備份遷移至 exam_v2；新增 attempts、sessions、錯題、日／週進度、待加強提示、SRS、規則推薦與 JSON 匯出。
- 新增試卷 subject metadata、官方 taxonomy、人工分類 queue、annotation importer、reconciliation 與分批工具。
- CI run 50007002760 通過：Node 36 項、Python 32 項及 Python 語法編譯。
- draft、未合併、未部署；無 AI API、帳號、雲端同步、付款或訂閱。

## 4. 關鍵整合問題

PR #1 與 PR #2 都修改 `export_site.py` 及 `site/index.html`。PR #1 另改 parser v0.3.1；PR #2 仍以 main 的 parser v0.2 為基底。兩個 PR 原本不能直接當成已整合的完整網站；目前已建立 PR #3 整合分支，詳見下方第 9 節。

**目前整合結果：** PR #1 的 parser v0.3.1、特殊題資料契約與瀏覽入口已移植至 PR #2 的 exam_v2 分支；兩套 CI 及真實 PDF artifact preview 已通過。整合 PR #3 仍為 draft，尚待最終差異審查與瀏覽器端使用流程驗收。

## 5. 功能完成度（以目前程式碼盤點，不等於瀏覽器驗收）

| 功能 | 狀態 |
|---|---|
| 題庫資料管線與 183 份試卷索引 | 已有 |
| 一般試卷瀏覽、年度／等級／試卷篩選 | 已有基礎 |
| 整份作答、隨機練習 | 已有基礎 |
| 錯題本、到期複習 | 已有基礎 |
| exam_v2 作答事件與場次 | PR #2 分支已接線、CI 通過 |
| 基本統計、JSON 匯出 | PR #2 分支已有初版 |
| 特殊給分題瀏覽專區 | PR #1 分支已開發 |
| 題庫篩選與題幹關鍵字搜尋 | 已有初版（含 9,109 題索引及單題練習），待端到端驗收 |
| 作答結果頁與錯題重做入口 | 已有初版，完整流程待端到端驗收 |
| 手機／桌面響應式驗收 | 未完成 |
| 知識點逐題 verified 標註 | 尚未開始 |
| AI 詳解／選項分析 | 尚未開始 |
| 帳號、雲端同步、付款、訂閱 | 尚未開始 |

## 6. 後續工作順序

依 [21_development_roadmap.md](21_development_roadmap.md)：
1. 完成文件與分支基準統一（本輪）。
2. 完成 PR #3 最終差異審查，確認兩套功能共存與特殊題排除規則。
3. 完成題庫搜尋／篩選的結果狀態與端到端驗收（整合分支已有科目篩選及關鍵字搜尋初版）。
4. 完成作答→結果→錯題→重做→到期複習的完整流程。
5. 完成統計、進度、推薦與資料備份驗收。
6. 完成手機／桌面整合測試。
7. 逐批處理題庫品質與人工知識點標註。
8. 最後才研究 AI 詳解與選項分析。

## 7. 資料與發布安全

- 不猜測 4 題 CANNOT_VERIFY 的答案。
- 不將未 verified 的 topic 用於弱點排名。
- 不把 AI 品質審查結果自動覆寫正式題庫。
- 不刪除 PDF、manifest、cache、exam_v1 或備份。
- 不合併 PR、不部署、不付費、不啟用付費 AI API 或金流，除非使用者明確要求。
- CI 通過不代表瀏覽器驗收完成；預覽成功不代表正式部署。

## 8. 最近驗證

- 整合 PR #3 最新 CI run 50017111550：Python regression suite 與網站答案邏輯測試通過。
- 整合 PR #3 最新 CI run 50017111535：Node storage／analytics／site syntax／taxonomy／search-index 測試及所有 Python metadata 工具測試通過。
- 整合 preview run 50017111563：Parser v0.3.1 全量解析、網站匯出及 artifact 上傳成功。
- 整合 rebuild run 50014344265：v0.3.1 生成資料已提交至 integration 分支，包含一般題庫與 special_questions.json；未寫入 main。
- Preview 輸出：183 份試卷、9,109 題一般題、41 題特殊給分（33 題多答案＋8 題 ALL）；缺官方修正原因 0、格式異常 0、特殊題含答案控制 0。
- PR #3 仍為 draft、未合併、未部署；PR #1／#2 亦保持 draft。
- CI／preview 是自動化與資料輸出驗證，不等於手機／桌面瀏覽器實際操作驗收。


## 9. PR 整合與使用者流程開發進度（2026-12-17）

已建立獨立整合分支 `integration/exam-v2-parser-v03`，以 PR #2 的 exam_v2 head 為基底；未修改 main，PR #1／#2 均未合併。

已移植並通過自動化驗證：
- parser v0.3.1、官方答案備註解析與相關測試。
- 特殊題答案契約模組、匯出測試、網站答案邏輯測試。
- v0.3.1 preview／rebuild workflow；整合分支移除舊 v0.2 rebuild workflow。
- 特殊題匯出邏輯與 PR #2 的 subject_id、topic metadata 預設欄位。
- 特殊給分題瀏覽入口與 PR #2 的 exam_v2、錯題、統計頁面並存。
- 題庫首頁加入年度／等級／科目篩選、考試資訊搜尋與題幹／閱讀內容搜尋；搜尋結果可直接開始單題練習，search mode 已納入學習紀錄。
- 新增作答結果頁：顯示答對、答錯、正確率、用時與本次錯題，並可直接重做本次錯題。
- 12 號品質稽核文件補入 5O–5R 特殊題決策與驗收紀錄。

驗證結果：
- PR #3 的 parser／特殊題 CI 與 exam_v2／taxonomy CI 均通過。
- 真實 PDF artifact preview 成功，數量與特殊題品質檢查均符合預期。
- exporter 測試同時確認 subject_id、topic metadata 預設值與特殊題分流。
- 搜尋索引資料測試確認 9,109 筆索引恰好對應一般題庫、題目 ID 唯一、不包含答案／選項，且排除全部 41 題特殊題。
- 作答結果 renderer runtime test 已驗證正確率、用時與答錯題目呈現。
- 首頁已加入科目篩選與關鍵字搜尋初版。

尚待：
1. 最終逐檔審查 exporter／前端合併差異及資料契約。
2. 端到端驗收搜尋→單題練習、選卷→作答→結果→錯題→重做及到期複習。
3. 手機／桌面瀏覽器操作驗收與搜尋效能檢查。

main 尚未重建或更新正式題庫；整合分支已生成並提交 v0.3.1 網站資料。尚未部署，也未合併任何 PR。

## 10. 2026-12-18 使用流程防護修正

- 修正到期複習載入流程：原本使用會略過載入失敗試卷的寬鬆載入函式，可能在資料缺漏時只用部分題目開始複習。
- 現在改用完整載入；只要任一試卷載入失敗，或到期題目清單與一般題庫實際題目數量不一致，就停止建立場次並顯示錯誤提示，不會靜默進入不完整複習。
- 無到期題目時顯示明確空狀態。
- 程式提交：`0d7b19e5b84248a1f526a042bdb07dfd6798f31e`（`site/index.html`）。
- 程式提交後的整合 PR 自動化驗證已通過：storage／analytics／search-index 等測試 run `50213807082`、parser／特殊題回歸測試 run `50213807130`、v0.3.1 preview run `50213807188` 均成功。Preview 只產生 artifact，沒有部署。這些結果確認程式語法、既有回歸測試及資料預覽通過，但仍不等於真實手機／桌面瀏覽器端到端操作驗收。

下一個工作仍是完成搜尋／篩選及「整卷作答→結果→錯題本→重做→到期複習」端到端驗收，接著處理統計與備份流程。
