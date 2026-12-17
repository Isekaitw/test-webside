# 國考測驗題練習站

本專案將考選部公開的「法學知識與英文」測驗題與標準答案整理成網站題庫，並提供可重現的 PDF 下載、解析、品質稽核及網站匯出流程。

## 目前狀態（2026-12-16）

- `exam_pipeline.py` Parser v0.3.1 已完成程式整合；v0.3.1 快取版本會與 v0.2 分開，確保新版規則重新解析。
- 已有 183 份試卷、9,150 題的 v0.2 正式解析基線；網站原有正式資料為 183 份、9,142 題，8 題因官方註記「一律給分」而排除。
- v0.3.1 新增完整 `accepted_patterns`，可保留官方列出的單選與組合答案。
- 官方多答案給分題與全選項給分題改存於 `site/data/special_questions.json`，只供瀏覽題目、官方給分模式及官方修正原因文字；不進入一般作答、隨機練習、錯題本或複習計分。原始單選題不會改成複選題。
- v0.3.1 整合目前在 Draft PR #1；新增官方修正原因擷取與特殊題解析欄位（若來源有提供才顯示），Python 回歸測試及 Node.js 網站單選／特殊給分專區測試均通過（GitHub Actions Run 49740415706）。原始解析資料目前沒有逐題解析，因此頁面會明確標示尚未提供，不會自行編寫。
- **全量 v0.3 重建、正式題庫更新及網站發布尚未執行。**

**注意：** OK 只代表沒有觸發程式旗標，不代表逐字正確率已經人工驗證。AI／人工比對資料與網站正式題庫分開保存。

## 專案目錄

| 路徑 | 用途 |
|---|---|
| `ExamQandA_Csv.csv` | 考選部來源清單 |
| `exam_pipeline.py` | 官方 PDF 下載與解析主程式 |
| `export_site.py` | 將解析結果匯出成網站資料 |
| `site_answer_contract.py` | 驗證匯出網站的答案模式 |
| `site/answer_logic.js` | 網站單選判分 |
| `prepare_ai_review.py` | 產生 AI／人工品質審查資料包 |
| `coverage_audit.py` | 檢查來源試卷涵蓋範圍 |
| `manual_fixes.json` | 人工補正；不得由 AI 結果自動覆蓋 |
| `work/pdf/` | 已下載 PDF；不要任意刪除 |
| `work/manifest.csv` | PDF 來源、雜湊及下載狀態 |
| `work/cache/` | 依 Parser 版本分開保存的解析快取；不要任意刪除 |
| `work/output/papers/` | 解析器原始輸出 |
| `work/output/ai_review/` | AI／人工審查資料包 |
| `work/output/coverage/` | 涵蓋範圍稽核報表 |
| `site/data/papers/` | 一般練習用精簡題庫（不含特殊給分題） |
| `site/data/special_questions.json` | 多答案給分／全選項給分題瀏覽專區 |
| `site/data/imported/` | AI／人工比對 JSON 歸檔副本；不會自動匯入網站 |
| `site/index.html` | 靜態網站前端 |
| `tests/` | Parser、匯出契約及網站判分回歸測試 |
| `md/PROJECT_INDEX.md` | 專案文件入口 |
| `md/16_project_audit.md` | 整體盤點與下一步 |

## 環境需求

- Python 3.11（GitHub Actions 使用；本機可用相容版本）
- Node.js 20（網站判分測試）
- `pdfplumber`

安裝 Python 依賴：

```powershell
python -m pip install pdfplumber
```

## 本機執行

```powershell
# 使用已下載 PDF 重新解析，不重新下載
python exam_pipeline.py parse

# 匯出網站題庫
python export_site.py

# 執行 Python 回歸測試
python -m unittest discover -s tests -v

# 執行網站答案判分與 inline script 語法測試
node tests/test_site_answer_logic.js

# 產生 AI 品質審查資料包
python prepare_ai_review.py

# 稽核來源涵蓋範圍
python coverage_audit.py
```

網站入口為 `site/index.html`，正式題庫索引位於 `site/data/index.json`。

## GitHub Actions

到 GitHub 儲存庫的 **Actions → Rebuild question bank with parser v0.3 → Run workflow**，可手動執行雲端重解析、網站匯出、AI 審查包及涵蓋範圍稽核。

工作流程會確認 `PARSER_VERSION == "0.3.1"`，再使用已下載 PDF 重新解析。Parser 版本是快取鍵的一部分；修改解析規則時，必須同步提高版本號並執行真實 PDF 回歸測試。

## 重要維護規則

1. 不要任意刪除 `work/pdf/`、`work/cache/`、`work/manifest.csv` 或 `manual_fixes.json`。
2. 不要把 `work/output/papers/` 與 `site/data/papers/` 當成重複檔；兩者用途與格式不同。
3. 不要把 `site/data/imported/` 的 AI／人工比對 JSON 自動併入正式網站題庫。
4. 不要把 OK、AI 審查通過或 JSON 格式正確稱為官方內容已驗證。
5. 多答案給分題與 8 題官方一律給分題保留在特殊給分專區，不進入一般練習或計分。
6. 未經官方公告核實的複選模式不得進入正式計分流程。
7. Actions 成功不代表網站已正式部署或完成手機實機驗收。

## 下一步

先審查 Draft PR #1，再合併後執行 v0.3.1 全量重解析與網站資料匯出。接著比較 183 份試卷、9,150 題解析、一般題庫輸出數量及特殊給分專區內容，確認 33 題多答案給分題與 8 題 `ALL` 題均只供瀏覽，並檢查一般單選作答與計分。完整品質稽核見 [md/12_quality_audit.md](md/12_quality_audit.md)，專案文件入口見 [md/PROJECT_INDEX.md](md/PROJECT_INDEX.md)。
