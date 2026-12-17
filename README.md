# 國考測驗題練習站

本專案將考選部公開的「法學知識與英文」測驗題與標準答案整理成網站題庫，並提供可重現的 PDF 下載、解析、品質稽核及網站匯出流程。

## 目前狀態（2026-12-15）

- 正式解析器：`exam_pipeline.py`，版本 **v0.2**；三份程式備份內容一致。
- 解析結果：183 份試卷、9,150 題；OK 8,777、CAUTION 338、REVIEW 35。
- 網站題庫：183 份、9,142 題；另有 8 題因官方答案註記「一律給分」而排除（原因標籤 `all_answers_accepted`）。
- 長題幹異常：0 題。
- 人工修正：41 筆；已逐題核對官方 PDF 37 筆，尚有 4 筆待核對。
- AI 品質審查包：已產生並通過完整性驗證；AI 結果只供參考，不會自動覆寫正式題庫。
- GitHub Actions：手動觸發的 v0.2 重建流程仍啟用。

**注意：** OK 只代表沒有觸發程式旗標，不代表逐字正確率已經人工驗證。AI／人工比對資料與網站正式題庫分開保存。

## 專案目錄

| 路徑 | 用途 |
|---|---|
| `ExamQandA_Csv.csv` | 考選部來源清單 |
| `exam_pipeline.py` | 官方 PDF 下載與解析主程式 |
| `export_site.py` | 將解析結果匯出成網站資料 |
| `prepare_ai_review.py` | 產生 AI／人工品質審查資料包 |
| `coverage_audit.py` | 檢查來源試卷涵蓋範圍 |
| `manual_fixes.json` | 人工補正；不得由 AI 結果自動覆蓋 |
| `work/pdf/` | 已下載 PDF；不要任意刪除 |
| `work/manifest.csv` | PDF 來源、雜湊及下載狀態 |
| `work/cache/` | v0.2／v0.3 解析快取；不要任意刪除 |
| `work/output/papers/` | 解析器原始輸出 |
| `work/output/ai_review/` | AI／人工審查資料包 |
| `work/output/coverage/` | 涵蓋範圍稽核報表 |
| `site/data/papers/` | 網站正式載入的精簡題庫 |
| `site/data/imported/` | AI／人工比對 JSON 歸檔副本；不會自動匯入網站 |
| `site/index.html` | 靜態網站前端 |
| `md/PROJECT_INDEX.md` | 專案文件入口 |
| `md/16_project_audit.md` | 2026-12-15 整體盤點與下一步 |

## 環境需求

- Python 3.11（GitHub Actions 使用；本機可用相容版本）
- `pdfplumber`

安裝依賴：

```powershell
python -m pip install pdfplumber
```

## 本機執行

```powershell
# 小量測試
python exam_pipeline.py run --csv ExamQandA_Csv.csv --limit 10 --verify 3

# 全量下載與解析（只在確定需要時執行）
python exam_pipeline.py run --csv ExamQandA_Csv.csv

# 使用已下載 PDF 重新解析，不重新下載
python exam_pipeline.py parse

# 匯出網站題庫
python export_site.py

# 產生 AI 品質審查資料包
python prepare_ai_review.py

# 稽核來源涵蓋範圍
python coverage_audit.py
```

網站入口為 `site/index.html`，正式題庫索引位於 `site/data/index.json`。

## GitHub Actions

到 GitHub 儲存庫的 **Actions → Rebuild question bank with parser v0.2 → Run workflow**，可手動執行雲端重解析、網站匯出、AI 審查包及涵蓋範圍稽核。

工作流程目前鎖定 parser v0.2。若要修改解析規則，必須先建立真實 PDF 重現案例、同步提高 `PARSER_VERSION`，再驗證快取與輸出；不要只修改 JSON 的版本欄位。

## 重要維護規則

1. 不要任意刪除 `work/pdf/`、`work/cache/`、`work/manifest.csv` 或 `manual_fixes.json`。
2. 不要把 `work/output/papers/` 與 `site/data/papers/` 當成重複檔；兩者用途與格式不同。
3. 不要把 `site/data/imported/` 的 AI／人工比對 JSON 自動併入正式網站題庫。
4. 不要把 OK、AI 審查通過或 JSON 格式正確稱為官方內容已驗證。
5. 8 題排除項目均為官方一律給分題，維持排除；不得假設有唯一正解。
6. AI 審查輸出僅供參考，經官方資料核對後才可人工更新正式資料。
7. Actions 成功不代表網站已部署或前端瀏覽器驗收完成。

## 下一步

8 題排除紀錄均已由官方答案 PDF 確認一律給分，並已將 `accepted_answers=[\"ALL\"]` 的排除原因標籤修正為 `all_answers_accepted`（不改排除規則）。另有 `102140_0220#44～47` 4 題因官方 PDF 端點無法讀取，暫維持 `CANNOT_VERIFY`。接著分層抽查 CAUTION／REVIEW，再做網站瀏覽器與手機版驗收。完整盤點見 [md/16_project_audit.md](md/16_project_audit.md)，進度與歷史決策見 [md/PROJECT_INDEX.md](md/PROJECT_INDEX.md)。


## 跨分支開發狀態（2026-12-17）

本 README 的 parser v0.2 與題庫數字描述的是 `main` 基準，不代表未合併分支。另有兩個仍為 draft 的開發 PR：

- [PR #1：parser v0.3.1 與特殊給分題瀏覽專區](https://github.com/Isekaitw/test-webside/pull/1)，分支 `feature/parser-v03-multiselect`。
- [PR #2：exam_v2 學習紀錄、統計與 taxonomy](https://github.com/Isekaitw/test-webside/pull/2)，分支 `feature/exam-v2-storage`。

兩個 PR 尚未整合；共用修改 `export_site.py` 與 `site/index.html`，需先完成分支整合及回歸驗收，不能把各分支功能視為 main 已有。

新文件：
- [專案架構總覽](md/20_project_architecture.md)
- [後續開發路線圖](md/21_development_roadmap.md)
- [專案文件入口](md/PROJECT_INDEX.md)
- [最新進度](md/08_status_and_todo.md)

開發階段與驗收條件以 21 為準；最新完成狀態以 08 為準。PR 合併與正式部署仍須使用者明確要求。
