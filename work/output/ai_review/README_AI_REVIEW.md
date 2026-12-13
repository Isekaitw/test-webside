# AI 題庫品質稽核資料包

由根目錄 `prepare_ai_review.py` 產生。輸入是 parser v0.2 的 `work/output/papers/*.json`、`manual_fixes.json`、`site/excluded.csv` 與 `site/check_long_stems.csv`。

## 檔案用途

- `ai_review.jsonl`：主要 AI 輸入。每行一筆 JSON，可直接上傳給支援 JSONL 的 AI 工具。
- `ai_review.csv`：完整資料的試算表版本。
- `ai_only_review.csv`：只有 SOFT 旗標、適合先交 AI 初步判讀的題目。
- `human_confirmation.csv`：含 HARD、人工修正待核對、長題幹、排除題及試卷層級警示。
- `excluded_review.csv`：8 題排除項目的獨立清單。
- `summary.json`：分類數量與旗標統計。
- `AI_REVIEW_PROMPT.md`：可直接複製給 AI 的工作指示。

## 分類原則

- 只有 SOFT 旗標：`AI檢查`。
- 有 HARD 旗標、排除、長題幹異常：`人工確認優先`。
- 同時有 HARD 與 SOFT：`AI檢查後人工確認`。
- 已有 manual_fixes：另外標記修正內容，要求對照 PDF；不視為已人工驗證。

## 執行

在專案根目錄執行：

```bash
python prepare_ai_review.py
```

輸出位置：`work/output/ai_review/`。

本程式只讀取既有產出並建立稽核資料，不修改 parser、原始解析 JSON、網站題庫或 `manual_fixes.json`。AI 回覆只作為建議，必須經核對後才可人工套用。
