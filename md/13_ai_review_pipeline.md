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
| `ai_only_review.csv` | SOFT 旗標初步 AI 檢查 |
| `human_confirmation.csv` | HARD、人工修正、長題幹、排除及試卷層級警示 |
| `excluded_review.csv` | 排除題獨立清單 |
| `summary.json` | 產出數量與旗標統計 |
| `AI_REVIEW_PROMPT.md` | 可複製給 AI 的稽核指示 |

## 分類邏輯

- SOFT only → `AI檢查`
- HARD／排除／長題幹 → `人工確認優先`
- HARD + SOFT → `AI檢查後人工確認`
- 已有人工修正 → 額外帶入修正內容，要求對照官方 PDF；不視為已驗證。

試卷層級旗標另以 `paper_issue` 記錄，不會錯誤複製成該卷每一題的 HARD 旗標。

## 執行方式

```bash
python prepare_ai_review.py
```

GitHub Actions 的 `Rebuild question bank with parser v0.2` 已加入此程式。下一次手動執行 workflow 時，會在重建解析及網站匯出後產生資料包，並與 `work/output` 一起提交。

## 安全與品質界線

- 不修改 parser、原始解析 JSON、網站題庫及 `manual_fixes.json`。
- AI 必須對照官方題目／答案 PDF；讀不到 PDF 時明確回報無法核實。
- AI 輸出是建議，不自動套用。
- 法規題應以考試年度官方答案為準，不以現行法規直接取代歷史答案。
