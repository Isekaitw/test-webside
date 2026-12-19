# 02 系統架構

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[03 檔案職責](03_code_files.md)、[04 流程](04_workflows.md)、[05 資料與依賴](05_data_and_dependencies.md)

## 1. 總覽（已實作 vs 規劃）
```
[考選部開放資料集 CSV]──┐
                         ▼
        ┌─────────────────────────────────────────────┐
        │ 離線流程腳本 exam_pipeline.py（本機／GitHub Actions）│  ◀── 已實作 v0.2
        │  下載 PDF → 解析題目/答案 → 檢查旗標 → 輸出   │
        └──────┬──────────────────┬───────────────────┘
               ▼                  ▼
   work/output/papers/*.json   review_list.csv / summary.txt
               │
               │  export_site.py（已存在）
               ▼
   網站題庫資料（精簡 JSON）──▶ site/index.html（靜態網站）
               │                         │
               │                         ├─ 瀏覽器 localStorage：作答進度、錯題本（已實作）
               │                         ├─ 回報錯誤連結 → 免費表單（未設定）
               │                         └─ 帳號/同步 → Supabase（規劃）
               │
   [離線 AI 詳解流程]（規劃）──▶ 在題目資料加上 exp 欄位
   [法條對照]（規劃）  ──▶ 在題目資料加上 law 欄位
   [付款]（規劃）       ──▶ 代收平台 → 通知 → 更新訂閱狀態
```
主機規劃：Cloudflare Pages（靜態檔案）。程式碼放私人 GitHub 儲存庫、自動部署。`[建議]`（見 06、11）

## 2. 模組與職責（概念層）
| 模組 | 執行位置 | 狀態 | 說明 |
|---|---|---|---|
| 資料來源 | 考選部／data.gov.tw | 外部 | CSV 提供「列」，每列指向試題與答案 PDF 網址 |
| 下載模組 | 使用者電腦 | 已實作 | 去重、慢速下載、記錄雜湊、可續跑 |
| 試題解析模組 | 使用者電腦 | 已實作 | 依「選項標記位置」切題幹與選項；備援為縮排法 |
| 答案解析模組 | 使用者電腦 | 已實作 | 座標法＋依序讀法互相核對；解析更正備註 |
| 驗證與旗標模組 | 使用者電腦 | 已實作 | HARD／SOFT 旗標決定 OK／CAUTION／REVIEW |
| 快取與平行處理 | 使用者電腦 | 已實作 | 依檔案雜湊＋解析版本快取；多處理程序 |
| 輸出模組 | 使用者電腦 | 已實作 | 每份試卷 JSON、待確認清單、統計 |
| 網站匯出 | `export_site.py`／GitHub Actions | 已實作並成功執行 | 套用人工修正、排除不可用題目並輸出網站 JSON |
| 網站前端 | 瀏覽器 | 已接上完整題庫 | `site/index.html` 讀取 `site/data/`；仍待瀏覽器實測 |
| AI 詳解 | 離線批次 | 規劃 | 盲答→比對→重跑→程式驗證 |
| 帳號／資料庫 | Supabase | 規劃 | 只放使用者資料，**不放題庫** |
| 付款 | 代收平台 | 規劃 | 初期人工開通 |

## 3. 關鍵架構原則（原因見 [06](06_decisions.md)）
1. **題庫放靜態檔，使用者資料放資料庫。** 免費資料庫容量與流量小，題庫放進去很快吃滿。`[建議]`
2. **所有重運算都在離線完成**（解析、詳解），網站只讀成品，所以網站不需要後端或 AI API。`[使用者]`
3. **寧可少，不要錯：** 驗證不過的題目不上線／不顯示詳解，並進入待確認清單。`[建議]`
4. **官方答案是唯一基準。** 官方只公布題目與答案，沒有詳解。`[資料]`
5. **預留功能插槽：** 網站用功能旗標與 Slots 註冊機制，之後開啟功能不用重寫畫面。`[程式碼]`（原型）

## 4. 執行環境邊界（容易誤解，見 [09](09_ai_onboarding.md)）
- GitHub Actions 可在 runner 上使用已提交的 PDF、CSV、程式及修正檔完成解析與匯出；本機也可執行相同指令。助理不會直接操作使用者的 Windows 電腦。
- 使用者電腦：Windows、PowerShell 5.1、Python 3.12、`pdfplumber` 0.11.11。`[使用者]`
- 專案資料夾最初放在 OneDrive 桌面下，助理建議搬到不同步位置（是否已搬**未知**）。`[使用者]`


## 5. 2026-12-17 PR #2 分支架構補充

PR #2 的未合併分支新增兩個前端模組：storage-v2.js 負責 exam_v1 備份遷移、schema 驗證、attempt/session 儲存；learning-analytics.js 負責事件聚合、進步曲線、錯題、待加強提示及規則推薦。另新增 taxonomy.json 與人工分類 queue／importer／batch 工具。這些功能目前只存在 feature/exam-v2-storage 分支，不代表 main 或正式網站已上線。PR #1 特殊給分題瀏覽專區則在另一分支 feature/parser-v03-multiselect。兩個 PR 都維持 draft、未合併、未部署。

## 6. 統一架構基準

本文件保留原始模組說明與設計理由；跨 PR 的實際檔案樹、資料流、main／PR #1／PR #2 差異及文件責任，請以 [20_project_architecture.md](20_project_architecture.md) 為準。後續開發順序請以 [21_development_roadmap.md](21_development_roadmap.md) 為準。