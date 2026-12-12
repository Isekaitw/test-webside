# 國考測驗題練習站

本專案將考選部公開的國家考試測驗題與標準答案，整理成可供網站使用的題庫資料。

## 目前專案狀態（2026-12-12）

- 解析主程式：`exam_pipeline.py`，解析版本 **v0.2**；三份程式備份已確認一致。
- GitHub Actions：手動觸發的 v0.2 解析及網站匯出流程已成功執行。
- 解析結果：183 份試卷、9,150 題；OK 8,777、CAUTION 338、REVIEW 題目 35。
- REVIEW 清單另有 1 列試卷層級版面警示，因此 `review_list.csv` 共 36 列（35 題 + 1 試卷）。
- 網站資料：183 份、9,142 題；8 題因無可用答案或選項而排除。
- 人工修正檔：`manual_fixes.json` 有 36 筆，已確認全部對應到網站匯出題目。
- 長題幹檢查：1 題，`101090_0401#42`，745 字，待對照原始 PDF。
- 品質稽核結果及待辦：見 [md/12_quality_audit.md](md/12_quality_audit.md)。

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

# 全量下載與解析
python exam_pipeline.py run --csv ExamQandA_Csv.csv

# 使用已下載 PDF 重新解析
python exam_pipeline.py parse

# 匯出網站題庫
python export_site.py
```

網站入口為 `site/index.html`，題庫資料位於 `site/data/`。

## GitHub Actions

到 GitHub 儲存庫的 **Actions → Rebuild question bank with parser v0.2 → Run workflow**，即可手動執行雲端重解析及匯出。工作流程會確認解析版本為 0.2，完成後將產出提交回 `main`。

## 重要注意事項

1. 不要只修改 JSON 的 `parser_version` 欄位；必須實際執行解析。
2. `work/cache/` 可能同時保留不同版本快取，請勿任意刪除。
3. 不要任意刪除 `work/pdf/`、`work/cache/`、`work/manifest.csv` 或 `manual_fixes.json`。
4. OK 只代表沒有觸發程式旗標，不代表逐字正確率已經人工驗證。
5. CAUTION 題會匯出並帶提醒；不符合匯出條件的題目會列於 `site/excluded.csv`。
6. 35 題 REVIEW、338 題 CAUTION、8 題排除及 1 題長題幹仍需原始 PDF 抽樣核對。
7. 本次品質稽核確認人工修正均對應到匯出題目，但尚未逐題與官方 PDF 核對；不要將「已套用」視為「內容已驗證」。

## 專案文件

詳細架構、資料格式、已知限制與待辦請見 [md/PROJECT_INDEX.md](md/PROJECT_INDEX.md)。
