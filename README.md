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


## 最新重建流程狀態（2026-12-30）

v0.4 手動重建 workflow 已啟用，但首次執行在更新考選部來源清單時遇到 runner 網路錯誤（`Network is unreachable`），尚未開始年度下載／解析或 PDF 封存。main 的正式題庫仍是 v0.2；v0.4 parser 尚未完成全年度建置或發布。最新執行紀錄與下一步見 [md/08_status_and_todo.md](md/08_status_and_todo.md)。


### 2026-12-30 後續修正：單年度來源清單備援

- PR #6 已合併：[Allow single-year v0.4 rebuilds to use committed official inventory](https://github.com/Isekaitw/test-webside/pull/6)；merge commit `c4f331c977f0877fa9274ead2148abe7b5448736`。
- 單年度執行改用 `parser-v0.4` 分支內已提交的官方來源 CSV 快照，並檢查必要欄位及 101–115 年涵蓋範圍；不再因單次 MOEX 即時連線失敗而整個前置 job 中止。
- `all` 完整重建仍維持即時刷新官方來源 CSV。
- 此修正尚未重新執行驗證；尚未取得 101 年下載／解析結果。需再次從 Actions 手動選擇 101 年啟動。


## 2026-12-30 v0.4 單年度流程修正

首次 v0.4 執行因 GitHub runner 無法連線考選部而在來源清單更新步驟失敗，尚未開始年度下載／解析。已合併 [PR #6](https://github.com/Isekaitw/test-webside/pull/6)：單年度執行改用已提交的官方來源 CSV，並先驗證必要欄位及 101–115 年涵蓋範圍；完整年度重建仍會刷新即時官方來源。修正後尚未重新執行，101 年下載／解析仍待啟動。詳見 [md/08_status_and_todo.md](md/08_status_and_todo.md)。
