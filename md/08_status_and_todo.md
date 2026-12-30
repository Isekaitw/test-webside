# 08 目前進度與待辦


## 2026-12-30 內容去重進度（PR #16 已合併至 parser-v0.4）

已新增內容雜湊去重方案，尚待 GitHub Actions CI 與完整題庫重建驗收：

內容雜湊去重已合併至 parser-v0.4，PR #16 與合併後 push CI 均成功：
- 下載後以 PDF SHA-256 儲存至內容定址路徑；manifest 仍逐 URL 保留。
- parser 依試題與答案兩個 SHA-256 配對合併，解析一次，meta.sources 保留全部來源列。
- 年度 artifact 合併時再處理跨年度相同內容；解析內容不一致會中止，不會覆蓋。
- exporter、exam catalog、coverage audit 已調整為支援 canonical key 與多個來源 key。
- 年度 PDF archive 改為每份 archive 內相同 SHA-256 只封存一次；舊 archive 格式仍可還原。
- 新增 parser、archive、catalog、coverage、跨年度 artifact merge 的回歸測試。
- parser 抽取題幹／選項／答案的邏輯未變，暫不變更 PARSER_VERSION 0.4.0。

**目前尚未完成：** 尚未重新跑 101–115 年完整題庫；尚未檢查重建後的唯一 PDF 數、唯一試卷數、來源別名對應與網站目錄；尚未更新 main 或正式網站資料。parser-v0.4 的程式碼已具備去重功能，但舊題庫產物不會自動改變。



> 快照：2026-12-29。此頁已補入 12/20–12/29 全年度批次下載核對結果；架構細節見 [20](20_project_architecture.md)，開發順序見 [21](21_development_roadmap.md)。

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

## 11. 2026-12-18 首頁與複習流程改善

- 首頁篩選新增「清除篩選」，一次重設年度、考試等級、科目與關鍵字；按鈕補上 aria-label。
- 當篩選結果為空時，顯示明確提示，不再只留下空白試卷選單。
- 「關於」頁修正功能說明：不再把詳解、雲端同步或進階方案描述成即將推出；明確說明學習紀錄只保存在目前瀏覽器。
- 到期複習改為完整載入所有到期題目；遇到載入失敗或題庫 ID 數量不一致時停止，不建立部分場次。
- 新增首頁篩選重設／空結果及功能可用性說明的靜態回歸測試。
- 驗證：run `50214152106`（Python regression + browser answer logic）成功；run `50214152119`（Node storage／analytics／site syntax／search-index 與 Python metadata 工具測試）成功。較早的整合 preview run `50213956811` 成功產生 artifact；後續 UI-only 提交觸發的 preview run 被更新提交取消，未部署。
- 本輪程式提交：`0d7b19e`、`f1c1d09`、`040784b`、`ae5c6b1`、`0ed509d`、`7a3ea95`、`2e4a924`。均位於整合分支；沒有修改 main、沒有合併 PR、沒有部署。

下一步：繼續完成搜尋／篩選→單題練習，以及整卷作答→結果→錯題本→重做→到期複習的端到端流程；再驗收統計、備份與手機／桌面版。自動化測試通過仍不等於真實瀏覽器操作驗收。

## 12. 2026-12-18 篩選控制項無障礙標籤

- 年度、考試等級、科目下拉選單及關鍵字搜尋欄位已補上明確的 `aria-label`，方便螢幕閱讀器辨識。
- `tests/test_site_script_syntax.js` 已加入對應標籤的回歸斷言。
- 最新程式提交：`85d0489b3bddda09dc707752e0305c9bca9043b3`；測試提交：`8394a0782d91e5d6edd44e57a67b817791155ad2`。
- 截至本次紀錄，尚未取得這兩筆最新提交對應的新 CI run；前一輪的 Node／Python 測試（`50214152106`、`50214152119`）已通過，但不能視為已覆蓋這次新增的 aria-label 斷言。


## 13. 2026-12-18 隨機練習遵循搜尋條件

- 修正首頁關鍵字搜尋後的隨機練習候選集：過去只依「符合條件的試卷」抽題，可能抽到同一份試卷中不符合題幹關鍵字的其他題目。
- 現在隨機候選題目會同時遵循年度、考試等級、科目與關鍵字；關鍵字符合考試名稱／科目／試卷代碼時，該試卷題目可納入；符合題幹／閱讀內容時，只納入實際符合的題目。
- 隨機練習載入後會檢查每個索引題目是否都能在試卷資料中找到；資料不一致時停止，不會靜默少題開始。
- 新增純函式回歸測試，涵蓋題幹關鍵字、考試名稱與科目篩選的候選集。
- 首輪 CI run `50230051133` 的 Python regression tests 通過，但 browser answer-logic tests 因舊測試仍要求已移除的註解 `compact index first` 而失敗；preview run `50230051136` 因相同 regression test 失敗而未產生 artifact。這是過時測試斷言，不是功能測試指出候選篩選錯誤。
- 已更新 `tests/test_site_answer_logic.js`，改為檢查新候選篩選函式與索引一致性防護，提交 `3d9f4db0573a6cf78cb57031542911191048a834`。截至本次紀錄，尚未取得這筆修正提交後的新 CI run；storage／analytics 測試 run `50230051162` 已通過。
- 未做真實瀏覽器端到端操作驗收。


## 14. 2026-12-18 推薦、錯題與統計載入完整性

- 新增共用題目解析函式，會將載入成功且仍屬於一般計分題庫的題目與不可用 ID 分開計算。
- 推薦練習若推薦清單中有題目已不存在或不再符合一般計分資格，會停止開始場次並要求重新整理推薦，避免靜默縮減題數。
- 錯題本會明確提示已不在一般計分題庫的歷史錯題數量；試卷載入本身仍採嚴格模式，任何必要試卷讀取失敗就不顯示不完整清單。
- 到期複習只納入仍存在且符合一般計分資格的題目；舊版遺留或特殊題紀錄會排除，不會阻塞其他有效到期題目。
- 統計頁推薦候選題改用嚴格載入；必要試卷讀取失敗時顯示錯誤，不再使用會靜默跳過失敗試卷的載入函式。
- 新增嚴格題目匹配器回歸測試，涵蓋有效題、特殊／非計分題及不存在題目 ID。
- 本次修改尚待 CI；未做真實瀏覽器端到端驗收。


### 第 14 節 CI 補充紀錄

- Run `50277405672`：Python regression tests 與 browser answer-logic tests 均成功。
- Run `50277405691`：parser regression、既有 PDF 重新解析、網站資料匯出及 preview artifact 上傳均成功；這只是預覽 artifact，沒有部署。
- Run `50277405594`：Node 測試在新增 matcher 測試的函式擷取斷言失敗；原因是測試正規表示式未允許函式參數逗號後的空格，並非 matcher 行為測試失敗。
- 已修正測試正規表示式，允許逗號後空白；提交 `334938602046de74e61f7ad0886f869bc782ec8f`。此修正提交後尚待新的 storage／analytics CI 結果。

- 進一步檢查發現第一版正規表示式修正仍多跳脫了一層，故尚未算完成修正；已再次修正為正確的 JavaScript regex，提交 `5ed976e6a0ea1657f4cfa6718e68096c23322c60`。需以此提交後的 CI 作為最終測試結果，目前尚無新 run。

- Run `50277610613`：Python regression tests與browser answer-logic tests通過；run `50277610579`：parser regression、PDF re-parse、網站匯出與preview artifact成功。
- Run `50277610602`：Node測試發現另一條既有靜態斷言仍要求統計頁使用寬鬆的 `papers()`，與本次改成嚴格載入的設計相反。已移除該過時斷言，保留新嚴格載入斷言，提交 `7d565cec717372feb8185a7df4bda5db8f93012f`；等待下一輪storage／analytics CI確認。


### 第 14 節最終驗證結果

- Run `50277714720`：Python regression tests 與 browser answer-logic tests 全部成功。
- Run `50277714896`：Node storage／analytics／site syntax／taxonomy／search-index 測試，以及全部 Python metadata 工具測試成功；新增 matcher 回歸測試已通過。
- Run `50277405691`：與本次網站程式修改相同的程式碼版本已完成 parser regression、PDF re-parse、網站資料匯出與 preview artifact 上傳；artifact `website-preview-v03` 成功產生，未部署。
- Run `50277715024` 因後續提交更新而取消，並非測試失敗；前一個 preview run `50277405691` 已成功。
- PR #3 仍維持 draft、未合併、未部署；以上結果只代表自動化測試與預覽輸出，不代表真實瀏覽器端到端驗收。


## 15. 2026-12-19 學習紀錄備份還原流程（待 CI）

- 原有資料匯出維持 JSON 格式，新增備份檔還原入口。
- 選取檔案後先解析 JSON、檢查匯出 envelope 與 schema version，再檢查題目進度、練習場次、作答事件的結構、重複 ID、場次與作答紀錄關聯及計數一致性；預覽題目進度、作答紀錄與場次筆數，不會在選檔時直接寫入。
- 匯入採完整覆蓋，不做自動合併。預覽後先由使用者單獨啟動目前紀錄備份下載，再由使用者確認已保存備份，最後還需通過覆蓋確認對話框才寫入匯入資料。若 localStorage 寫入失敗，不替換頁面中的 DATA／STATE。
- 新增 storage module 的備份驗證函式與回歸測試，並新增網站匯入流程靜態測試。
- 前一版匯入流程提交 `c8dfcbe` 的 CI：Run `50441377178`（storage／analytics／site syntax／taxonomy／search-index Node tests 與 Python metadata 工具測試）、Run `50441377188`（Python regression 與 browser answer-logic tests）、Run `50441377191`（parser regression、PDF re-parse、網站資料匯出與 preview artifact）均成功；artifact `website-preview-v03` 已產生，未部署。
- 隨後再加強為「先下載備份→使用者確認已保存→再確認覆蓋」兩階段流程，新增靜態測試；此最新改動尚待新一輪 CI。
- 尚未完成實際瀏覽器下載／檔案選取／匯入操作驗收。匯入前的備份下載仍需使用者確認檔案已保存。
- 本輪修改只在 `integration/exam-v2-parser-v03`；未合併、未部署。


## 16. 2026-12-19 備份還原安全性補強

- 保留既有 JSON 備份格式與「先預覽→先下載目前紀錄→使用者確認已保存→二次確認覆蓋」流程，不改成自動合併。
- 還原檔案新增 5 MB 上限，避免超大 JSON 在瀏覽器端造成不必要的記憶體負擔；超限時不解析、不寫入。
- 匯入確認時再次驗證資料，避免預覽後資料物件被改動而直接寫入。
- 寫入後重新從 localStorage 讀回，重新驗證 schema，並比對讀回內容與匯入內容；只有完全一致才切換頁面中的 DATA／STATE 並顯示匯入完成。
- 若讀回驗證失敗，不切換頁面資料，顯示警告並停用本次頁面寫入狀態，避免使用者誤以為還原成功後繼續作答。
- 匯入驗證新增「同一場次同一題不可重複出現作答事件」檢查，避免重複題目紀錄通過場次總數檢查。
- 新增 storage regression test 與網站靜態測試，涵蓋重複題目作答、檔案大小限制、寫入後讀回驗證。
- 本輪提交：`9dc91b8`（storage validator）、`1cd560f`（storage tests）、`c4d0d0d`（網站匯入讀回驗證）、`4713c3f`（網站靜態測試）。
- 最新驗證（head `57c570d1d25f7990cb9e9e23e46d1cdcaf5d616e`）：Run `50442517481` storage／analytics／site syntax／taxonomy／search-index 與 Python metadata tests 成功；Run `50442517492` Python regression 與 browser answer-logic tests 成功；Run `50442517477` parser regression、PDF re-parse、網站資料匯出及 preview artifact 成功。Artifact `website-preview-v03` 已產生，未部署。
- 已由 Chromium browser E2E 實際完成匯出、選檔、預覽、匯入前備份、確認覆蓋與讀回驗證；其他瀏覽器引擎（Firefox／WebKit）及實體裝置尚未測試。


## 17. 2026-12-19 練習流程完整性檢查

- 整份試卷開始前，先比對實際載入題數與首頁索引記錄的預期題數；若不一致，停止建立場次。
- 練習入口不再靜默過濾不符合一般計分資格的題目；只要題目清單有非計分題或重複題號，整場就不開始，避免使用者以為完成整份試卷但實際少題。
- 作答事件必須成功加入目前場次後，才更新該題的複習狀態；若事件被 storage module 拒絕，停留在本題並顯示錯誤，不把它算進本次成績。
- 前往下一題前必須已選答案；最後一題結束時必須成功關閉場次，否則不顯示完成結果。瀏覽器儲存失敗仍會顯示儲存提醒，並保留目前頁面記憶體中的結果供使用者匯出。
- 新增完整兩題練習場次的「作答事件→完成場次→備份驗證」round-trip 測試；新增網站端靜態回歸測試，檢查整卷題數、重複題號、作答事件寫入與場次關閉防護。
- 本節提交：`89cf55d`、`cb6d861`、`6f171c5`、`ee88f28`、`ba9e042`、`675b46a`、`0a123ff`、`57c570d`。其中 `0a123ff` 前的 CI 曾因舊測試仍要求舊版篩選註解／舊錯誤文案而失敗；已更新斷言，最終以 `57c570d` 對應的三組 CI 作為驗證依據。
- 最新 CI：Run `50442517481`、`50442517492`、`50442517477` 均成功；preview artifact `website-preview-v03` 成功產生，沒有部署。
- 已完成 Chromium 桌面 viewport（1365×900）與手機 viewport（390×844）的端到端操作及水平溢位檢查；尚未在實體手機或 Firefox／WebKit 等其他瀏覽器引擎驗收。


## 18. 2026-12-19 Chromium 桌面／手機端到端驗收

- 新增 `tests/test_browser_e2e.js` 與 `.github/workflows/test-browser-e2e.yml`，在 PR 自動啟動 Chromium，透過本機靜態伺服器實際操作網站。
- 桌面流程已驗證：整卷入口與題數、題幹搜尋、單題作答與結果、錯題重做、錯題本重做、到期複習、統計頁、JSON 備份匯出、選檔預覽、匯入前備份下載、二次確認覆蓋、寫入後讀回與內容比對。
- 手機 viewport 390×844 已驗證首頁、作答頁、統計頁無水平溢位；桌面 viewport 1365×900 亦通過。
- 端到端測試發現並修正兩項真實網站問題：
  1. `storage-v2.js` 與 `learning-analytics.js` 都在 classic script 全域宣告 `const api`，第二個模組載入時發生 SyntaxError，導致 `LearningAnalytics` 不存在、作答事件無法完成。兩個模組已各自包在 IIFE 中，仍透過 `globalThis.ExamStorageV2` 與 `globalThis.LearningAnalytics` 對外提供 API。
  2. 手機首頁文件寬度達 540px（viewport 390px），已調整導覽列、篩選 select 與 flex row 的寬度限制及換行規則。
- 最新 CI（head `4df9584f0a8e8e08c4cffba935d9b9754cdf84e6`）全部成功：
  - Run `50444210439`：storage／analytics／site syntax／taxonomy／search-index 與 Python metadata tests。
  - Run `50444210419`：Python regression 與 browser answer-logic tests。
  - Run `50444210417`：Chromium 桌面／手機端到端流程。
  - Run `50444210431`：parser regression、PDF re-parse、網站資料匯出與 preview artifact。
- Preview artifact `website-preview-v03` 已產生，未部署。
- 本節相關主要提交：`5d38a92`（E2E 測試與 workflow）、`2949400`／`3a08131`（模組作用域修正）、`4eb48e7`（手機版溢位修正）、`4df9584`（清理測試診斷輸出並保留執行期錯誤斷言）。
- 驗收範圍限制：目前是 GitHub Actions 上 Chromium headless 的桌面／手機 viewport；未測 Firefox、WebKit、實體 Android／iOS 裝置及不同瀏覽器的下載權限差異。

## 15. 2026-12-19 首頁版面與帳戶入口預留

- 首頁桌面版改為練習設定／搜尋主欄與今日複習側欄，窄螢幕自動改為單欄；整體內容最大寬度由 760px 擴至 1120px，卡片間距與內距縮小。
- 頁首新增「登入／註冊」與「會員方案」入口。現階段僅顯示尚未開放說明，不收集密碼、個資或付款資訊，也不假裝已完成登入或訂閱。
- 修正範圍練習初始化仍存取已移除的 `#fp` 試卷選單，可能使首頁篩選流程中斷的殘留引用。
- 新增瀏覽器 E2E：檢查帳戶／會員入口只顯示說明、沒有密碼欄位；新增靜態測試防止 `#fp` 殘留。
- 程式提交：`b0eda259e69ce1b87c5c33e763d0bb8a6c0a6a70`；E2E 提交：`27c7059e9e83d0009f1227fb64f85ba2656675a0`；靜態測試提交：`a373de6595bf037a54d2f6e0514536173b0beb4e`。
- 程式碼驗證提交 `a373de6595bf037a54d2f6e0514536173b0beb4e`：Browser E2E run `50457721615` 成功（桌面與手機流程）、parser/site contract run `50457721682` 成功、storage run `50457721712` 成功、v0.3.1 preview run `50457721611` 成功產生 artifact；preview 不部署網站。
- 帳戶、雲端同步與會員功能仍未實作。正式收集帳戶資料或提供商業訂閱前，須先確定符合商業用途的網站託管與隱私／資料保護架構；GitHub 僅繼續作為原始碼與版本管理平台。

## 19. 2026-12-19 篩選與隨機抽題邊界驗收

- 新增複合篩選端到端檢查：年度、考試等級、科目與題幹／閱讀內容關鍵字同時生效，並逐題確認候選題目符合所有條件。
- 驗證切換考試等級時，若原科目不適用於新等級，科目選擇會自動清除，選單只保留新等級可用科目。
- 驗證題數邊界：抽 1 題、抽取範圍內全部題目、超過可抽題數時拒絕開始；實際完整範圍案例含 250 題，並確認同一場次沒有重複題號。
- 驗證無符合結果時顯示 0 題並停用開始按鈕；清除篩選後年度、等級、科目與關鍵字均恢復空白，題庫範圍重新計算。
- 新增靜態候選題測試，涵蓋複合條件、閱讀內容、考試名稱 metadata 關鍵字、單字元 metadata 搜尋與空結果。
- 本切片沒有發現需要修改網站篩選／抽題邏輯的程式缺陷；修正的是 E2E 測試定位器，改以穩定的 `#clearFilters` ID 操作具有 aria-label 的清除按鈕。
- 最新驗證 head：`db09c7a4a56d78233f847c706327add839086627`。
  - Browser E2E run `50461803988`：成功（桌面／手機流程及本輪新增邊界驗收）。
  - Multi-answer／site answer contract run `50461803965`：成功。
  - Storage v2 run `50461803970`：成功。
  - v0.3.1 preview artifact run `50461803975`：成功產生預覽 artifact，沒有部署。
- PR #3 仍為 Draft、未合併、未部署。

下一步：進入整體 UX 操作細節檢查，優先檢查篩選狀態、載入／錯誤提示、按鈕可理解性、長題幹與長選項的閱讀體驗；不新增帳戶、雲端同步或付費功能。

 
## 20. 2026-12-19 練習首頁、篩選與導覽重整

- 年度篩選改為勾選式多選；「全部年度」與個別年度互斥。選擇全部年度時個別年度選項停用並反白；選擇任意年度後可繼續多選，但「全部年度」停用並反白。沒有選擇任何年度時顯示明確提示並停用開始練習。
- 科目篩選只使用試卷原始 `subject` metadata，並將全形／半形括號正規化，避免同一科目因標點差異重複。個人化頁不再展示未完成逐題標註的額外知識點分類；原始資料與學習紀錄未刪除。
- 移除首頁關鍵字搜尋欄、搜尋結果與單題搜尋入口。既有題目索引檔仍只供隨機抽題建立候選題池，不再提供關鍵字查找。
- 首頁與特殊給分題瀏覽整合到「練習」；練習頁內含「開始練習、勘誤題目、相關法條修正、複習」。相關法條修正目前是清楚標示尚無核實資料的預留頁，不會顯示未確認內容。
- 頂部導覽順序調整為「練習、錯題總覽、個人化、關於、登入／註冊、會員方案」。登入與會員入口仍只是說明頁，不收集帳密或付款資訊。
- 頁面改為固定頂部橫幅、主內容區獨立垂直捲動；捲動條從橫幅下方開始，內容區滿版，內層內容維持置中與最大寬度。
- Chromium E2E 已驗證：全部年度與多年度互斥規則、年度多選、科目依年度／等級更新、空年度範圍、抽題與作答閉環、錯題總覽、到期複習、勘誤頁、法條修正預留頁、個人化備份還原、桌面／手機水平溢位與捲動區域。
- 最新驗證 head：`46f96f58457ed52d5179a635fc0b142eef34ca7a`。
  - Browser E2E run `50465953798`：成功。
  - Multi-answer／site answer contract run `50465953790`：成功。
  - Storage v2 run `50465953856`：成功。
  - v0.3.1 preview artifact run `50465953968`：成功產生 artifact，沒有部署。
- PR #3 仍為 Draft、未合併、未部署。

本階段完成後，下一步是進一步檢查長題幹／長選項的閱讀體驗與不同瀏覽器（Firefox、WebKit）行為；帳戶、雲端同步、付費與正式部署仍不在本階段範圍。


## 21. 2026-12-19 年度預設與共用範圍篩選介面

- 練習頁年度初始狀態改為全部未勾選；使用者必須自行勾選一個或多個年度，或明確勾選「全部年度」後才能開始抽題。清除篩選也回到全部未勾選，不再自動切換為全部年度。
- 建立共用年度／考試等級／考試科目範圍篩選介面，套用於勘誤題目、相關法條修正、複習與錯題總覽。各頁依各自資料集顯示篩選結果；法條修正目前仍無已核實資料，僅顯示空資料提示，不虛構內容。
- 勘誤題目與錯題／複習項目的科目欄位由對應試卷 metadata 取得；年度、等級、科目條件共同過濾，錯題重做與到期複習只會使用目前篩選結果。
- 更新 Browser E2E：檢查初始年度全空、開始按鈕停用、清除後回到全空，以及錯題、勘誤、法條修正、複習頁均出現相同範圍篩選控制。
- 目前已完成程式與測試程式的 JavaScript 語法檢查；GitHub connector 提交未觸發可查詢的 PR workflow runs，因此尚不能宣稱 Browser E2E／完整 CI 已實際執行通過。需以後續 CI 或本機 Chromium 實跑作最終驗收。
- 程式提交：`d24443b95bbdd83df040778dbd3377de43741e32`；Browser E2E 測試提交：`a3adc3d0e883d6d867d92f30f7994c6c680cd656`。
- PR #3 維持 Draft、未合併、未部署。


## 22. 2026-12-19 考試與類科篩選改版

- 開始練習不再讓使用者直接選「考試科目」；改為選擇考選部來源清單中的「考試及等別」，再以核取方塊複選類科。
- 新增 `site/data/exam_catalog.json`，以 `ExamQandA_Csv.csv` 的考試代碼及試題網址 `s` 參數對應試卷，保留官方類科代碼與名稱。
- 目前網站索引 183 份試卷全部成功對應，未匹配 0 份。類科選擇會轉成試卷 key 集合，再限制隨機候選題目，不是只改顯示文字。
- 官方原始「考試及等別」標籤正規化為 10 個一致選項，原始標籤保留於 `source_levels`；「全部類科」與個別類科互斥，類科清單可捲動。
- 新增 `scripts/build_exam_catalog.py` 作為可重現的資料生成工具，並將資料一致性測試納入 CI。
- 共用範圍篩選同步改成考試／類科，不再使用科目下拉選單。
- 新增 Browser E2E 情境，使用高考三級／一般行政核對年度多選、類科選擇及抽題候選集。
- 已完成 JavaScript 語法解析檢查；GitHub Actions 尚未回報本輪新提交的 workflow runs，不能宣稱完整 CI 或 Chromium E2E 已通過。
- PR #3 仍為 Draft、未合併、未部署。
## 23. 2026-12-19 類科與科目篩選調整

- 首頁流程調整為「年度 → 考試及等別 → 可搜尋類科單選 → 科目複選 → 抽題」。
- 類科選項由官方考試／類科對照資料提供；科目選項依所選類科與試卷 subject_id／subject 動態產生。
- 抽題同時套用年度、考試、單一類科與至少一個科目，科目多選採聯集。
- 移除「全部類科」及「全部科目」選項；共用瀏覽範圍可不指定類科／科目。
- 已更新 Browser E2E、候選題純函式測試與前端標記測試；程式碼測試提交 `b2679f3` 的四組 GitHub Actions 均通過：Browser E2E `50500240637`、answer-contract `50500240679`、storage `50500240652`、preview artifact `50500240638`。
- PR #3 維持 Draft，未合併、未部署。

## 24. 2026-12-20 全科目測驗題來源盤點與批次收集入口

- 既有 `exam_pipeline.py` 保留預設科目「法學知識與英文」，新增 `--subject all`，讓原有 PDF 下載、manifest 續跑、題幹／選項／答案解析及快取流程支援來源 CSV 的所有科目；題型仍預設限制為「測驗題」，不把申論題交給選擇題解析器。
- 新增 `--year`，可用民國年度分批，例如 `python exam_pipeline.py run --subject all --year 115 --workers 2`。同一年度重跑會沿用下載 manifest，略過已完成檔案。
- `coverage_audit.py` 改成預設盤點所有科目的測驗題，另產出 `coverage_by_subject.csv`、`coverage_by_year.csv`、`coverage_by_paper.csv`、`coverage_by_exam_subject.csv` 與 `summary.json`。來源中缺答案網址的紀錄會保留並標示，避免在盤點時消失。
- 來源範圍為目前分支 `ExamQandA_Csv.csv` 中的「測驗題」：15,919 筆來源列、依考試代碼及節次去重後 4,228 份試卷、332 個不同的完整科目名稱版本，年度 101～115。4,228 份均有標準答案 URL。
- 現有資料已下載／解析／網站匯出 183 份、9,109 題一般題；其餘 4,045 份尚未下載。全科目盤點結果是以 CSV 為比對母體，不能證明 CSV 已涵蓋歷年所有曾舉辦的考試。
- 年度分布（來源試卷／目前已下載）：
  | 年度 | 來源試卷 | 已下載 | 尚缺 |
  |---|---:|---:|---:|
  | 101 | 345 | 14 | 331 |
  | 102 | 335 | 15 | 320 |
  | 103 | 285 | 12 | 273 |
  | 104 | 289 | 14 | 275 |
  | 105 | 269 | 12 | 257 |
  | 106 | 312 | 15 | 297 |
  | 107 | 267 | 11 | 256 |
  | 108 | 277 | 14 | 263 |
  | 109 | 277 | 12 | 265 |
  | 110 | 268 | 12 | 256 |
  | 111 | 261 | 12 | 249 |
  | 112 | 254 | 13 | 241 |
  | 113 | 201 | 9 | 192 |
  | 114 | 303 | 10 | 293 |
  | 115 | 285 | 8 | 277 |
- CI Run `50574365537` 成功：全科目來源盤點、既有 PDF v0.3.1 重新解析、網站資料匯出及稽核報表生成。
- 年度篩選修正後 CI Run `50574665496` 成功：Python regression tests、browser answer-logic tests、PDF re-parse、site export、AI review preparation 與 all-subject coverage audit 均通過。
- 本輪沒有啟動 4,045 份缺漏 PDF 的大批下載，也沒有把新試卷公開匯入網站。下一步應依年度分批下載與解析，並在公開匯出前逐類確認資料權利及解析品質。
- PR #3 仍為 Draft，未合併、未部署。



## 18. 2026-12-29 全年度題庫批次下載復原

### 舊批次實際結果（GitHub Actions run 50596519857）

- 民國 101–114 年共 14 個年度 job 成功完成下載與解析，年度 summary 合計 15,231 組。
- 民國 115 年 job 解析成功 687 組，但另有 1 組官方 PDF 連續三次下載失敗，因此該年度 job 失敗。
- 跨年度合併 job 因年度矩陣未全部成功而被跳過；網站題庫沒有因此更新。
- 14 個成功年度曾各自上傳 `year-101` 至 `year-114` artifact；115 年當時未上傳完整年度 artifact。
- 2026-12-29 已逐一嘗試下載可確認的年度 artifact，GitHub API 全部回傳 404；舊 artifact 已過期，無法從該次 Actions 執行復原。
- 這批 14 年成果沒有被證實已提交到 Git 分支；目前整合分支網站題庫仍是 183 份試卷、9,109 題一般題。不可把舊批次處理量當成目前正式題庫量。

### 復原處理

- 已修正 `.github/workflows/rebuild-v03.yml`：年度 artifact 保存期由 7 天延長為 90 天。
- 年度 artifact 上傳步驟改為即使下載／解析失敗也執行，並允許上傳部分成果，避免失敗年度的診斷資料直接消失。
- 本次 workflow 修正提交：`d0d56cd795e0b523de15e2243969f5c5221e5183`。
- 修正 workflow 後自動觸發全年度重建：Actions run `52433312255` 因原 workflow 的 heredoc 縮排錯誤，在前置驗證階段失敗，沒有開始下載。已修正縮排，新的 run `52433441536` 前置測試全部通過，15 個年度 job 已啟動（目前 4 個執行中、11 個排隊）。舊 artifact 已過期，因此此輪會重新下載來源。
- 本輪完成前不得宣稱題庫已完整；必須確認 15 個年度均成功、合併與 coverage audit 通過，且生成資料已提交至整合分支。

### 後續驗收條件

1. 15 個年度來源均有完整的試題與答案 PDF manifest 記錄。
2. 15 個年度解析結果全部成功，沒有 failed URL。
3. 合併檢查確認來源、下載、解析數量一致。
4. 網站匯出、年度／類科目錄與全科目 coverage audit 全部通過。
5. 完成資料提交後，再核對實際網站索引與特殊給分題資料數量。
6. PR #3 仍維持 draft；不得因題庫重建自動合併或部署。


## 25. 2026-12-30 v0.4 完整題庫重建前置修正

- Parser 分支維持 v0.4.0；PR #11 已合併至 `parser-v0.4`（commit `12e0622e7ee1142495652bc3cbbcecbea4bb8c75`）。`scripts/refresh_official_source.py` 現在會重試官方 CSV 更新，更新仍失敗時才使用經欄位及 101–115 年份驗證的已提交快照；失敗或無效資料不會覆蓋快照。
- v0.4 完整重建 workflow 位於 `main` 的 `.github/workflows/rebuild-v04.yml`，實際 checkout 與建置分支是 `parser-v0.4`。PR #12 已合併至 `main`（commit `80efc07c523140db13e8cf2c21173db0a8966d3b`），修正建置結果回寫目標，避免把生成題庫提交到 `main`；同時修正已知排除一份來源試卷時的 PDF 數量門檻，並移除舊批次 Run ID。
- PR #11 的 parser／資料契約測試曾全部通過；PR #12 為 workflow 設定修正，未取得專用 CI run。
- **完整 101–115 年重建尚未啟動。** 先前 Run `52648079341` 是 PR #11 合併前的舊失敗紀錄，不代表修正後重建失敗。現有 GitHub 工具沒有 workflow_dispatch 啟動能力，因此尚不能由此連線代按「Run workflow」。
- 啟動入口：GitHub Actions「Build complete question bank v0.4」；選擇 branch `main`、year `all`，再按 Run workflow：https://github.com/Isekaitw/test-webside/actions/workflows/rebuild-v04.yml
- 啟動後的完成條件仍是：101–115 年度 job 全部成功、來源／下載／解析數量一致、合併匯出及 coverage audit 通過，並確認生成資料提交到 `parser-v0.4`。完成前不得宣稱完整題庫已更新，也不部署網站。


## 26. 2026-12-30 第五選項 E 標記修正

- 第一輪解析品質抽查已確認：107 年度 v0.4.0 輸出中有 38 題把私用字元 U+E190 當作一般文字保留；該字元實際位於 D、E 兩個選項的邊界，導致 D/E 合併，並同時觸發 `HARD:answer_not_in_options`、`HARD:text_not_conserved`、`HARD:private_use_chars`。
- PR #14 已合併至 `parser-v0.4`，merge commit `f070f56141ef441d9775b14db3c590803e2a9474`。修正是將 U+E190 加入選項邊界標記集合，並新增回歸測試確認五個選項及 A–E 標籤。
- PR #14 的兩組 CI 均成功：Validate parser v0.4（Run `52715113514`）及 Multi-answer/site answer contract tests（Run `52715113475`）。
- 依現有 107 年度 artifact 模擬套用修正，38 題可解除上述三項 HARD 旗標；該年度 REVIEW 題目數預期由 6,356 降至 6,318。這是舊 artifact 上的模擬結果，尚未代表重新解析後的正式統計。
- 107 年度其餘 208 題 `HARD:answer_not_in_options` 尚未證實可由同一修正處理；不能直接放寬答案檢查。剩餘 4 題私用字元／文字未保留問題也需分別核對。
- 101、107 年度大量 `HARD:answer_missing` 與 `HARD:option_boundary_ambiguous` 涉及答案表對位及無標記版面切分。雖然程式已有順序式答案序列，但目前沒有經原始 PDF 驗證的安全套用條件；暫不啟用全域 fallback，以免答案錯位。
- **尚未重新解析整批 PDF**。修正已合併且測試通過；需在下一次 v0.4 完整重建／解析時，用原始 PDF 重跑並重新統計所有旗標，再決定其他旗標是否可由程式修正。
