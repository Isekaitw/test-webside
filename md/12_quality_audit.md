# 12 題庫品質稽核（v0.2）

> 稽核日期：2026-12-12。資料來源為 GitHub `main` 分支的 v0.2 解析產出、網站匯出資料及 `manual_fixes.json`。本次完成結構與資料一致性檢查；尚未逐題對照考選部原始 PDF，因此不把解析旗標或人工修正的存在視為答案正確證明。

## 1. 稽核摘要

| 項目 | 數量 | 稽核判讀 |
|---|---:|---|
| 試卷 | 183 | 已完成 v0.2 全量解析 |
| 解析題目 | 9,150 | 解析輸出總數 |
| OK | 8,777 | 沒有觸發旗標，不等於已人工驗證 |
| CAUTION | 338 | 均為 SOFT 旗標，須依類型解讀 |
| REVIEW 題目 | 35 | 有 HARD 旗標，需檢查 |
| REVIEW 試卷層級紀錄 | 1 | `103080_0111`，21/50 題解析失敗 |
| REVIEW CSV 總列數 | 36 | 35 題目列 + 1 試卷層級列 |
| 網站匯出 | 9,142 題 | 8 題排除 |
| 人工修正 | 41 筆 | 41/41 均可對應到網站匯出的題目；33/41 已逐題核對官方 PDF |
| 長題幹 | 1 題 | `101090_0401#42`，745 字 |

**重要釐清：** 先前摘要中的 REVIEW 35 是「題目數」。`review_list.csv` 有 36 列，是因為另加了一列 `103080_0111` 的試卷層級版面警示，並非多出一題 REVIEW。

## 2. REVIEW 旗標分布

以下為旗標出現次數；同一題可能同時有兩個 HARD 旗標，不能把各列數字相加當成題目數。

| HARD 旗標 | 出現次數 | 判讀 |
|---|---:|---|
| `option_boundary_ambiguous` | 20 | 無標記版面無法可靠判定題幹與四個選項的界線 |
| `split_failed(marks=0)` | 20 | 找不到選項標記且行切分失敗 |
| `split_failed(marks=1)` | 3 | 標記數不足，切分失敗 |
| `split_failed(marks=3)` | 5 | 標記數不足，切分失敗 |
| `stem_empty` | 3 | 題幹未被辨識 |
| `duplicate_options` | 2 | 解析出的選項文字重複；實際是數字／股數等內容沒有被讀出 |
| `text_not_conserved` | 2 | 清理前後文字無法完整對應 |
| `private_use_chars` | 2 | 文字含 PDF 私用區字元 |
| `layout_unsupported(21/50)` | 1 | 試卷層級警示：該卷有 21/50 題觸發 HARD |

### 2.1 集中問題試卷

| 試卷 | REVIEW 題目列 | 判讀 |
|---|---:|---|
| `103080_0111` | 21 | 英文題及部分數字選項的無標記版面切分失敗；另有 1 列試卷層級警示 |
| `103080_0112` | 7 | 部分中文選項使用舊式特殊字元／標記，切分失敗 |
| `102140_0220` | 3 | 篇章結構題的題幹與文章空格未能正確組合 |
| `101170_0102` | 1 | 私用區字元及文字保留問題 |
| `104120_0309` | 2 | 中文選項標記切分失敗 |
| `111090_0116` | 1 | 私用區字元及文字保留問題 |

### 2.2 人工修正已覆蓋主要 REVIEW

檢查 `manual_fixes.json` 共 41 個鍵，全部都能對應到網站匯出題目，沒有找不到題目的修正鍵。

已直接檢查網站匯出 JSON 的代表例：
- `103080_0111`：第 25、29 題原解析的數字選項重複，匯出資料已補回完整選項；英文題第 31 題等亦已補回題幹與選項。
- `103080_0112`：第 1 至 7 題已補回題幹與選項，網站匯出有完整 50 題。
- `102140_0220`：第 44 至 47 題已補回篇章結構題的題幹、選項及共同文章，網站匯出有完整 50 題。

這證明修正有進入網站資料，不代表修正內容已逐題與官方 PDF 核對。下一輪應抽查原始 PDF 與修正內容是否完全一致。

## 3. CAUTION 分布

338 筆 CAUTION 的旗標分布如下：

| SOFT 旗標 | 題數 | 判讀 |
|---|---:|---|
| `passage_without_header` | 200 | 題目依賴前文／篇章，但 PDF 沒有明確的「請依下文回答」標題；多數可能是正常的克漏字或篇章題，應抽樣檢查文章是否接對 |
| `english_blank_unverified` | 93 | 英文題幹未符合程式對英文填空題的簡單辨識條件；可能是一般英文句型／字義題，不應直接當成解析錯誤 |
| `multi_answer` | 41 | 答案更正或給分說明涉及多個可接受答案；需核對答案 PDF 的更正說明及網站呈現 |
| `corrected_answer` | 4 | 依答案 PDF 的更正說明改採單一答案；需抽查更正文字是否正確解析 |

### 分類建議

- **合理提醒、可先抽樣：** `passage_without_header`、`english_blank_unverified`。這兩類旗標本身不代表題目不可用。
- **答案品質優先檢查：** `multi_answer`、`corrected_answer`。確認答案集合、批改邏輯及前端呈現一致。
- **不要為了降低 CAUTION 數量而刪除旗標。** 若抽樣證明某類旗標只是提醒，應另行調整旗標名稱或說明，而不是降低解析檢查強度。

## 4. 排除題目

`site/excluded.csv` 有 8 題；其中 7 題標記為 `all_answers_accepted`，另 1 題（`102190_0204#39`）也已由官方答案 PDF 確認一律給分，已完成原因標籤修正：

- `101120_0106#21`
- `102190_0204#39`
- `104080_0112#30`
- `108070_0202#45`
- `108130_0223#25`
- `110170_0105#14`
- `111170_0104#29`
- `111190_0205#10`

8 題均有題幹與四個選項，且官方答案 PDF 均確認「一律給分」。維持排除狀態；排除原因已改為 `all_answers_accepted`，沒有放寬匯出條件。

## 5. 原始 PDF 核對：101090_0401 第 42～46 題

**已完成原始 PDF 核對並修正。** 官方試題 PDF 第 4 頁明確標示「請依下文回答第 42～46 題」，五題共用同一篇十七世紀科學史文章；第 42 題的空格位於 Galileo 的觀測成果句中，文章後續包含 Leeuwenhoek、Harvey、Newton 的內容及第 43～46 題空格。

- [考選部原始試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=Q&code=101090&c=301&s=0401&q=1)：第 4 頁，題組說明及完整文章。
- [考選部標準答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=S&code=101090&c=301&s=0401&q=1)：第 42～46 題答案依序為 A、B、C、D、A，與原解析一致。
- 原解析錯誤：第 42 題 stem 錯誤收進文章後半段（745 字）；passage 只保留文章前半段。第 43～46 題 stem 原本為空白，但 passage 同樣只有前半段。
- 已在 `manual_fixes.json` 新增 `101090_0401#42` 至 `#46` 五筆修正：五題共用完整 980 字 passage，第 42 題 stem 清空；各題選項及答案不變。
- 沒有修改 parser，`PARSER_VERSION` 仍為 `0.2`。

### 修正後驗證

GitHub Actions run [49074674772](https://github.com/Isekaitw/test-webside/actions/runs/49074674772) 成功：
- parser v0.2 確認通過；183 份試卷、9,150 題的解析統計不變。
- 網站匯出 183 份、9,142 題；排除 8 題。
- `export_site.py` 顯示已套用人工修正 41 題。
- 網站 JSON 的第 42～46 題均有完整相同 passage，五題 stem 均為空白，選項及答案保留。
- `site/check_long_stems.csv` 只剩標題列，長題幹異常由 1 題降為 0。
- AI 審查摘要：manual fixes 41 筆、41/41 進入人工確認；人工確認 CSV 50 列、AI-only CSV 330 列；8 題排除全數納入；三項完整性驗證均為 true。

目前此異常已由原始 PDF 確認並修正，不再列為待辦。下一步改為分批核對其餘人工修正及 8 題排除紀錄。



## 5A. 第二批官方 PDF 核對：103080_0112 第 1～7 題

**已完成 7 題逐題核對。** 考選部官方試題 PDF 第 1 頁的第 1～7 題，與 `manual_fixes.json` 中的題幹及四個選項逐項相符；官方標準答案 PDF 的第 1～7 題答案亦與目前答案 B、D、B、A、C、A、D 一致。這批 7 題均通過，不需修改人工修正、parser 或網站資料。

- [官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=103080&q=1&s=0112&t=Q)
- [官方標準答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=103080&q=1&s=0112&t=S)
- 詳細逐題紀錄：[15_manual_fix_verification.md](15_manual_fix_verification.md)

截至本次，41 筆人工修正已有 33 筆逐題核對官方 PDF，尚餘 8 筆。這個結果只涵蓋上述 12 題，不代表其他人工修正或整份試卷均已驗證。

## 5B. 第三批官方 PDF 核對：103080_0111

已核對 21 筆人工修正：第 25、29、31～37、39～50 題。考選部官方試題 PDF 的數字／股數選項、英文題幹與選項、三組共用文章及篇章結構選項，均與修正內容相符；官方標準答案 PDF 的 21 題答案也全部相符。

第 47～50 題原本的人工題組提示沒有包含官方「各題答案內容不重複」規則，已依原始試題 PDF 補入 manual_fixes.json。本次沒有修改 parser。更新後網站匯出需由 Actions 重建驗證。

- [官方試題 PDF（代號 3201）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=206&code=103080&q=1&s=0111&t=Q)
- [官方標準答案 PDF（代號 3201）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=103080&q=1&s=0111&t=S)
- 試題 PDF：第 25、29 題及第 31～50 題含題組文章與選項均可直接核對。
- 標準答案 PDF：第 25、29、31～50 題答案表逐題核對一致。

截至本次，41 筆人工修正已有 33 筆完成官方 PDF 核對，尚餘 8 筆。

## 6. 網站匯出檢查

- 183 份試卷、9,142 題匯出。
- 8 題因沒有可用答案或選項而排除。
- 41 筆人工修正鍵全部對應到網站匯出的題目，沒有未匹配鍵。
- `103080_0111`、`103080_0112`、`102140_0220` 的網站 JSON 已檢查代表題目，人工補正後題幹／選項／文章均有輸出。
- `layout_unsupported` 是整份試卷的診斷旗標；匯出程式不會因這個旗標直接排除整份試卷，而是逐題依 HARD 旗標與人工修正決定是否匯出。

### 5C. 來源不可用項目紀錄

2026-12-14 嘗試核對 `102140_0220#44～47`：cache 中保存的考選部官方試題及答案 URL 均已確認，但 PDF 端點在本輪無法讀取；4 題標記為 `CANNOT_VERIFY`，未使用第三方資料代替，也未修改人工修正。另對 `104120_0309#2、#30` 找到一份官方答案頁（題號 2=D、30=A），但官方頁面參數 `c=142` 與 cache 中題目 URL 的 `c=141` 不一致，且試題 PDF 尚未取得，故不算完成核對。人工修正官方 PDF 核對數仍為 33/41。

## 7. 下一步執行順序（2026-12-15 更新）

### P0-A：資料品質
1. `102140_0220#44～47` 4 題仍為 `CANNOT_VERIFY`；取得可讀取的官方試題及答案 PDF 後再核對，不用 cache 或第三方資料代替。
2. `102190_0204#39` 的官方答案 PDF 待重新讀取；其餘 7 題排除項目已由官方答案 PDF 確認為「一律給分」。
3. 將 `accepted_answers=[\"ALL\"]` 的排除原因標籤改為 `all_answers_accepted`，保持排除邏輯及題庫題數不變。
4. 分層抽查 35 題 REVIEW、338 題 CAUTION，以及 passage／英文題旗標。

### P0-B：再決定是否修改 parser
- 若錯誤只限個別題目，使用人工修正，不必升 parser 版本。
- 若同一種版面錯誤可在多份 PDF 重現，建立最小重現案例後才規劃 parser v0.3。
- 在確認測試案例前，不改解析規則、不清除任何快取。

### P1：網站功能驗收
題庫資料檢查完成後，再驗收作答、批改、多答案、CAUTION 提示、錯題本、統計及手機版面。

## 8. 證據檔案

- `work/output/summary.txt`
- `work/output/review_list.csv`
- `site/excluded.csv`
- `site/check_long_stems.csv`
- `manual_fixes.json`
- `export_site.py`
- `site/data/papers/*.json`


## 5D. 2026-12-15 排除題逐筆抽查

`site/excluded.csv` 的 8 筆都能對應到 v0.2 cache 中的實際題目；每題均有題幹及 4 個選項，且旗標為 `SOFT:multi_answer`、`accepted_answers=["ALL"]`。因此，這 8 題並非缺少選項；真正的排除原因是答案紀錄表示「一律給分」，沒有可供一般單選練習使用的唯一正解。

### 官方答案核對

| 試卷／題號 | 官方答案 PDF 備註 | 題目／選項對照 | 結果 |
|---|---|---|---|
| `101120_0106#21` | 第 21 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `104080_0112#30` | 第 30 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `108070_0202#45` | 第 45 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `108130_0223#25` | 第 25 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `110170_0105#14` | 第 14 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `111170_0104#29` | 第 29 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `111190_0205#10` | 第 10 題一律給分 | 官方試題 PDF 可對上題號、題幹及四選項 | PASS |
| `102190_0204#39` | 本輪無法讀取官方答案 PDF | cache 有完整題幹、四選項及 `ALL` 紀錄，但未重新核對官方答案頁 | CANNOT_VERIFY |

官方來源（考選部）：
- [101120_0106 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=101120&q=1&s=0106&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=101120&q=1&s=0106&t=M)
- [104080_0112 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=104080&q=1&s=0112&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=104080&q=1&s=0112&t=M)
- [108070_0202 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=131&code=108070&q=1&s=0202&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=131&code=108070&q=1&s=0202&t=M)
- [108130_0223 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=108130&q=1&s=0223&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=108130&q=1&s=0223&t=M)
- [110170_0105 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=110170&q=1&s=0105&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=110170&q=1&s=0105&t=M)
- [111170_0104 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=111170&q=1&s=0104&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=111170&q=1&s=0104&t=M)
- [111190_0205 試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=111190&q=1&s=0205&t=Q)／[答案更正 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=111190&q=1&s=0205&t=M)
- `102190_0204` 的題目與答案 PDF 已列在 `work/pdf/`，但本輪無法重新讀取答案檔；先保留待核對，不以 cache 取代官方文件。

### 結論與整理建議

- 7/8 題已由官方答案 PDF 確認為「一律給分」；第 8 題維持 `CANNOT_VERIFY`。
- 這 7 題從一般單選計分題庫排除是合理的；若日後要保留其學習價值，可另設「不計分／官方一律給分」呈現方式，不應假設某一選項為唯一正解。
- 目前 `export_site.py` 將此情況與缺答案／缺選項共用 `no_usable_answer_or_options`，文字不夠精確。建議下一個小修正只將原因標籤改為 `all_answers_accepted`，不改排除規則、不改題目數；待核對 `102190_0204#39` 後再一併完成。
- 本次沒有修改 `site/excluded.csv`、`export_site.py`、parser 或任何題目內容；8 題仍維持排除。


## 5E. 2026-12-15 最後一筆排除題官方答案核對完成

使用者提供的考選部官方答案更正 PDF（`102190_301_0204_M.pdf`）第 1 頁，標示第 39 題答案為 `#`，備註明確寫「第39題一律給分」。因此 8/8 題排除紀錄均已確認為官方一律給分題。此核對只確認官方答案處置，不代表本題題幹與四個選項已重新逐字比對試題 PDF。

已完成原因標籤小修正：
- `export_site.py`：先判斷 `accepted_answers == ["ALL"]`，排除原因寫入 `all_answers_accepted`；只有真正缺答案或缺選項時才使用 `no_usable_answer_or_options`。
- `site/excluded.csv`：`102190_0204,39` 改為 `all_answers_accepted`；其餘 7 題原本已完成官方確認，原因標籤也將在匯出程式重建時一致更新。
- 排除邏輯、排除題數（8）、網站可用題數（9,142）均不變；未修改 parser、題目內容或答案。


## 5F. 2026-12-15 REVIEW 與人工修正交叉清查

本次以 `work/output/review_list.csv` 的 35 筆 REVIEW 題目列，逐筆比對 `manual_fixes.json`，並參照 `md/15_manual_fix_verification.md` 的官方 PDF 核對紀錄。

| 項目 | 數量 | 判讀 |
|---|---:|---|
| REVIEW 題目列 | 35 | 不含 `103080_0111` 的試卷層級警示列 |
| 有對應 manual_fixes | 35/35 | 每筆 REVIEW 題目均已有人工修正資料 |
| 已有官方 PDF 核對紀錄 | 32/35 | 依現有 37/41 核對紀錄，扣除 4 筆待核對項目；其中 REVIEW 清單內有 3 題 |
| REVIEW 中仍待官方核對 | 3 | `102140_0220#45～47` |
| 額外待核對人工修正 | 1 | `102140_0220#44`，不在 35 筆 REVIEW 題目列內 |

### 判讀與後續

- `103080_0111` 的 21 筆 REVIEW 題目已由人工修正補回題幹／選項，且 `md/15_manual_fix_verification.md` 記錄已逐題核對官方試題及答案 PDF。試卷層級 `layout_unsupported(21/50)` 是原始解析層級警示，不能單憑該列推論目前網站匯出仍缺 21 題。
- `103080_0112#1～7`、`104120_0309#2、#30`、`101170_0102#16`、`111090_0116#7` 亦有既有官方核對紀錄。
- `102140_0220#44～47` 的官方 PDF 目前仍不可讀取；不以 cache 或網站 JSON 取代官方文件。#45～47 是 REVIEW 題目列中的 3 筆待核對項目，#44 是額外的人工修正待核對項目。
- `review_list.csv` 是依原始 parser v0.2 旗標產生的稽核清單，並不會因 `manual_fixes.json` 已補正就自動清除原始 HARD 旗標。因此應保留原始解析警示作為追溯資料，另以人工修正／官方核對狀態呈現目前處理結果；不可直接刪除原始警示或把未核對項目標為通過。

**結論：35 筆 REVIEW 並非 35 筆未處理。現有紀錄顯示 35/35 均有人工修正，32/35 有官方 PDF 核對紀錄；真正尚待官方來源確認的 REVIEW 題目為 `102140_0220#45～47`。本次只完成清單交叉清查，沒有修改題目、答案、`manual_fixes.json` 或 parser。**


## 5G. 2026-12-15 CAUTION 多答案／更正答案首批抽查

依 `work/output/ai_review/ai_review.jsonl` 篩選 `SOFT:multi_answer` 與 `SOFT:corrected_answer`：共 45 題，其中 41 題多答案、4 題更正答案。41 題多答案中有 8 題 `accepted_answers=["ALL"])，已列入 8 題官方一律給分排除清單；其餘 33 題仍需逐題核對答案 PDF 的可接受答案，不可把多答案自動當成錯誤或直接改成單一答案。

### 更正答案 4 題：官方 PDF 首批核對

| 題目 | 官方更正答案 PDF 註記 | 現有 accepted_answers | 結果 |
|---|---|---|---|
| `106090_0211#41` | 第 41 題答 D 給分 | D | PASS |
| `108070_0202#39` | 第 39 題答 A 給分 | A | PASS |
| `111190_0205#24` | 第 24 題答 C 給分 | C | PASS |
| `112090_0118#12` | 第 12 題答 D 給分 | D | PASS |

四題現有答案均與考選部官方更正答案 PDF 備註一致。前兩題為篇章結構題，`stem` 欄位留空，但共同文章已放在 `passage`，官方試題 PDF 也明確列出題組文章與該題選項；不應僅因 stem 空白就判為資料缺漏。尤其 `108070_0202` 官方題組另註明答案選用不能重複，該限制需隨題組資料保留。

官方來源：
- `106090_0211#41`：[官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=106090&q=1&s=0211&t=Q)；[官方更正答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=106090&q=1&s=0211&t=M)，備註「第41題答Ｄ給分」。
- `108070_0202#39`：[官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=131&code=108070&q=1&s=0202&t=Q)；[官方更正答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=131&code=108070&q=1&s=0202&t=M)，備註「第39題答Ａ給分，第45題一律給分」。第45題屬既有排除題。
- `111190_0205#24`：[官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=111190&q=1&s=0205&t=Q)；[官方更正答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=111190&q=1&s=0205&t=M)，備註「第24題答Ｃ給分」。
- `112090_0118#12`：[官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=112090&q=1&s=0118&t=Q)；[官方更正答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=112090&q=1&s=0118&t=M)，備註「第12題答Ｄ給分」。

### 本批結論

- 更正答案：4/4 題官方答案註記與現有 accepted_answers 相符。
- 多答案：41 題中 8 題為 ALL 並已排除；其餘 33 題尚待逐題核對官方答案更正說明。
- 本批沒有發現需要修改答案或題目內容的證據；未修改 parser、`manual_fixes.json`、網站題庫或排除清單。


## 5H. 2026-12-15 33 題多答案官方備註核對

依 `work/output/ai_review/ai_review.jsonl` 中 33 題非 ALL 的 `SOFT:multi_answer`，逐份開啟對應考選部官方答案 PDF，核對備註中的題號與可接受選項。**33/33 題均找到對應官方備註，且現有 `accepted_answers` 的字母集合與官方備註的單一選項集合一致。**本次沒有發現應新增或刪除單一選項字母的題目。

| 題目 | 官方備註接受的單一選項 | 題目 | 官方備註接受的單一選項 |
|---|---|---|---|
| `101090_0402#13` | B、D | `102170_0106#25` | A、D |
| `103120_0412#8` | A、D | `104120_0308#47` | A、B |
| `104140_0213#25` | A、D | `105180_0205#20` | B、C |
| `106130_0415#47` | B、D | `106150_0216#35` | A、D |
| `106190_0205#23` | B、C | `106190_0206#17` | A、D |
| `106190_0206#20` | A、C | `107070_0202#7` | B、C |
| `107090_0210#9` | C、D | `107090_0210#22` | B、D |
| `107090_0211#2` | A、B | `108090_0213#7` | B、C |
| `108090_0213#13` | B、D | `108130_0223#33` | B、C |
| `108130_0414#41` | A、C | `108170_0203#28` | A、B |
| `110130_0206#11` | A、D | `110150_0214#24` | A、B、C |
| `111090_0116#22` | B、D | `111090_0116#24` | B、D |
| `111130_0206#6` | C、D | `111170_0105#24` | A、C |
| `111190_0206#22` | A、C | `113080_0112#14` | A、D |
| `113080_0113#3` | A、B、D | `113080_0113#26` | A、C |
| `113080_0113#29` | B、C | `114120_0204#18` | A、B、C |
| `115080_0114#19` | B、C | | |

### 重要的資料模型限制（需另行處理）

官方備註不只列出單一選項，也常列出可接受的組合，例如「答Ａ或Ｄ或AD者均給分」、「答Ａ或Ｂ或C或AB或AC或BC或ABC者均給分」。目前 `exam_pipeline.py` 的 `parse_answers()` 使用 `re.findall("[A-E]", ...)`，會把備註中的字母攤平成集合；例如 A、D、AD 會變成 `accepted_answers=["A","D"]`，無法保留「AD」這個完整組合。

因此，本次 33/33 的結果只確認「單一選項集合」相符，**不代表所有官方允許的複選組合已被網站評分邏輯完整支援**。另有 8 題官方一律給分，已由既有排除機制處理。本項需在確認網站作答介面及評分函式如何處理多選後，再設計能保留完整允許組合的資料欄位與測試；在此之前不直接改 parser 或正式題庫。

### 官方來源（答案更正 PDF）

以下均為考選部官方答案／更正答案 PDF：
- [101090_0402](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=101090&q=1&s=0402&t=M)、[102170_0106](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=507&code=102170&q=1&s=0106&t=M)、[103120_0412](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=103120&q=1&s=0412&t=M)、[104120_0308](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=104120&q=1&s=0308&t=M)、[104140_0213](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=104140&q=1&s=0213&t=M)、[105180_0205](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=105180&q=1&s=0205&t=M)。
- [106130_0415](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=106130&q=1&s=0415&t=M)、[106150_0216](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=801&code=106150&q=1&s=0216&t=M)、[106190_0205](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=106190&q=1&s=0205&t=M)、[106190_0206](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=106190&q=1&s=0206&t=M)、[107070_0202](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=107070&q=1&s=0202&t=M)、[107090_0210](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=107090&q=1&s=0210&t=M)、[107090_0211](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=107090&q=1&s=0211&t=M)。
- [108090_0213](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=108090&q=1&s=0213&t=M)、[108130_0223](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=108130&q=1&s=0223&t=M)、[108130_0414](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=101&code=108130&q=1&s=0414&t=M)、[108170_0203](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=511&code=108170&q=1&s=0203&t=M)、[110130_0206](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=110130&q=1&s=0206&t=M)、[110150_0214](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=501&code=110150&q=1&s=0214&t=M)。
- [111090_0116](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=111090&q=1&s=0116&t=M)、[111130_0206](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=111130&q=1&s=0206&t=M)、[111170_0105](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=111170&q=1&s=0105&t=M)、[111190_0206](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=111190&q=1&s=0206&t=M)、[113080_0112](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=301&code=113080&q=1&s=0112&t=M)、[113080_0113](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=113080&q=1&s=0113&t=M)、[114120_0204](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=114120&q=1&s=0204&t=M)、[115080_0114](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=115080&q=1&s=0114&t=M)。

**結論：33/33 題官方備註已核對；字母集合正確，但複選組合資訊有被 parser 簡化的風險。此輪僅新增稽核紀錄，未修改 parser、題目、答案或網站評分功能。**


## 5I. 2026-12-15 多答案資料模型與網站判分設計確認

本輪檢查 `site/index.html`、`exam_pipeline.py` 與 `export_site.py` 的實際程式：

- `site/index.html` 的選項由四個按鈕產生，每題只設定一個 `sess.picked`；沒有 checkbox 或多選狀態。
- 判分為 `q.a.includes(L[sess.picked])`，即選到 `q.a` 中任一單一字母便算答對。
- 作答結果顯示 `q.a.join(" 或 ")`，並在多答案時標示「選任一個皆給分」。
- `export_site.py` 將 parser 的 `accepted_answers` 輸出至網站欄位 `a`。
- 因此，現行網站的「多答案」語意是「多個可接受的單選答案」，並非複選題。現有 33 題單一字母集合可支援目前的單選判分；官方備註同時列出的組合答案，現行 UI 無法讓考生提交，故不應宣稱已支援。

### 33 題官方答案模式清單（依已核對的官方答案 PDF 備註）

以下模式以每個可接受的完整作答字串表示；例如 `AD` 是同時選 A、D 的組合，不等同於單選 A 或單選 D。這份清單用於未來 parser 的 fixture／回歸測試，不代表目前網站能提交組合答案。

| 題目 | 官方備註列出的可接受模式 |
|---|---|
| `101090_0402#13` | B、D |
| `102170_0106#25` | A、D、AD |
| `103120_0412#8` | A、D、AD |
| `104120_0308#47` | A、B、AB |
| `104140_0213#25` | A、D、AD |
| `105180_0205#20` | B、C、BC |
| `106130_0415#47` | B、D、BD |
| `106150_0216#35` | A、D、AD |
| `106190_0205#23` | B、C、BC |
| `106190_0206#17` | A、D、AD |
| `106190_0206#20` | A、C |
| `107070_0202#7` | B、C、BC |
| `107090_0210#9` | C、D、CD |
| `107090_0210#22` | B、D |
| `107090_0211#2` | A、B、AB |
| `108090_0213#7` | B、C |
| `108090_0213#13` | B、D |
| `108130_0223#33` | B、C、BC |
| `108130_0414#41` | A、C、AC |
| `108170_0203#28` | A、B |
| `110130_0206#11` | A、D、AD |
| `110150_0214#24` | A、B、C |
| `111090_0116#22` | B、D |
| `111090_0116#24` | B、D |
| `111130_0206#6` | C、D、CD |
| `111170_0105#24` | A、C |
| `111190_0206#22` | A、C、AC |
| `113080_0112#14` | A、D |
| `113080_0113#3` | A、B、D |
| `113080_0113#26` | A、C |
| `113080_0113#29` | B、C |
| `114120_0204#18` | A、B、C、AB、AC、BC、ABC |
| `115080_0114#19` | B、C |

### 建議資料格式與測試邊界

未來若決定新增複選功能，建議在保留舊欄位 `a` 的前提下，新增 `accepted_patterns`，其元素為完整答案字串，例如：

```json
{
  "a": ["A", "D"],
  "accepted_patterns": ["A", "D", "AD"]
}
```

設計原則：

1. `a` 繼續供現有單選介面使用，確保舊題庫與舊版網站相容。
2. `accepted_patterns` 才表示完整可接受的答案模式；複選判分時應將考生選項正規化（固定 A→E 順序）後，與模式做完全相等比對，不可只檢查是否包含其中一個字母。
3. Parser 應保留答案備註中的 token 邊界，不能再用 `re.findall("[A-E]", ...)` 把 `AD` 拆成 A、D。遇到無法可靠辨識的格式應標記待人工確認，不可猜測組合。
4. 回歸測試至少涵蓋：只有單選替代答案（B／D）、單選加組合（A／D／AD）、多選三字母及其子組合（A／B／C／AB／AC／BC／ABC）、僅單選但含多個字母（A／B／D）、全給分（ALL）、更正答案與無法解析的備註。
5. 在複選 UI、資料匯出、判分、答案揭示與統計報表全部完成測試前，不得把組合模式接入正式計分流程。

### 本輪結論

- 現行網站單選判分的行為已確認，現有 `a` 欄位符合目前「任選一個單一選項給分」的需求。
- 官方組合模式有獨立保存的價值，但要等複選 UI 與判分規格一起設計；單獨改 parser 會造成資料格式與網站功能不一致。
- 本輪只補充稽核與設計紀錄；未修改 parser、題庫 JSON、網站 UI、判分函式或部署設定。


## 5J. 2026-12-15 複選介面與判分測試規格草案（尚未實作）

本節把 5I 的資料模型建議轉成可驗收的 UI／判分規格。這是設計與測試規格，不代表已開發或已上線。

### 一、題型呈現規則

1. 舊題目沒有 `accepted_patterns` 時，完全沿用目前單選按鈕與既有判分方式。
2. 若 `accepted_patterns` 全部只有單一字母（例如 `["B","D"]`），仍顯示單選題；意思是 B 或 D 任選其一。
3. 只有當官方模式中至少存在一個多字母答案（例如 `"AD"`）時，才將該題標示為複選題，改用 checkbox。
4. 複選題的提示文字應清楚寫「可複選，請依題意選取所有你認為正確的選項」；不能只靠 checkbox 外觀暗示。
5. 複選題提供「確認答案」及「清除選取」操作；未選任何選項時不可送出，避免空集合被誤判。
6. 顯示答案時，應列出完整可接受模式（例如「A、D、AD」），並註明「完全符合其中一種組合即可」；不可再顯示成「選任一個皆給分」。
7. 作答統計沿用每題一次作答結果；不因勾選多個選項而重複計題或重複累計。

### 二、判分規則

- 將考生所選字母去重，並依 A→E 排序，形成標準答案字串。
- 只有標準答案字串與 `accepted_patterns` 中某一個模式完全相等才算答對。
- 不採部分給分；除非官方公告明確列出該部分組合為可接受模式。
- 不得以「選到任何一個正確字母」作為複選題判對條件，否則會錯把 A、D、AD 當成相同答案。
- `ALL` 維持現有排除／不計分流程，不送入一般複選判分。
- 更正答案若官方只接受單一選項，仍用單選題；若公告明確列出組合，才使用複選題模式。

### 三、代表性測試案例

| 類別 | accepted_patterns | 考生選取 | 預期 |
|---|---|---|---|
| 多個單選替代答案 | B、D | B | 正確 |
| 多個單選替代答案 | B、D | D | 正確 |
| 多個單選替代答案 | B、D | BD | 不適用於單選 UI；資料判分應拒絕未列出的 BD |
| 單選或雙選均接受 | A、D、AD | A | 正確 |
| 單選或雙選均接受 | A、D、AD | D | 正確 |
| 單選或雙選均接受 | A、D、AD | AD | 正確 |
| 單選或雙選均接受 | A、D、AD | AB | 錯誤 |
| 三選項及其組合 | A、B、C、AB、AC、BC、ABC | ABC | 正確 |
| 三選項及其組合 | A、B、C、AB、AC、BC、ABC | AC | 正確 |
| 三選項及其組合 | A、B、C、AB、AC、BC、ABC | A | 正確 |
| 三選項及其組合 | A、B、C、AB、AC、BC、ABC | AD | 錯誤 |
| 順序正規化 | A、D、AD | DA | 正規化為 AD，正確 |
| 重複選項 | A、D、AD | AAD | 去重為 AD，正確 |
| 空選取 | A、D、AD | 空集合 | 不可送出 |
| 全給分題 | ALL | 任意 | 不進入一般判分 |
| 舊版資料 | 無 accepted_patterns，a=[A,D] | D | 舊邏輯正確，確保向下相容 |

### 四、UI／資料整合驗收清單

- [ ] 舊題庫無新增欄位時，所有題目仍照原本單選方式作答與判分。
- [ ] 只有多字母組合模式的題目才切換成複選介面。
- [ ] 單選題不出現複選提示；複選題有清楚提示與確認按鈕。
- [ ] 複選判分先排序及去重，再與完整模式精確比對。
- [ ] 不接受未列出的部分組合或超集合。
- [ ] 作答後答案揭示完整列出所有官方可接受模式。
- [ ] 錯題紀錄、答題進度、重新作答與題目切換不會殘留上一題勾選狀態。
- [ ] 手機窄螢幕可操作 checkbox、確認及清除按鈕。
- [ ] 33 題官方模式逐題建立 fixture；Parser 解析結果與人工整理的模式逐筆完全一致。
- [ ] 8 題 `ALL`、4 題更正答案及一般單選題回歸測試通過。
- [ ] 測試通過前，不更新正式題庫、不觸發正式重建或部署。

### 五、實作順序建議

1. 先建立 33 題固定 fixture 與 parser 單元測試，只驗證解析，不改正式輸出。
2. 再實作純函式判分測試（單選／複選分開），確認精確集合比對。
3. 接著在本機或預覽環境實作複選 UI，測試題目切換、清空、送出、答案揭示及行動裝置版面。
4. 對照正式題庫抽樣及全量回歸測試，確認舊資料相容。
5. 最後才考慮正式重建與部署；正式發布前需另外確認。

**本節狀態：規格草案，未實作、未改動網站與題庫。**


## 5K. 2026-12-16 Parser 答案模式解析單元測試

本輪已把答案備註解析抽成純函式 `parse_accepted_answer_notes(text)`，並由 `parse_answers()` 呼叫。解析器會保留完整 token，例如 `A`、`D`、`AD`、`ABC`，不再把組合 token 拆成單一字母；全形 A–E 也會先正規化。全給分備註仍回傳 `["ALL"]`。

新增 `tests/test_parser_answer_notes.py`，使用 33 題人工稽核清單建立合成官方備註句，驗證：
- 33 題每個完整模式均可保留；
- 全形字母、雙字母與三字母組合不會被攤平；
- 單一答案更正及 `ALL` 維持原語意；
- 不會自行推導官方未列出的組合（例如 B、D 不會自動變成 BD）。

### 測試結果

- GitHub Actions：Multi-answer contract tests，Run `49697999854`，14 tests 全數通過。
- Parser 版本 0.2 的自動重建工作流程亦成功完成（Run `49697907357`）；183 份試卷、9,150 題解析、9,142 題匯出、8 題排除，輸出檔案無差異，沒有產生題庫資料提交。
- 解析器單元測試目前使用合成備註句，驗證 parser 的文字解析函式；尚未以 33 份官方 PDF 的原始 `extract_text()` 輸出逐題做端到端比對。因此不能宣稱所有 PDF 原文格式都已涵蓋。
- 本輪沒有改網站 UI、判分方式或正式題庫輸出；網站仍是單選介面。完整組合 token 現在可由解析函式保留，但尚未新增獨立網站欄位或啟用複選計分。

**狀態：Parser 純函式解析與合成回歸測試已完成並通過；官方 PDF 原始文字端到端驗證及複選 UI／判分整合仍待後續處理。**


## 5L. 2026-12-16 官方答案 PDF 原文備註解析回歸測試

本輪將 5K 的合成句測試改為直接使用官方答案 PDF 文字擷取出的備註原文。逐一查閱 27 份官方答案 PDF，對應 33 題多答案稽核清單；每筆 fixture 都保留實際備註行（包含全形／半形字母、同一行多題、中文逗號及「一律給分」等情況），測試直接呼叫 parse_accepted_answer_notes()，比對題號與完整接受模式。

### 原文格式涵蓋

- 一般替代答案：例如「第13題答Ｂ或Ｄ者均給分」。
- 含組合 token：例如「第25題答Ａ或Ｄ或AD者均給分」，應解析為 ["A","D","AD"]。
- 同一備註行多題：例如「第17題答Ａ或Ｄ或AD者均給分，第20題答Ａ或Ｃ者均給分」，兩題都要獨立正確解析。
- 三字母組合：A、B、C、AB、AC、BC、ABC，且混合全形及半形字元。
- 同一行同時含全給分與多答案：108130_0223 的備註包含「第25題一律給分」及「第33題答Ｂ或Ｃ或BC者均給分」，分別保留 ALL 與組合模式。

### 測試與範圍

- 新 fixture：tests/fixtures/multi_answer_patterns.json，33 筆均加入官方 PDF 原文備註。
- 測試：tests/test_parser_answer_notes.py 改為直接解析原文 fixture，並增加同一行多題及 ALL 混合案例。
- GitHub Actions：Multi-answer contract tests，Run 49717073576；「Run multi-answer contract tests」步驟已成功，包含既有判分合約測試及原文 parser 測試。
- 另以相同解析規則逐筆核對 33 個 fixture，33/33 均符合預期；沒有發現目前正規表示式漏解析的案例。

### 本輪結論

官方 PDF 原始文字中的 33 題答案備註已直接作為 parser 回歸測試輸入，不再只依賴人工合成句。此結果證明目前已測到的官方備註格式可保留完整 token；不代表已覆蓋所有年份、所有 PDF 版型或所有可能的文字擷取異常。未修改網站 UI、判分方式、正式題庫資料或部署設定。


## 5M. 2026-12-16 實際 PDF → pdfplumber → Parser 端到端驗證

5L 的原文備註 fixture 已再升級為直接讀取專案內的官方答案 PDF。`tests/fixtures/multi_answer_patterns.json` 為 33 筆案例加入 `answer_pdf` 路徑；新增測試會對每份不同 PDF 呼叫正式 `exam_pipeline.parse_answers()`，由該函式內部使用 `pdfplumber` 擷取文字，再呼叫 `parse_accepted_answer_notes()`，最後逐題比對完整接受模式。

- 涉及 27 份實際官方答案 PDF、33 題稽核案例。
- GitHub Actions workflow 新增 `pdfplumber` 安裝步驟，確保測試環境具備正式解析器依賴。
- Run 49717227053（commit 34bbc50c5896ab4a86845c57249bfb036de07fbe）成功；15 tests 全數通過，包含 `test_all_33_patterns_from_actual_official_pdfs`。
- 33/33 題均由實際 PDF 經 `parse_answers()` 解析後，得到與官方備註相符的完整模式；同一 PDF 內多題備註、全形／半形混合字母、雙／三字母組合，以及 ALL 與一般多答案同列的情況均通過。

**結論：已完成 33 題、27 份 PDF 的實際 pdfplumber→Parser 端到端回歸驗證。這仍是針對已收錄 PDF 與已知備註版型的測試，不代表涵蓋所有可能的 PDF 版型。未修改正式題庫輸出、網站 UI、判分方式或部署設定。**


## 5N. 2026-12-16 Parser v0.3 與網站複選功能整合（PR #1）

本輪將答案模式保留、網站匯出與前端作答整合在同一變更中，避免只升級 parser、卻讓含組合答案的題目仍被匯出器排除。

### Parser 與資料格式
- `PARSER_VERSION` 升為 `0.3`；快取檔名包含版本號，因此 v0.3 不會沿用 v0.2 的解析快取，完整重解析時仍使用既有 PDF。
- 新增 `accepted_patterns`，保留官方公告列出的完整模式，例如 `["A", "D", "AD"]`、`["A", "B", "C", "AB", "AC", "BC", "ABC"]`。
- 舊欄位 `accepted_answers` 保留，網站 `a` 欄位只放單一字母答案，確保舊版單選語意不被組合 token 改變。
- 新增 `site_answer_contract.py` 驗證答案模式及選項範圍；未驗證的複選答案仍排除，`ALL` 題仍以 `all_answers_accepted` 排除。

### 網站行為
- `accepted_patterns` 全部為單一字母時，維持原本單選按鈕；只有官方模式包含多字母組合時，才顯示複選操作。
- 複選作答先去重並按 A→E 正規化，再與官方完整模式精確比對；不接受未公告的部分組合或額外選項。
- 答案揭示與錯題本顯示完整接受模式；作答進度及複習統計仍以每題一次作答計算。
- 既有題庫若沒有 `accepted_patterns`，前端沿用 `a` 單選欄位。
- 8 題官方「一律給分」題仍不匯入一般計分測驗。

### 測試結果
- GitHub Actions：Run `49720744582`，21 項 Python 測試全數通過；包含既有多答案合約、33 題／27 份官方答案 PDF 端到端解析、3 題實際試題 PDF→`build_paper()`→完整答案模式紀錄、匯出欄位驗證。
- 同一 workflow 的 Node.js 測試通過，涵蓋多個單選替代答案、單選／複選混合接受模式、三選項組合、答案順序正規化、舊題庫相容，以及網站 inline JavaScript 語法檢查。
- 測試網址：[GitHub Actions Run 49720744582](https://github.com/Isekaitw/test-webside/actions/runs/49720744582)。
- 變更目前位於 Draft PR #1，尚未合併至 `main`。

### 尚未執行的項目與發布界線
- 尚未在完整 183 份試卷上執行 v0.3 全量重解析與網站資料匯出；該步驟由合併後的 `Rebuild question bank with parser v0.3` 工作流程執行。
- 因尚未重建正式 `site/data`，目前不能宣稱 33 題已進入正式網站題庫。
- 本輪未合併 PR、未觸發正式重建、未部署網站；`main` 分支及正式網站資料維持原狀。

**結論：Parser v0.3、匯出資料契約、網站複選介面與精確判分已完成程式整合及自動測試；全量重建、正式資料差異審查與發布仍待 PR 核准後進行。**

## 5O. 2026-12-16 官方多種答案題一律使用複選介面

依照官方接受答案的語意，判斷作答介面不應只看是否存在雙字母／多字母組合，而應看官方是否列出多種可接受模式：

- `["B", "D"]`：顯示複選控制；只選 B 或只選 D 各自得分，B+D 因不在官方接受模式中而不得分。
- `["A", "D", "AD"]`：顯示複選控制；A、D、AD 三種選法都得分。
- `["A", "B", "C", "AB", "AC", "BC", "ABC"]`：顯示複選控制，七種官方列出的組合均得分。
- 只有一種單一答案（例如 `["C"]`）仍顯示單選控制；`["ALL"]` 維持全題給分處置，不顯示作答控制。

判分維持「選取組合與官方接受模式精確相符」；不自行推導未公告的組合，也不自行提供部分給分。Node.js 回歸測試新增 `["B", "D"]` 的複選介面與精確組合判分案例。此修正只改前端控制類型判斷及測試，不改 parser、匯出資料格式、題目納入範圍或正式部署狀態。


## 5P. 2026-12-16 特殊給分題獨立瀏覽分類（取代複選作答設計）

依最新產品規格，原始試題若為單選題，即使考選部公告多個可接受答案，也不轉成複選作答。這類題目不進入一般練習，而是獨立保留為特殊給分題，供查閱題幹、選項、官方給分模式及官方答案／修正公告 PDF。

### 分類與匯出規則

- `multiple_accepted_answers`：官方答案備註列出兩個以上可接受模式（包含多個單一選項及其明確列出的組合）。
- `all_answers_accepted`：官方公告全題一律給分。
- 以上兩類輸出至 `site/data/special_questions.json`，不輸出至一般 `site/data/papers/*.json`，不計入一般題庫索引。
- 一般題庫只保留可正常計分的題目；特殊給分題不參與隨機練習、整份作答、錯題本、SRS 與統計。
- 特殊題保留題幹、選項、完整官方接受模式、試卷識別資訊，以及考選部官方試題／答案 PDF 來源連結。網站專區不提供作答按鈕或計分。
- 未驗證答案、HARD 旗標及其他無法安全匯出的題目仍依既有規則排除，不因特殊分類而放寬。

### 驗收要求

1. 33 題已核對的多答案給分題均進入特殊給分資料，不混入一般題庫。
2. 8 題全題給分題均進入特殊給分資料，不作答、不計分。
3. 特殊給分題能由網站獨立專區瀏覽，且可開啟官方答案／修正公告 PDF。
4. 一般題目仍使用單選介面；不得出現複選 UI 或組合選取判分。
5. 一般題庫數量、索引、隨機練習、整份作答、錯題本及 SRS 均不包含特殊給分題。
6. 完成全量 v0.3 重建後，逐筆比對 33 題及 8 題分類結果，再進行人工瀏覽器驗收。

**狀態：本節為本輪實作目標與驗收規格；尚待程式修改及 CI 驗證。PR 維持 Draft，不合併、不部署。**
