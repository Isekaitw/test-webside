# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)、[12 題庫品質稽核](12_quality_audit.md)、[13 AI 審查資料包](13_ai_review_pipeline.md)、[14 題庫涵蓋範圍稽核](14_coverage_audit.md)、[15 人工修正 PDF 核對紀錄](15_manual_fix_verification.md)

> 快照時間：2026-12-15。依 GitHub `main` 分支檔案與 Actions 執行結果整理；使用者本機檔案是否同步未知。

## 1. 已完成

| 項目 | 結果 | 證據 |
|---|---|---|
| 解析程式版本回復 | 三份解析程式均為 v0.2，內容一致 | `exam_pipeline.py`、`exam_pipeline_v02.py`、`upload/exam_pipeline.py` |
| v0.2 全量解析 | 183 份、9,150 題；OK 8,777、CAUTION 338、REVIEW 題目 35 | `work/output/summary.txt` |
| 網站題庫匯出 | 183 份、9,142 題；8 題排除 | `site/data/index.json`、`site/excluded.csv` |
| 人工修正對應與官方核對 | 41 筆均能對應網站匯出題目；已核對 37/41（另新增 104120_0309#2、#30、101170_0102#16、111090_0116#7），尚餘 4 筆：102140_0220#44～47 | `manual_fixes.json`、`md/15_manual_fix_verification.md` |
| AI 審查資料包 | JSONL、完整 CSV、AI-only、人工確認、排除清單及 prompt 已產生 | `work/output/ai_review/` |
| AI 審查資料完整性修正 | 最新 Actions 驗證：排除 8、人工修正 41、人工確認清單含 41 筆修正；三項完整性檢查均為 true | run `49074674772` |
| Actions 自動化 | 保留手動觸發；來源程式／資料變更時自動重建；加入 concurrency 與 push 前 rebase | `.github/workflows/rebuild-v02.yml`、run `49073831911` |
| 題庫涵蓋範圍稽核 | 來源 CSV 符合預設篩選的 183 份試卷（民國 101–115 年）全部下載、解析並匯出；5,813 列來源資料、9,150 題解析、9,142 題網站可用 | `coverage_audit.py`、`work/output/coverage/`、run `49084355344` |

## 2. AI 審查資料包

輸出位置：`work/output/ai_review/`

- `ai_review.jsonl`：主要 AI 審查輸入。
- `ai_review.csv`：完整試算表。
- `ai_only_review.csv`：AI 初步檢查清單，不包含已有人工修正、需要人工核對的題目。
- `human_confirmation.csv`：HARD、排除、長題幹、人工修正及試卷層級警示。
- `excluded_review.csv`：8 題排除紀錄。
- `summary.json`：分類與旗標統計、資料列數及完整性驗證結果。
- `AI_REVIEW_PROMPT.md`：交給 AI 的檢查指示。

最新程式會在輸出前驗證 41 筆人工修正是否全部進入審查包及人工確認清單，以及 8 筆排除題是否全部出現在審查包；若有缺漏就停止，不會回報成功摘要。已由 Actions 實際執行驗證：排除 8、人工修正 41、人工確認清單人工修正 41；三項 validation 全部 true。

## 3. 仍待完成的品質工作

### P0 — 原始 PDF 品質核對

1. ~~核對 `101090_0401#42` 的 745 字長題幹~~（已完成：修正後長題幹清單為 0 題）。
2. `102140_0220#44～47` 4 題官方 PDF 尚無法讀取，維持 `CANNOT_VERIFY`；不可用快取或第三方資料代替。
3. 抽查 8 題排除紀錄；未核實前不要放寬排除條件。
4. 抽查多答案、更正答案及 passage／英文題旗標。
5. 依年度、版面與題型分層抽樣核對題幹、選項及答案。

### P1 — 網站功能驗收

1. 確認網站能載入 183 份試卷及其 JSON。
2. 測試選卷、作答、隨機抽題、立即批改、多答案題及 CAUTION 提醒。
3. 測試錯題本、統計、重新載入及手機版面。
4. 決定網站部署位置；Actions 成功不代表網站已公開上線。

## 4. 暫緩項目

- 不修改 parser、不升 `PARSER_VERSION`，除非原始 PDF 核對找到可重現的系統性錯誤。
- 不刪除 v0.2／v0.3 快取、PDF、manifest 或人工修正檔。
- AI 審查結果僅供參考，不自動寫回正式題庫。

## 5. 最近執行紀錄

- 2026-12-13：完成第二批官方 PDF 核對，`103080_0112#1`～`#7` 題幹、選項及標準答案 7/7 相符；人工修正官方核對累計 12/41。詳見 [15_manual_fix_verification.md](15_manual_fix_verification.md)。

- 2026-12-13：新增 `coverage_audit.py`，交叉比對官方來源 CSV、manifest、解析 JSON 及網站索引；183/183 份來源試卷均已下載、解析及匯出，涵蓋民國 101–115 年；Actions run [49084355344](https://github.com/Isekaitw/test-webside/actions/runs/49084355344) 成功。

- 2026-12-13：依考選部原始試題 PDF 第 4 頁及標準答案 PDF，修正 `101090_0401#42` 至 `#46` 的共用文章；長題幹由 1 降為 0，Actions run [49074674772](https://github.com/Isekaitw/test-webside/actions/runs/49074674772) 成功。

- 修正程式後第一次自動執行已成功產生完整統計，但推送遇到遠端更新衝突；workflow 已加上 `git fetch` + `git rebase origin/main` 再推送。
- 修正後自動觸發 run：[49073831911](https://github.com/Isekaitw/test-webside/actions/runs/49073831911) 成功。
- 最新產出 commit：[23c8914ca0fdf20074ab4047adf33f55ad0ff4d9](https://github.com/Isekaitw/test-webside/commit/23c8914ca0fdf20074ab4047adf33f55ad0ff4d9)。
- AI 審查程式修正 commit：`4ad537fb5efd9cac93bcdd8ab817c76c8657a5de`。

- 2026-12-14：完成第三批官方 PDF 核對，103080_0111 第 25、29、31～37、39～50 題共 21 筆核對相符；補足第 47～50 題官方「答案內容不重複」題組指示。累計 33/41，當時尚餘 8 筆；首次更新後網站匯出已由 Actions run [49213360227](https://github.com/Isekaitw/test-webside/actions/runs/49213360227) 成功重建並檢查；其後再依 PDF 補正第 25、29 題題幹，第二次重建 run 49213531543 執行中。

- 2026-12-14：嘗試核對 `102140_0220#44～47`，考選部官方 PDF 端點目前無法由查詢工具讀取，4 題維持 `CANNOT_VERIFY`，未改正式資料。另找到 `104120_0309` 的一份官方答案頁線索，但其 `c=142` 與 cache URL 的 `c=141` 不一致，且缺對應試題 PDF，故不計入核對數；當時仍為 33/41。

## 6. 下一步

題庫涵蓋範圍稽核已完成：預設篩選範圍內的 183 份來源試卷全部下載、解析及網站匯出，年度為民國 101–115 年。人工修正已核對 37/41，剩餘 4 題 `102140_0220#44～47` 暫列 `CANNOT_VERIFY`；排除題已抽查 7/8，剩餘 `102190_0204#39` 待重新讀取官方答案 PDF。下一步先改善排除原因標籤，再分層抽查 CAUTION／REVIEW，最後做網站瀏覽器驗收。


## 7. 2026-12-15 全專案盤點補充

依 GitHub `main` 重新檢查主要目錄及產出：

- 正式網站題庫：183 份、9,142 題；解析器輸出：183 份、9,150 題；排除 8 題。
- 解析摘要：OK 8,777、CAUTION 338、REVIEW 題目 35；另有 1 筆試卷層級警示。
- 人工修正 41 筆，官方 PDF 已核對 37 筆，尚餘 4 筆；長題幹異常 0 題。
- PDF 376 份、manifest 376 筆資料列、cache 366 份（v0.2 及 v0.3 各 183）。
- parser 三份備份內容一致，正式版本 v0.2。
- 新增四份根目錄原始 JSON 的歸檔副本說明：`site/data/imported/README.md`；新增完整盤點：`md/16_project_audit.md`。
- 已更新根目錄 README 的過期統計。未搬動或刪除原始 JSON、正式題庫、PDF、cache 或解析輸出。

### 下一步執行順序（2026-12-15 更新）

1. **小幅修正排除原因標籤**：將 `accepted_answers=[\"ALL\"]` 顯示為 `all_answers_accepted`，保留排除行為與題庫數量不變；先補核 `102190_0204#39` 官方答案 PDF，再執行。
2. 分層抽查 35 題 REVIEW 與 338 題 CAUTION，記錄實際錯誤類型及比例。
3. 進行網站瀏覽器與手機版驗收；確認錯題本、統計、多答案、CAUTION 提示及資料持久化。

目前不重跑全量下載、不清除 cache、不升 parser 版本，也不自動把 AI 審查結果寫回正式題庫。詳細目錄與風險見 [16_project_audit.md](16_project_audit.md)。


- 2026-12-15：追加取得並核對官方 PDF：`104120_0309#2、#30`、`101170_0102#16`、`111090_0116#7` 共 4 筆，題幹、選項及答案均相符（111090_0116 使用官方更正答案）。累計更新為 **37/41**；目前只剩 `102140_0220#44～47` 4 題因官方 PDF 端點無法讀取而維持 `CANNOT_VERIFY`。詳見 [15_manual_fix_verification.md](15_manual_fix_verification.md)。

### 2026-12-15 核對進度更新後的下一步

1. 保留 `102140_0220#44～47` 為 `CANNOT_VERIFY`，待取得可讀取的官方試題與答案 PDF 後再核對，不以其他資料代替。
2. 排除題稽核結果：7/8 題官方確認一律給分，1 題 `102190_0204#39` 待重新讀取官方答案 PDF。排除邏輯合理，但原因標籤不夠精確。
3. 下一步先修正原因標籤（不改排除規則），再分層抽查 CAUTION／REVIEW，最後做網站瀏覽器與手機版驗收。


- 2026-12-15：完成 8 題排除紀錄抽查。7 題官方答案 PDF 明確註記「一律給分」，其餘 `102190_0204#39` 因官方答案 PDF 本輪無法讀取而維持待核對。8 題在 cache 中均有四個選項，排除原因實為無唯一計分答案；目前 exporter 的 `no_usable_answer_or_options` 標籤不夠精確。建議下次只調整原因文字為 `all_answers_accepted`，不改排除邏輯。詳見 [12_quality_audit.md](12_quality_audit.md) 第 5D 節。


## 8. 2026-12-15 排除題官方核對完成與原因標籤修正

使用者提供官方答案更正 PDF `102190_301_0204_M.pdf`，第 1 頁明確記載第 39 題「一律給分」。8/8 題排除項目均已由官方答案 PDF 確認為一律給分題。已更新 `export_site.py`：`accepted_answers=["ALL"]` 使用 `all_answers_accepted`，缺答案／缺選項才使用 `no_usable_answer_or_options`；`site/excluded.csv` 第 39 題原因已同步修正。排除邏輯與題庫數量不變（8 題排除、9,142 題匯出）。

下一步：等待 GitHub Actions 自動重建並檢查匯出結果；接著分層抽查 REVIEW／CAUTION，再進行網站瀏覽器驗收。人工修正官方核對仍為 37/41，剩餘 `102140_0220#44～47` 4 題維持 `CANNOT_VERIFY`，與本次排除題核對是不同工作項目。


## 2026-12-30 v0.4 重建流程最新狀態

- PR #5 已合併至 main（merge commit：`19cbd7d05527316a71028fbea4d6e63f761f7d6b`），手動 workflow `Build complete question bank v0.4` 已啟用。
- Workflow run `52648079341` 於 2026-12-30 00:42 UTC 啟動，最終 failure：[Actions run](https://github.com/Isekaitw/test-webside/actions/runs/52648079341)。
- Python／Node 環境、依賴、PDF archive restore 檢查及 parser version check 均成功；確認 parser version 為 0.4.0。
- 失敗發生於官方來源 CSV 更新步驟 `scripts/refresh_official_source.py`，runner 回報 `OSError: [Errno 101] Network is unreachable`。
- 後續測試、年度下載／解析、PDF 封存及完整題庫合併均未執行。沒有新的 101 年解析成果，也沒有上傳 PDF archive。
- 公開 run 摘要沒有提供 workflow_dispatch 年度輸入值，因此不推定此次所選年度。
- main 的正式網站題庫／解析器仍是本文原有 v0.2 狀態；v0.4 parser 整合內容位於 `parser-v0.4`／整合開發分支，不能將 workflow 已啟用誤寫成 v0.4 題庫已建置或已發布。
- 下一步先處理官方來源清單更新的網路失敗與復原策略，再重新執行單年度測試。


### 2026-12-30 後續修正：單年度來源清單備援

- PR #6 已合併：[Allow single-year v0.4 rebuilds to use committed official inventory](https://github.com/Isekaitw/test-webside/pull/6)；merge commit `c4f331c977f0877fa9274ead2148abe7b5448736`。
- 單年度執行改用 `parser-v0.4` 分支內已提交的官方來源 CSV 快照，並檢查必要欄位及 101–115 年涵蓋範圍；不再因單次 MOEX 即時連線失敗而整個前置 job 中止。
- `all` 完整重建仍維持即時刷新官方來源 CSV。
- 此修正尚未重新執行驗證；尚未取得 101 年下載／解析結果。需再次從 Actions 手動選擇 101 年啟動。


### 2026-12-30 v0.4 單年度流程修正（PR #6）

- 首次執行 run [52648079341](https://github.com/Isekaitw/test-webside/actions/runs/52648079341) 在官方來源清單更新時因 GitHub runner 回報 `Network is unreachable` 而失敗；未進入年度下載／解析，亦未建立 PDF 封存。
- 已合併 PR [#6](https://github.com/Isekaitw/test-webside/pull/6)，merge commit：`c4f331c977f0877fa9274ead2148abe7b5448736`。
- 修正後：選擇單一年份時，改用 parser-v0.4 分支中已提交的 `ExamQandA_Csv.csv`，先驗證必要欄位及 101–115 年均存在，不再要求 runner 即時連線考選部；選擇 `all` 時仍會更新即時官方清單，以維持全量重建的新鮮度。
- 已確認 parser-v0.4 分支存在 `ExamQandA_Csv.csv`（28,004,937 bytes）；但 PR #6 合併後尚未有新的 v0.4 workflow run，因此單年度備援路徑尚未經 Actions 實際驗證。
- **目前狀態：** 流程修正已合併，101 年尚未重新啟動；沒有新增下載、解析或 PDF 封存成果。下一步重新執行 `year=101)，檢查來源 CSV 驗證、PDF 下載、解析及封存。


## 2026-12-30 PR #5 合併後最新狀態（文件同步）

- PR [#5](https://github.com/Isekaitw/test-webside/pull/5) 已合併至 `main`，merge commit：`19cbd7d05527316a71028fbea4d6e63f761f7d6b`。
- `.github/workflows/rebuild-v04.yml` 已存在於預設分支；GitHub Actions 可提供手動 `workflow_dispatch` 年度選擇（`all`、101–115）。
- 單年度執行不會觸發完整題庫 merge/export；完整 `all` 才會進行全庫合併／匯出。
- PR [#6](https://github.com/Isekaitw/test-webside/pull/6) 已合併，merge commit：`c4f331c977f0877fa9274ead2148abe7b5448736`。單年度來源清單改用 parser-v0.4 分支已提交的官方 CSV 快照，並驗證必要欄位及 101–115 年涵蓋範圍；`all` 仍刷新即時來源。
- **目前執行狀態：** PR #6 合併後尚未取得新的 workflow run；101 年下載、解析、PDF 封存均尚未開始／尚無新成果。先前 run [52648079341](https://github.com/Isekaitw/test-webside/actions/runs/52648079341) 在即時來源更新步驟因 runner 網路錯誤失敗，不能視為年度解析失敗。
- 下一步：在 GitHub Actions 手動執行 `Build complete question bank v0.4`，選擇 `101`；確認 run 開始後再檢查來源快照驗證、PDF 下載、解析與封存結果。
- **版本與發布界線：** parser 版本仍為 v0.4.0；流程已可手動選年不代表 101 年已建置，也不代表網站正式題庫已從 v0.2 更新或發布。
