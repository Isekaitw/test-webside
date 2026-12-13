# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)、[12 題庫品質稽核](12_quality_audit.md)

> 快照時間：2026-12-12。依 GitHub `main` 分支已提交內容及 Actions 執行結果整理；使用者本機檔案是否同步未知。

## 1. 已完成

| 項目 | 結果 | 證據 |
|---|---|---|
| 解析程式版本回復 | 三份解析程式均為 v0.2，內容一致 | `exam_pipeline.py`、`exam_pipeline_v02.py`、`upload/exam_pipeline.py` |
| v0.2 全量解析 | 183 份、9,150 題；OK 8,777、CAUTION 338、REVIEW 題目 35 | `work/output/summary.txt` |
| REVIEW 清單盤點 | 35 題目列 + 1 列試卷層級警示，共 36 列 | `work/output/review_list.csv`、`md/12_quality_audit.md` |
| 網站題庫匯出 | 183 份、9,142 題；8 題排除 | `site/data/index.json`、`site/excluded.csv` |
| 人工修正對應 | 36 筆全部能對應到網站匯出題目，沒有未匹配鍵 | `manual_fixes.json`、`site/data/papers/` |
| 長題幹檢查 | 1 題、745 字；已檢查 GitHub PDF 檔案存在及 v0.2 cache，確認解析輸出有文章／題幹切分異常；尚未逐頁目視核對 PDF | `site/check_long_stems.csv`、`work/pdf/101090_301_0401_Q.pdf`、`md/12_quality_audit.md` |
| 品質稽核初盤 | 已分類 REVIEW／CAUTION、排除題與人工修正，列出下一步 | [12_quality_audit.md](12_quality_audit.md) |
| 自動化流程 | GitHub Actions 支援手動執行及來源檔案變更時自動重建 | run `48950475971`；自動觸發設定 commit `6fd89ae315acea72b4d838d97a9bd2c1d3bda076` |

## 2. AI 品質稽核資料包（新增）

- 新增根目錄程式 `prepare_ai_review.py`，讀取 v0.2 解析結果、HARD／SOFT 旗標、試卷層級警示、人工修正、排除清單及長題幹清單。
- 輸出至 `work/output/ai_review/`：`ai_review.jsonl`、`ai_review.csv`、`ai_only_review.csv`、`human_confirmation.csv`、`excluded_review.csv`、`summary.json`，並附 AI 指示模板。
- `rebuild-v02.yml` 已加入產生步驟；現在 `main` 上解析程式、AI 審查程式、網站匯出程式、人工修正檔、題庫來源 CSV、原始 PDF 或 workflow 設定有變更時，會自動執行重建。仍保留手動 Run workflow。
- 程式只讀取既有資料，不修改 parser、正式題庫或 `manual_fixes.json`；AI 結果必須人工核對後才可採用。
- 目前程式與自動觸發設定已提交；**資料包仍需等待下一次符合條件的 push 或手動執行 workflow，才會由 Actions 實際產生完整輸出檔**。

## 3. 目前待辦（依優先順序）

### P0 — 原始 PDF 品質核對

1. 優先完成 `101090_0401` 第 42 題 745 字題幹的 PDF 頁面核對。GitHub 中原始試題／答案 PDF 已確認存在，v0.2 cache 顯示 passage 只到 `the results of his`，而第 42 題 stem 從 `of the Milky Way...` 延伸至第 46 題內容；目前仍未逐頁目視 PDF，不能把推測修文當成已驗證結果。
2. 分層抽查 36 筆人工修正，優先核對數字／股數選項、舊式特殊字元及英文無標記版面。
3. 抽查 8 題排除紀錄，確認是否真的缺少可用答案或選項；不要為提高收錄數而直接放寬規則。
4. 抽查 41 題多答案與 4 題更正答案，確認答案 PDF 的更正說明及網站批改邏輯。
5. 抽查 200 題 passage_without_header、93 題 english_blank_unverified，確認文章是否接對、英文題是否只是合理提醒。
6. 對不同年度、版面與題型分層抽樣，核對題幹、全部選項、官方答案及更正答案。

### P1 — 網站功能驗收

1. 確認網站能載入 183 份試卷及其 JSON。
2. 測試選卷、整份作答、隨機抽題、立即批改、多答案題及 CAUTION 提醒。
3. 測試今日複習、錯題本、統計及 localStorage 重新載入後是否保留。
4. 測試手機與桌面版面、重新整理及載入失敗提示。
5. 決定網站部署位置；Actions 成功不代表網站已公開上線。

### P2 — 產品需求驗證

1. 小規模邀請目標考生試用，記錄卡關點及常用功能。
2. 定義開始練習率、每週回訪、每次完成題數、錯題複習使用率等指標。
3. 研究競品與考生需求，再決定差異化功能。

## 4. 暫緩項目

- 不修改 parser、不升 `PARSER_VERSION`，除非原始 PDF 核對找到可重現、可跨題驗證的解析錯誤。
- 暫緩 AI 詳解、法條配對、考點熱度、帳號同步、訂閱與金流。
- 暫緩擴充其他科目、申論題或混合題。
- 不刪除 v0.2／v0.3 快取、PDF、manifest 或人工修正檔。

## 5. 最新執行紀錄

- Workflow：`Rebuild question bank with parser v0.2`
- Run：[48950475971](https://github.com/Isekaitw/test-webside/actions/runs/48950475971)
- 產出 commit：[fa860c723249070f4a858ae0b640b7d2dd6d5466](https://github.com/Isekaitw/test-webside/commit/fa860c723249070f4a858ae0b640b7d2dd6d5466)
- 本次品質稽核文件 commit：[a15e2ad5435e55b8bf0171316526388ff8b1d6ee](https://github.com/Isekaitw/test-webside/commit/a15e2ad5435e55b8bf0171316526388ff8b1d6ee)

## 6. 下一個明確工作

**先讓自動觸發 workflow 執行一次，驗證 AI 審查資料包產出；之後完成原始 PDF 頁面核對，不要先改 parser。** `101090_0401#42` 的原始 PDF 已在 GitHub 找到，並已讀取對應 cache 確認解析輸出結構異常；目前工具可取回 PDF base64，但無法直接渲染頁面，因此逐頁核對尚未完成。確認原文後再抽查人工修正與答案更正。只有找到具體、可重現的系統性錯誤後，才決定是否開發 v0.3。
