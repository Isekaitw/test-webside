# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)、[12 題庫品質稽核](12_quality_audit.md)、[13 AI 審查資料包](13_ai_review_pipeline.md)

> 快照時間：2026-12-13。依 GitHub `main` 分支檔案與 Actions 執行結果整理；使用者本機檔案是否同步未知。

## 1. 已完成

| 項目 | 結果 | 證據 |
|---|---|---|
| 解析程式版本回復 | 三份解析程式均為 v0.2，內容一致 | `exam_pipeline.py`、`exam_pipeline_v02.py`、`upload/exam_pipeline.py` |
| v0.2 全量解析 | 183 份、9,150 題；OK 8,777、CAUTION 338、REVIEW 題目 35 | `work/output/summary.txt` |
| 網站題庫匯出 | 183 份、9,142 題；8 題排除 | `site/data/index.json`、`site/excluded.csv` |
| 人工修正對應 | 36 筆均能對應網站匯出題目；內容仍需抽查官方 PDF | `manual_fixes.json` |
| AI 審查資料包 | JSONL、完整 CSV、AI-only、人工確認、排除清單及 prompt 已產生 | `work/output/ai_review/` |
| AI 審查資料完整性修正 | 已修正排除題統計；加入人工修正與排除題完整性檢查 | `prepare_ai_review.py` commit `4ad537fb5efd9cac93bcdd8ab817c76c8657a5de` |
| Actions 自動化 | 保留手動觸發；來源程式／資料變更時自動重建，並以 concurrency 避免同組工作同時推送 | `.github/workflows/rebuild-v02.yml` |

## 2. AI 審查資料包

輸出位置：`work/output/ai_review/`

- `ai_review.jsonl`：主要 AI 審查輸入。
- `ai_review.csv`：完整試算表。
- `ai_only_review.csv`：AI 初步檢查清單，不包含已有人工修正、需要人工核對的題目。
- `human_confirmation.csv`：HARD、排除、長題幹、人工修正及試卷層級警示。
- `excluded_review.csv`：8 題排除紀錄。
- `summary.json`：分類與旗標統計、資料列數及完整性驗證結果。
- `AI_REVIEW_PROMPT.md`：交給 AI 的檢查指示。

最新程式會在輸出前驗證 36 筆人工修正是否全部進入審查包及人工確認清單，以及 8 筆排除題是否全部出現在審查包；若有缺漏就停止，不會回報成功摘要。

## 3. 仍待完成的品質工作

### P0 — 原始 PDF 品質核對

1. 核對 `101090_0401#42` 的 745 字長題幹，確認是否混入 passage 或相鄰題目。
2. 逐筆核對 36 筆人工修正與官方 PDF。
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

- 曾有一次執行在推送時遇到遠端更新衝突；後續同組執行成功推送。workflow 已設定 concurrency，降低並行推送衝突風險。
- 最新成功產出 commit：`f25db9d`（完整 SHA 可於 GitHub main 查看）。
- AI 審查程式修正 commit：`4ad537fb5efd9cac93bcdd8ab817c76c8657a5de`。

## 6. 下一步

等待本次程式更新觸發 Actions，檢查新摘要中的：
- `excluded_records` 應為 8。
- `manual_fix_records` 應為 36。
- `manual_fix_records_in_human_confirmation` 應為 36。
- 三項 `validation` 均應為 true。
- `excluded_review.csv` 應包含 8 筆排除題。
