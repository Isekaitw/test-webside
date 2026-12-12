# 08 目前進度與待辦

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[09 新對話必知](09_ai_onboarding.md)

> 快照時間：2026-12-12。以下依 GitHub main 分支實際檔案檢查；使用者電腦上的本機檔案可能尚未同步。

## 1. 已完成
| 項目 | 結果 | 證據 |
|---|---|---|
| 解析程式回復 | `exam_pipeline.py` 已由 v0.2 備份覆蓋；根目錄備份與 upload 備份一致 | GitHub 三檔內容比對 |
| 原始資料與輸出存在 | 183 份試卷 JSON、9,150 題解析結果 | `work/output/papers/`、`summary.txt` |
| 網站題庫已生成 | 183 份、9,142 題；8 題列於排除清單 | `site/data/index.json`、`site/excluded.csv` |
| 文件入口與使用說明 | 本次補上 README、修正知識庫相對連結並更新狀態 | 根目錄、`md/` |

## 2. 尚未完成（重要）
1. **尚未用 v0.2 重新解析。** GitHub 上的 `work/output/summary.txt` 與抽查 JSON 仍標示 v0.3。
2. **尚未重新匯出網站。** 目前 `site/data/` 仍是舊輸出產物。
3. **尚未執行程式測試。** 目前可檢查程式與資料檔，但 GitHub 連線工具不能在使用者 Windows 環境執行 Python，也沒有已設定的 GitHub Actions 工作流程。
4. **尚未完成逐題人工抽查。** 需對照官方 PDF 檢查題幹、選項及答案。

## 3. 使用者電腦上的下一步
請在專案根目錄的 PowerShell 依序執行：

```powershell
python -m pip install pdfplumber
python exam_pipeline.py parse
python export_site.py
```

完成後，把以下檔案重新推送到 GitHub：
- `work/output/summary.txt`
- `work/output/papers/`（183 份 JSON）
- `work/output/review_list.csv`
- `site/data/`
- `site/excluded.csv`
- `site/check_long_stems.csv`（若重新產生）

## 4. 驗收條件
- `work/output/summary.txt` 顯示解析程式版本 0.2。
- 解析試卷數應為 183、題目數應為 9,150；若不同，先不要覆蓋網站資料。
- 匯出後 `site/data/index.json` 應與實際成功匯出的試卷數、題目數相符。
- 確認 `site/excluded.csv` 的排除原因合理。
- 隨機抽查至少 5～10 題，與官方 PDF 核對。

## 5. 保留原則
- 不要刪除 `work/pdf/`、`work/cache/`、`upload/` 或舊輸出；它們可用於重跑與版本比對。
- v0.2 與 v0.3 快取暫時並存，先讓程式依版本自行選取。
- 不要只手動修改 JSON 的 `parser_version` 欄位；必須實際執行解析。
