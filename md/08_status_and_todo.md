# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)

> 快照時間：2026-12-12。依 GitHub `main` 分支已提交內容及 Actions 執行結果整理；使用者本機檔案是否同步未知。

## 1. 已完成

| 項目 | 結果 | 證據 |
|---|---|---|
| 解析程式版本回復 | 三份解析程式均為 v0.2，內容一致 | `exam_pipeline.py`、`exam_pipeline_v02.py`、`upload/exam_pipeline.py` |
| v0.2 全量解析 | 183 份、9,150 題；OK 8,777、CAUTION 338、REVIEW 35 | `work/output/summary.txt` |
| 網站題庫匯出 | 183 份、9,142 題；8 題排除 | `site/data/index.json`、`site/excluded.csv` |
| 長題幹檢查 | 1 題、745 字 | `site/check_long_stems.csv` |
| 人工修正檔 | 36 筆修正對應 | `manual_fixes.json` |
| 自動化流程 | GitHub Actions 成功執行並提交產出 | run `48950475971`；commit `fa860c723249070f4a858ae0b640b7d2dd6d5466` |

## 2. 目前待辦（依優先順序）

### P0 — 題庫品質驗收

1. 分析 35 題 REVIEW 的旗標原因，找出可批次處理的共同問題。
2. 分類 338 題 CAUTION，區分合理提醒與可能解析錯誤。
3. 核對 8 題排除紀錄，確認是否真的缺少可用答案或選項；不要為提高收錄數而直接放寬規則。
4. 核對 36 筆 `manual_fixes.json` 是否都有套用、是否有未匹配鍵及內容錯誤。
5. 檢查 `101090_0401` 第 42 題 745 字長題幹，確認是否應拆分 passage。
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

## 3. 暫緩項目

- 不修改 parser、不升 `PARSER_VERSION`，除非品質驗收找到可重現的解析錯誤。
- 暫緩 AI 詳解、法條配對、考點熱度、帳號同步、訂閱與金流。
- 暫緩擴充其他科目、申論題或混合題。
- 不刪除 v0.2／v0.3 快取、PDF、manifest 或人工修正檔。

## 4. 最新執行紀錄

- Workflow：`Rebuild question bank with parser v0.2`
- Run：[48950475971](https://github.com/Isekaitw/test-webside/actions/runs/48950475971)
- 產出 commit：[fa860c723249070f4a858ae0b640b7d2dd6d5466](https://github.com/Isekaitw/test-webside/commit/fa860c723249070f4a858ae0b640b7d2dd6d5466)

## 5. 下一個明確工作

**先做題庫品質稽核，不要先改程式。** 優先檢視 `work/output/review_list.csv`，依旗標分類 REVIEW／CAUTION；同步檢查排除清單、長題幹清單與人工修正套用情形。只有找到具體、可重現的錯誤後，才決定是否開發 v0.3。
