# 國考測驗題練習站

本專案以考選部公開試題清單為來源，使用既有 PDF 下載、題目／選項／答案解析器，整理多科目測驗題並匯出網站題庫。收集範圍以來源 CSV 中有標準答案網址的「測驗題」為主；不把申論題或沒有標準答案來源的紀錄當成可直接解析的選擇題。

## main 分支歷史基準（2026-12-15）

- 當時 main 的解析器：`exam_pipeline.py`，版本 **v0.2**；此為歷史基準，不代表目前整合分支版本。
- 解析結果：183 份試卷、9,150 題；OK 8,777、CAUTION 338、REVIEW 35。
- 網站題庫：183 份、9,142 題；另有 8 題因官方答案註記「一律給分」而排除（原因標籤 `all_answers_accepted`）。
- 長題幹異常：0 題。
- 人工修正：41 筆；已逐題核對官方 PDF 37 筆，尚有 4 筆待核對。
- AI 品質審查包：已產生並通過完整性驗證；AI 結果只供參考，不會自動覆寫正式題庫。
- 此段記錄的是 2026-12-15 的 main 工作流程狀態；目前整合分支使用手動觸發的 v0.3.1 重建流程。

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
# 先盤點來源 CSV 中所有科目的測驗題範圍（不下載 PDF）
python coverage_audit.py --subject all

# 全科目小量測試：下載最新 10 組不同的官方試題／答案 PDF 來源組合
python exam_pipeline.py run --csv ExamQandA_Csv.csv --subject all --limit 10

# 依年度分批下載（例如民國 115 年）；可改成 101～114
python exam_pipeline.py run --csv ExamQandA_Csv.csv --subject all --year 115 --workers 2

# 全科目批次下載與解析（可中斷；重新執行相同指令會略過已完成下載）
python exam_pipeline.py run --csv ExamQandA_Csv.csv --subject all --workers 2

# 只重跑所有科目已下載的 PDF，不重新下載
python exam_pipeline.py parse --subject all --workers 2

# 匯出網站題庫
python export_site.py

# 產生 AI 品質審查資料包
python prepare_ai_review.py

# 稽核全部科目的來源涵蓋範圍
python coverage_audit.py --subject all
```

網站入口為 `site/index.html`，正式題庫索引位於 `site/data/index.json`。

## GitHub Actions

整合分支的 **Actions → Build complete question bank** 會一次處理來源 CSV 中民國 101～115 年全部測驗題。工作流程先執行測試，再以年度為單位分批下載與解析，最多 5 個年度工作並行；每個年度工作遇到暫時性下載或解析失敗會在同一工作環境續跑重試。全部年度成功後才合併結果，並檢查來源組合數、PDF 下載數、解析試卷數是否完整。

來源盤點目前有 **15,919 組不同的試題／答案 PDF 網址組合**，每組各下載試題與答案 PDF，共 **31,838 個 PDF 檔案**。不同類科即使屬於同一考試代碼與節次，只要官方網址不同，就會保留成獨立試卷，不會再互相覆蓋。題庫範圍仍以來源 CSV 中有標準答案網址的「測驗題」為準，不包含申論題。

為避免把大量原始 PDF 塞進 Git repository，年度工作會在 GitHub Actions 暫存 PDF 與解析快取；整批完成後，分支會保存來源網址與 SHA-256 manifest、解析摘要、人工確認清單、涵蓋率報表及網站正式題庫。原始 PDF 不會提交到 Git。流程不會合併 PR，也不會部署網站。

若某年度持續失敗，該年度工作會標示失敗，合併步驟不會執行，避免產生看似完整但其實缺漏的題庫。完整建置完成後，請以 `work/output/coverage/summary.json` 的 `source_papers`、`downloaded_papers`、`parsed_papers` 與 `website_papers` 作為涵蓋率依據；HARD 旗標題仍會列入人工確認清單，不會自動當成可計分題。

## 重要維護規則

1. 不要任意刪除 `work/pdf/`、`work/cache/`、`work/manifest.csv` 或 `manual_fixes.json`。
2. 不要把 `work/output/papers/` 與 `site/data/papers/` 當成重複檔；兩者用途與格式不同。
3. 不要把 `site/data/imported/` 的 AI／人工比對 JSON 自動併入正式網站題庫。
4. 不要把 OK、AI 審查通過或 JSON 格式正確稱為官方內容已驗證。
5. 8 題排除項目均為官方一律給分題，維持排除；不得假設有唯一正解。
6. AI 審查輸出僅供參考，經官方資料核對後才可人工更新正式資料。
7. Actions 成功不代表網站已部署或前端瀏覽器驗收完成。

## 歷史待辦（2026-12-16）

以下內容是當時的待辦快照；目前優先順序請以 `md/08_status_and_todo.md` 與 `md/21_development_roadmap.md` 為準。

8 題排除紀錄均已由官方答案 PDF 確認一律給分，並已將 `accepted_answers=[\"ALL\"]` 的排除原因標籤修正為 `all_answers_accepted`（不改排除規則）。另有 `102140_0220#44～47` 4 題因官方 PDF 端點無法讀取，暫維持 `CANNOT_VERIFY`。接著分層抽查 CAUTION／REVIEW，再做網站瀏覽器與手機版驗收。完整盤點見 [md/16_project_audit.md](md/16_project_audit.md)，進度與歷史決策見 [md/PROJECT_INDEX.md](md/PROJECT_INDEX.md)。


## 整合分支開發狀態（2026-12-17）

目前新增整合分支 `integration/exam-v2-parser-v03`，以 PR #2 的 exam_v2 學習資料架構為基底，逐步移植 PR #1 的 parser v0.3.1 與特殊給分題瀏覽專區。

已移植／整合：
- parser v0.3.1 與官方答案備註解析。
- 特殊給分題答案契約模組與相關測試。
- 特殊題匯出流程，並保留 PR #2 的 subject_id、topic metadata 預設欄位。
- 特殊給分題獨立瀏覽入口，並保留 exam_v2 的學習紀錄與統計頁面。
- 首頁支援年度／等級／科目篩選、題幹與閱讀內容關鍵字搜尋，搜尋結果可直接開始單題練習。
- 作答完成後顯示答對／答錯／正確率／用時，並可直接重做本次錯題。
- 已生成並提交 9,109 題一般題搜尋索引；特殊給分題不納入一般搜尋與計分。
- v0.3.1 重建與預覽 workflow。

整合 PR #3 的 parser／特殊題 CI 與 exam_v2／taxonomy CI 均已通過；真實 PDF artifact preview 亦成功：183 份試卷、9,109 題一般題、41 題特殊題（33 題多答案＋8 題 ALL），缺官方修正原因 0、格式異常 0、特殊題答案控制 0。v0.3.1 生成的 9,109 題一般題與 41 題特殊題資料已提交至此整合分支；main 未更新，網站未部署，手機／桌面瀏覽器操作仍待驗收。

原 PR 狀態：
- [PR #1](https://github.com/Isekaitw/test-webside/pull/1)：draft、未合併。
- [PR #2](https://github.com/Isekaitw/test-webside/pull/2)：draft、未合併。
- [整合分支](https://github.com/Isekaitw/test-webside/tree/integration/exam-v2-parser-v03)：開發中。

專案文件：
- [架構總覽](md/20_project_architecture.md)
- [開發路線圖](md/21_development_roadmap.md)
- [文件入口](md/PROJECT_INDEX.md)
- [最新進度](md/08_status_and_todo.md)

正式合併與部署仍需使用者明確指示。


## Parser v0.4 and original PDF archive

The integration development branch `parser-v0.4` contains parser v0.4.0. It preserves the v0.2 question/stem extraction function and adds the v0.3.1 official answer-note, multi-answer and correction-reason handling. See [md/22_parser_v04.md](md/22_parser_v04.md) for the version contract and archive workflow.

Original PDFs are retained separately from parsed JSON:
- Local working copies: `work/pdf/`
- Source URL / SHA-256 ledger: `work/manifest.csv`
- Persistent project archive: GitHub Release asset set `source-pdf-archive-v1`, split by ROC year
- Restore originals: `python scripts/restore_source_pdfs.py --year 115` or `--year all`
- Create a verified yearly archive: `python scripts/archive_source_pdfs.py --work work --year 115`

The first complete archive still needs the missing source PDFs downloaded. Current tracked files include 376 PDFs (188 pairs); 15,919 official pairs are listed, with one temporarily excluded in source_exclusions.json, leaving 15,918 active pairs. The full-bank v0.4 workflow is manual-dispatch only, so pushing code does not automatically start a large download.
