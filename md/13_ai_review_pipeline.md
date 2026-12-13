# 13 AI 品質稽核資料包

## 目的

將 parser v0.2 的旗標題目與特殊案例整理成可交給 AI 檢查的 JSONL／CSV，不讓 AI 直接改動正式題庫。

## 程式

根目錄：`prepare_ai_review.py`

輸入：
- `work/output/papers/*.json`
- `manual_fixes.json`
- `site/excluded.csv`
- `site/check_long_stems.csv`

輸出：`work/output/ai_review/`

| 檔案 | 用途 |
|---|---|
| `ai_review.jsonl` | 主要 AI 輸入，一行一筆 JSON |
| `ai_review.csv` | 完整試算表版 |
| `ai_only_review.csv` | SOFT 旗標初步 AI 檢查；已有人工修正的題目不放入此清單 |
| `human_confirmation.csv` | HARD、人工修正、長題幹、排除及試卷層級警示 |
| `excluded_review.csv` | 排除題獨立清單 |
| `summary.json` | 產出數量、旗標統計及完整性驗證 |
| `AI_REVIEW_PROMPT.md` | 可複製給 AI 的稽核指示 |

## 分類邏輯

- SOFT only → `AI檢查`
- HARD／排除／長題幹 → `人工確認優先`
- HARD + SOFT → `AI檢查後人工確認`
- 已有人工修正 → 一律確保出現在 `human_confirmation.csv`，逐欄對照官方 PDF；不視為已驗證。
- 排除題即使仍有 parser 原始題目紀錄，也會帶入排除原因並計入排除數，不會因為已存在題目 JSON 而漏算。

試卷層級旗標另以 `paper_issue` 記錄，不會錯誤複製成該卷每一題的 HARD 旗標。

## 完整性驗證

程式產出前會檢查：
- 每一筆 `manual_fixes.json` 都存在於主要審查資料。
- 每一筆人工修正都存在於 `human_confirmation.csv`。
- 每一筆 `site/excluded.csv` 排除題都存在於審查資料。
- 任一項不符合即停止執行並回報缺漏鍵值，不產生看似成功的摘要。

摘要分別列出排除題來源數、審查包中的排除題數、人工修正總數、人工確認清單中的人工修正數及各 CSV 資料列數。

## 執行方式

```bash
python prepare_ai_review.py
```

GitHub Actions 的 `Rebuild question bank with parser v0.2` 已加入此程式，並支援兩種觸發方式：

- **自動觸發**：`main` 分支上的解析程式、AI 審查程式、網站匯出程式、人工修正檔、題庫來源 CSV、原始 PDF 或 workflow 設定變更時，自動重建及產生資料包。
- **手動觸發**：保留 `workflow_dispatch`，可在 GitHub Actions 頁面按 Run workflow。

workflow 使用 GitHub Actions 的 `GITHUB_TOKEN` 提交產出；GitHub 預設不會讓這類 push 再觸發另一個 workflow，因此可避免因自動提交產出而形成循環執行。workflow 另設定同組 concurrency，避免同時重建造成推送衝突。

## 安全與品質界線

- 不修改 parser、原始解析 JSON、網站題庫及 `manual_fixes.json`。
- AI 必須對照官方題目／答案 PDF；讀不到 PDF 時明確回報無法核實。
- AI 輸出是建議，不自動套用。
- 法規題應以考試年度官方答案為準，不以現行法規直接取代歷史答案。
