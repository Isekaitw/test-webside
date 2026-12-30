# v0.4 PDF 內容去重與官方來源關聯

> 狀態：PR #16 已合併至 parser-v0.4；CI 已通過。101–115 年完整題庫尚未重建。
> 原則：不刪除官方考試／類科來源紀錄，只合併內容完全相同的試題／答案 PDF 配對。

## 1. 三種不同的資料識別

| 層級 | 識別方式 | 意義 |
|---|---|---|
| 官方考試／類科來源 | 官方 CSV 每一列 | 保留年度、考試、等別、類科、科目、來源網址等資訊 |
| PDF 檔案 | 單一 PDF 的 SHA-256 | 相同位元組只保存一份 |
| 可解析試卷內容 | 試題 PDF SHA-256 + 答案 PDF SHA-256 | 兩份 PDF 都相同才共用一份解析結果 |

不能只因考試代碼、節次或類科代碼相同就合併；也不能只因題目 PDF 相同就合併不同答案 PDF。

## 2. 下載與本機儲存

- work/manifest.csv 仍保留每個官方 PDF URL 的獨立紀錄。
- 新下載檔案先計算 SHA-256，再存入 work/pdf/sha256/<sha256>.pdf。
- 不同 URL 下載到相同位元組時，manifest 會指向同一個內容檔案。
- 舊 manifest 若仍指向舊式檔名，仍可讀取；不要求先刪除或搬動既有 PDF。
- 第一次遇到未知 URL 時，仍須下載以驗證其內容；後續若 manifest 與本機內容檔仍有效，就不必重新下載。
- 來源 PDF archive 仍按年度發布，但每份年度 archive 內相同 SHA-256 只封存一次；manifest 保留該年度所有來源 URL。

## 3. 解析與來源關聯

下載完成後，parse_phase() 依 (question_sha256, answer_sha256) 分組：

1. 只有兩個雜湊都存在時才進行內容合併。
2. 每組選一個穩定的 canonical paper key。
3. 該組所有官方來源列都保留在 meta.sources[]，包括來源 key、年度、考試、等別、類科、科目、網址與備註。
4. 同一內容配對只讀取快取或執行一次解析。
5. 沒有完整雜湊的項目不合併，避免因資料不足誤判。

meta.question_url、meta.answer_url 與其他頂層欄位仍保留 canonical 來源，完整來源清單以 meta.sources[] 為準。

## 4. 跨年度合併

merge_year_artifacts.py 再依相同的 SHA-256 配對合併跨年度 artifact：

- 相同內容的解析題目、答案、旗標或 parser 版本若有任何差異，整個合併流程會停止，不會任意挑一份。
- 一致時合併所有 meta.sources[]，保留唯一解析 JSON。
- 待人工確認清單改指向 canonical key，重複的同一題警示只保留一列。
- 摘要分開顯示來源配對數、重複來源配對數、唯一內容配對數與唯一 PDF 數。

## 5. 網站與官方考試目錄

- export_site.py 在 site/data/index.json 加入 source_keys[] 與 sources[]，每個官方來源 key 及完整來源列都指向同一份 canonical paper。
- scripts/build_exam_catalog.py 使用 source_keys[] 將所有 CSV 類科列映射到 canonical paper。
- 類科、等別與來源資料不因內容去重而消失。
- 人工修正查找同時支援 canonical key、原始來源 key 與既有 legacy key，避免去重後漏套已核對修正。
- coverage_audit.py 的逐來源報表保留每個官方 URL 配對，另外統計唯一內容、唯一解析結果及唯一網站題數，不把重複來源誤算成新增題目。

## 6. 舊資料相容性與安全界線

- 不刪除官方 CSV 列、來源 URL、原始 PDF archive、人工修正或舊快取。
- 不以檔名、URL 中的 c 類科代碼或題目文字近似作為去重依據。
- 不同答案 PDF 即使題目 PDF 相同，仍是不同解析試卷。
- PDF 位元組相同但解析輸出不同時，跨年度合併直接失敗，要求先調查，不覆蓋。
- parser 的題幹、選項、答案抽取邏輯未變，因此本次不調整 PARSER_VERSION=0.4.0；快取載入時會刷新 meta.sources。
- 舊版年度 archive 仍可還原；新 archive 使用 pdf/sha256/ 目錄結構。

## 7. 已知重複來源與驗收

歷史 v0.4 對照測試已確認民國 115 年有 5 組來源配對的試題與答案 PDF 位元組均相同，合計造成 250 題重複計入。來源類科仍應全部保留。

回歸測試新增涵蓋：
- 相同 PDF bytes 共用一個內容檔案。
- 不同 PDF bytes 不會因相同官方檔名參數而錯誤合併。
- 同內容配對只建立一個解析項目，並保留所有類科來源。
- archive 只封存一份相同 PDF，manifest 仍保留每個 URL。
- 多年度 artifact 合併成一份解析 JSON，來源 metadata 與 review rows 仍可追溯。
- coverage 與 exam catalog 能把多個官方來源映射到同一份 canonical paper。

已完成：PR #16 已合併至 parser-v0.4；PR CI、合併後 push CI，以及後續來源 metadata／archive regression 更新的 CI 均通過。尚未完成：以新流程重建 101–115 年完整題庫、檢查新 manifest/archive/coverage 數量，並驗收網站索引與類科目錄。合併程式碼不代表題庫資料已更新；目前 main 與正式網站資料尚未因本 PR 改變。
