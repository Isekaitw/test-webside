# 國考測驗題練習站

本專案將考選部公開的國家考試測驗題與標準答案，整理成可供網站使用的題庫資料。

## 目前專案狀態

- 解析主程式：`exam_pipeline.py`（目前為 v0.2）
- 備份程式：`exam_pipeline_v02.py`、`upload/exam_pipeline.py`
- 目前 GitHub 上的 `work/output/` 與 `site/data/` 仍是先前 v0.3 執行產物；尚待在本機以 v0.2 重新解析及匯出。
- 目前網站索引檔：183 份試卷、9,142 題；舊解析摘要：183 份、9,150 題。兩者差額 8 題列於 `site/excluded.csv`。

## 環境需求

- Python 3
- `pdfplumber`

安裝依賴：

```powershell
python -m pip install pdfplumber
```

## 執行方式

請在專案根目錄開啟 PowerShell。

### 1. 小量測試

```powershell
python exam_pipeline.py run --csv ExamQandA_Csv.csv --limit 10 --verify 3
```

### 2. 全量下載與解析

```powershell
python exam_pipeline.py run --csv ExamQandA_Csv.csv
```

### 3. 使用已下載 PDF 重新解析

更新解析規則或切換解析版本後，使用：

```powershell
python exam_pipeline.py parse
```

### 4. 匯出網站題庫

解析完成後執行：

```powershell
python export_site.py
```

網站檔案位於 `site/`，入口為 `site/index.html`。

## 重要注意事項

1. **不要只修改 JSON 的 `parser_version` 欄位。** 必須實際執行解析，才會產生該版本的解析結果。
2. 目前 v0.2、v0.3 快取並存，請保留兩套；程式會依版本與 PDF 雜湊選取快取。
3. 不要任意刪除 `work/pdf/`、`work/cache/`、`work/manifest.csv` 或 `upload/`，它們是重跑及比對所需資料。
4. 解析摘要中的 OK 只代表沒有觸發程式旗標，不代表逐字正確率已經人工驗證。
5. 解析完成後，應抽查至少 5～10 題，對照官方 PDF 確認題幹、選項及答案。

## 專案文件

詳細架構、解析流程、資料格式、已知限制與待辦請見 [md/PROJECT_INDEX.md](md/PROJECT_INDEX.md)。
