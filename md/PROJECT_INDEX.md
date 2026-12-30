# PROJECT_INDEX：國考練習站專案知識庫（入口）

> 專案文件入口；以下狀態以 GitHub main 分支目前檔案為準。解析程式與最新輸出均為 v0.2；AI 審查資料包已成功產生並通過完整性檢查。
> 新對話的 AI 請**先讀本檔，再依「建議閱讀順序」讀文件**。不要只憑本檔動手。

## 1. 專案一句話
用 AI 輔助（使用者本人不寫程式）建立一個**台灣國家考試測驗題練習網站**：把考選部公開的歷屆試題與標準答案轉成結構化題庫，做成免費刷題、付費解鎖複習／分析功能的訂閱網站。目標是**零預算**拿到第一筆收入。網站本身**不呼叫任何 AI API**。

## 2. 標記說明（所有文件共用，務必讀懂）
| 標記 | 意思 | 可信度 |
|---|---|---|
| `[程式碼]` | 可直接在 `exam_pipeline.py` 或 `site/index.html` 驗證 | 高 |
| `[資料]` | 可用使用者的 CSV 或輸出檔驗證 | 高 |
| `[實測]` | 助理在對話沙箱用使用者上傳的 PDF 實測；那些 PDF **不在知識庫內** | 中，需重現才算驗證 |
| `[搜尋]` | 2026-12 網路搜尋所得，原始頁面沒有存檔 | 中，價格／額度／條款**使用前必須重查** |
| `[使用者]` | 使用者明確說過或決定的事 | 高 |
| `[建議]` | 助理提出，使用者**沒有明確採納** | 低，勿當成已決定 |
| `[推測]` | 推論，未驗證 | 低 |
| `[已更正]` | 對話中曾說錯、後來更正的資訊 | 見 07 |
| `[僅對話]` | 只存在於當時對話，無法從現有檔案驗證 | 見 10 |

## 3. 文件地圖
| 文件 | 內容 | 何時讀 |
|---|---|---|
| [01_overview.md](01_overview.md) | 目的、範圍、功能分層、商業模式、被否決的方案 | 一定要讀 |
| [02_architecture.md](02_architecture.md) | 系統架構、模組關係、已實作 vs 規劃中 | 一定要讀 |
| [03_code_files.md](03_code_files.md) | 每個檔案與函式的職責 | 改程式前 |
| [04_workflows.md](04_workflows.md) | 下載、解析、旗標、快取、網站、規劃流程的實際運作 | 改程式／除錯前 |
| [05_data_and_dependencies.md](05_data_and_dependencies.md) | 資料格式、欄位、ID 規則、模組依賴、版本耦合 | 動到資料格式前 |
| [06_decisions.md](06_decisions.md) | 技術與產品決策及原因、誰決定的 | 想推翻設計前 |
| [07_known_issues.md](07_known_issues.md) | 已知問題、限制、容易出錯處、已更正的錯誤資訊 | 一定要讀 |
| [08_status_and_todo.md](08_status_and_todo.md) | 目前進度、待辦、待使用者決定的事 | 一定要讀 |
| [09_ai_onboarding.md](09_ai_onboarding.md) | 新對話 AI 必知事項、與使用者合作方式、常見誤解 | 一定要讀 |
| [10_conversation_only_knowledge.md](10_conversation_only_knowledge.md) | 只有對話知道、無法從檔案驗證的資訊與實測紀錄 | 想引用數字前 |
| [11_external_facts.md](11_external_facts.md) | 主機、金流、AI 價格、版權等外部事實（含查證狀態） | 做商業／部署決策前 |
| [12_quality_audit.md](12_quality_audit.md) | v0.2 題庫品質稽核、REVIEW／CAUTION、人工修正與下一步 | 品質驗收／改 parser 前 |
| [13_ai_review_pipeline.md](13_ai_review_pipeline.md) | AI 審查資料包的分類、輸出與完整性驗證 | 交付 AI 審查前 |
| [14_coverage_audit.md](14_coverage_audit.md) | 來源 CSV 與已下載／解析／網站匯出題庫的涵蓋範圍比對 | 查詢年度與類科涵蓋範圍 |
| [15_manual_fix_verification.md](15_manual_fix_verification.md) | 人工修正逐題對照官方 PDF 的進度與結果 | 人工核對題目內容 |
| [16_project_audit.md](16_project_audit.md) | 2026-12-16 專案整體盤點、資料夾用途、風險與下一步 | 全專案盤點／交接 |\n| [17_learning_data_architecture.md](17_learning_data_architecture.md) | 學習資料架構、作答事件、弱點分析／進步曲線／複習演算法規格（規劃中） | 開始學習分析系統前 |\n| [18_learning_metadata_inventory.md](18_learning_metadata_inventory.md) | 183 份試卷的欄位覆蓋、題目分類缺口及 exam_v1 遷移盤點 | 開始作答事件實作前 |

**建議閱讀順序：** 本檔 → 09 → 01 → 02 → 08 → 07 → 其餘依需要。

## 4. 現況快照（2026-12-15）
- 三份解析程式（`exam_pipeline.py`、`exam_pipeline_v02.py`、`upload/exam_pipeline.py`）均為 v0.2，內容一致。
- GitHub Actions run `49074674772` 已成功完成 v0.2 解析、網站匯出及 AI 審查資料包；題庫涵蓋範圍稽核另由 run `49084355344` 完成。
- 解析摘要：183 份、9,150 題；OK 8,777、CAUTION 338、REVIEW 題目 35。
- `review_list.csv` 共 36 列：35 題目 REVIEW + 1 列 `103080_0111` 試卷層級版面警示。
- 網站索引：183 份、9,142 題；8 題列於 `site/excluded.csv`，官方答案均確認一律給分，原因標籤為 `all_answers_accepted`。
- `site/check_long_stems.csv` 目前只有標題列，長題幹異常 0 題（101090_0401 第 42～46 題共用 passage 已修正）。
- `manual_fixes.json` 有 41 筆修正對應，41/41 均能對應網站匯出題目；已逐題核對官方 PDF 37/41；新增核對 `104120_0309#2、#30`、`101170_0102#16`、`111090_0116#7`，尚餘 `102140_0220#44～47` 4 筆因官方 PDF 無法讀取而維持 `CANNOT_VERIFY`。詳見 [15_manual_fix_verification.md](15_manual_fix_verification.md)。
- 品質稽核文件：[12_quality_audit.md](12_quality_audit.md)。
- 2026-12-15 追加來源核對：`104120_0309#2、#30` 已取得同一 `c=141` 官方試題及答案 PDF；`101170_0102#16`、`111090_0116#7` 亦已完成官方試題及標準答案／更正答案核對。四題均 PASS，累計 37/41。`102140_0220#44～47` 仍因官方 PDF 端點無法讀取而維持 CANNOT_VERIFY。
- `101090_0401#42` 長題幹已依官方 PDF 修正；第 42～46 題共用完整 passage，長題幹異常清單目前為 0 題。
- 解析與匯出已完成；逐題正確率、異常題處理與瀏覽器實際操作尚未驗收。
- AI 審查資料包：最新 summary 已驗證排除 8 題、人工修正 41 筆且全部進入人工確認清單、完整性驗證均為 true；最新 Actions run [49074674772](https://github.com/Isekaitw/test-webside/actions/runs/49074674772) 成功。
- 題庫涵蓋範圍稽核：來源 CSV 中符合「法學知識與英文／測驗題」的 5,813 列資料，合併為 183 份試卷，涵蓋民國 101–115 年；183/183 均已下載、解析及匯出網站，解析 9,150 題、網站 9,142 題、排除 8 題。詳見 [14_coverage_audit.md](14_coverage_audit.md)，Actions run [49084355344](https://github.com/Isekaitw/test-webside/actions/runs/49084355344) 成功。
- AI 詳解、法條對照、考點熱度、帳號、付款均未實作。

## 5. 檔案位置
| 項目 | 位置 | 備註 |
|---|---|---|
| 流程腳本 | `exam_pipeline.py` | GitHub main 的解析版本為 v0.2；本機版本是否同步未知 |
| 網站前端 | `site/index.html` | 讀取 `site/data/index.json` 與各試卷 JSON；作答狀態存在 localStorage |
| 官方資料集 | `ExamQandA_Csv.csv`（考選部開放資料，約 28 MB） | 使用者持有 |
| 工作資料夾 | GitHub 的 `work/`（PDF、manifest、cache、output） | Actions 已使用提交內容完成 v0.2 解析；本機是否同步未知 |
| 本知識庫 | `project_kb/`（本資料夾） | 建議連同上述檔案一起備份 |

## 6. 開新對話的建議開場（複製使用）
> 這是一個既有專案。請先閱讀 PROJECT_INDEX.md 與 09_ai_onboarding.md、08_status_and_todo.md、07_known_issues.md，再回答。文件中標示 `[建議]`、`[推測]`、`[僅對話]` 的內容不要當成已確認事實；涉及價格、額度、條款的資訊請重新查證。我不會寫程式，指令請給我可直接貼到 Windows PowerShell 的完整版本。我接下來要做的是：＿＿＿＿。

## 7. 維護規則
- 每次完成重要進展，更新 `08_status_and_todo.md` 與對應文件，並在下方「變更紀錄」加一行。
- 修改 `exam_pipeline.py` 的解析規則時，**必須同步提高 `PARSER_VERSION`**（否則舊快取會被誤用），並更新 03、04、05。
- 外部事實（價格、額度、條款）寫進 11 時，標明查證日期。

## 2026-12-15 整體盤點補充

- 已盤點 GitHub main 的主要目錄、解析器、匯出程式、AI 審查包、來源涵蓋報表及 Actions workflow。正式題庫 183 份／9,142 題；解析 9,150 題；排除 8 題；人工修正 41 筆，官方 PDF 已核對 37/41；長題幹異常 0 題。
- 根目錄四份 AI／人工比對原始 JSON 均保留；另在 `site/data/imported/` 保留三份整理副本，並新增資料夾說明。該資料夾不會自動併入網站題庫。
- 新增 [16_project_audit.md](16_project_audit.md) 作為本次整體盤點及下一步依據。未搬動或刪除 PDF、快取、parser 輸出及正式題庫。

## 變更紀錄
- 2026-12-10：初版，依整段對話建立。
- 2026-12-12：更新 v0.2 Actions 成功結果、網站資料狀態及下一階段待辦。
- 2026-12-12：新增 v0.2 題庫品質稽核，釐清 REVIEW 題目數與 CSV 列數差異，確認 36 筆人工修正均有對應匯出題目。
- 2026-12-13：修正 AI 審查包統計與完整性檢查；Actions 自動執行成功，驗證 8 題排除、41 筆人工修正及 50 列人工確認資料。
- 2026-12-13：完成 101090_0401 第 42～46 題官方 PDF 核對，修正共用文章及第 42 題錯誤長題幹；Actions run 49074674772 成功。
- 2026-12-13：新增來源涵蓋範圍稽核，確認預設科目範圍內 183/183 份來源試卷均已下載、解析及網站匯出，年度為民國 101–115 年；Actions run 49084355344 成功。
- 2026-12-13：完成第二批官方 PDF 核對，103080_0112 第 1～7 題的題幹、選項及標準答案均相符；人工修正核對累計 12/41。

- [13 AI 品質稽核資料包](13_ai_review_pipeline.md)


- 2026-12-15：追加官方 PDF 核對 `104120_0309#2、#30`、`101170_0102#16`、`111090_0116#7`，累計 37/41；剩餘 4 題 `102140_0220#44～47` 維持 `CANNOT_VERIFY`。下一步轉為抽查 8 題排除紀錄。詳見 [15_manual_fix_verification.md](15_manual_fix_verification.md)。


- 2026-12-15：完成 8 題排除項目官方答案核對；`102190_0204#39` 官方答案更正 PDF 第 1 頁明確記載「一律給分」。已將 exporter 與 CSV 原因標籤改為 `all_answers_accepted`，不改排除邏輯。詳見 [12_quality_audit.md](12_quality_audit.md) 第 5D 節。

- 2026-12-15：收到 `102190_301_0204_M.pdf` 官方答案更正 PDF，確認第 39 題一律給分；8/8 排除題官方答案核對完成。`export_site.py` 與 `site/excluded.csv` 已修正原因標籤為 `all_answers_accepted`，排除數量及題庫題數不變。
\n- 2026-12-17：新增 [17_learning_data_architecture.md](17_learning_data_architecture.md)，記錄目前 localStorage 作答狀態的限制、逐次作答事件與場次資料模型、題目分類治理、分析指標、弱點分析／進步曲線／SRS／推薦規格及測試驗收條件。此文件是規劃規格，尚未實作；不含 AI API、帳號、付款或部署變更。\n
- 2026-12-17：完成階段 A 題目中繼資料盤點。確認 183/183 份來源試卷有科目欄位，但網站索引尚未匯出；題目層級尚無知識點／難度標籤；exam_v1 只有每題累計狀態，無法還原逐次作答。新增 [18_learning_metadata_inventory.md](18_learning_metadata_inventory.md)，建議下一步先實作 exam_v2 schema、備份與遷移測試。未修改網站程式或題庫輸出。


## 2026-12-30 最新進度補充

v0.4 手動重建 workflow 已合併並啟用，但首次執行 run `52648079341` 在更新考選部來源清單時因 runner 網路不可用而失敗；尚未進入年度下載／解析，也沒有 PDF 封存成果。請以 [08_status_and_todo.md](08_status_and_todo.md) 末尾的 2026-12-30 紀錄為最新狀態。main 目前正式題庫仍是 v0.2；v0.4 parser 整合程式不等於已發布。


### 2026-12-30 單年度重建修正

PR #6 已合併。單年度 v0.4 執行會驗證並使用已提交的官方 CSV 快照；完整 `all` 重建仍即時刷新來源。修正尚未重新執行，101 年尚無下載／解析結果。最新狀態見 [08_status_and_todo.md](08_status_and_todo.md)。


## 2026-12-30 v0.4 單年度流程修正

- 首次 v0.4 workflow run [52648079341](https://github.com/Isekaitw/test-webside/actions/runs/52648079341) 因 runner 無法連線考選部而在來源清單更新步驟失敗，未進入年度下載／解析。
- PR [#6](https://github.com/Isekaitw/test-webside/pull/6) 已合併（`c4f331c977f0877fa9274ead2148abe7b5448736`）：單年度改用已提交並驗證欄位及年度範圍的官方 CSV；完整 `all` 重建仍刷新即時官方來源。
- PR #6 合併後尚無新的 v0.4 workflow run；101 年下載／解析尚未開始。詳細紀錄見 [08_status_and_todo.md](08_status_and_todo.md)。


## 2026-12-30 PR #5／#6 合併後最新狀態

- PR [#5](https://github.com/Isekaitw/test-webside/pull/5) 已合併（`19cbd7d05527316a71028fbea4d6e63f761f7d6b`）：v0.4 手動 workflow 已在 main，支援選擇 `all` 或民國 101–115 年；單年度不會執行全庫 merge/export。
- PR [#6](https://github.com/Isekaitw/test-webside/pull/6) 已合併（`c4f331c977f0877fa9274ead2148abe7b5448736`）：單年度使用 parser-v0.4 分支已提交的官方來源 CSV 快照；完整 `all` 仍刷新即時來源。
- PR #6 合併後尚未有新的 workflow run，101 年下載／解析／PDF 封存尚無成果。先前 run [52648079341](https://github.com/Isekaitw/test-webside/actions/runs/52648079341) 是在即時來源更新階段因 runner 網路錯誤失敗。
- parser 版本為 v0.4.0；workflow 可手動啟動不等於 v0.4 題庫已建置或正式發布。詳細狀態以 [08_status_and_todo.md](08_status_and_todo.md) 末尾紀錄為準。
