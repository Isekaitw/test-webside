# 15 人工修正官方 PDF 核對紀錄

> 更新日期：2026-12-14。只將能直接對照考選部官方試題 PDF，且答案能對照官方標準答案 PDF 的項目標記為「已核對」。與網站輸出一致、或只與快取文字一致，不單獨視為官方核對。

## 1. 進度

| 項目 | 數量 |
|---|---:|
| `manual_fixes.json` 總筆數 | 41 |
| 已逐題核對官方 PDF | 37 |
| 本次新增核對 | 21 |
| 尚待核對 | 4 |

已完成的兩批：
- `101090_0401#42` 至 `#46`：5 題，共用 passage 及題目位置已核對。
- `103080_0112#1` 至 `#7`：本次核對，見下表。

## 2. 本次核對：103080_0112 第 1～7 題

官方原始資料：
- [考選部 103 年普通考試試題 PDF（代號 4401）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=103080&q=1&s=0112&t=Q)
- [考選部 103 年普通考試標準答案 PDF（代號 4401）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=103080&q=1&s=0112&t=S)

逐題比對結果：

| 題號 | 題幹 | 四個選項 | 官方答案／現有答案 | 結果 |
|---:|---|---|---|---|
| 1 | 相符 | 相符 | B / B | PASS |
| 2 | 相符 | 相符 | D / D | PASS |
| 3 | 相符 | 相符 | B / B | PASS |
| 4 | 相符 | 相符 | A / A | PASS |
| 5 | 相符 | 相符 | C / C | PASS |
| 6 | 相符 | 相符 | A / A | PASS |
| 7 | 相符 | 相符 | D / D | PASS |

**結論：7/7 筆人工修正均與官方試題 PDF 相符；標準答案 7/7 也與官方答案 PDF 相符。** 本批不需要修改 `manual_fixes.json`，也不需要修改解析程式或網站輸出。

官方試題 PDF 的第 1～7 題文字可直接核對題幹與選項；官方答案 PDF 的答案表可核對第 1～7 題答案。這次只核對這 7 題，不代表同卷其他題目已完成人工驗證。

## 2A. 第三批核對：103080_0111 第 25、29、31～37、39～50 題

官方原始資料：
- [考選部 103 年高考三級試題 PDF（代號 3201）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=206&code=103080&q=1&s=0111&t=Q)
- [考選部 103 年高考三級測驗式試題標準答案 PDF（代號 3201）](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=201&code=103080&q=1&s=0111&t=S)

逐項核對結果：
- 第 25、29 題：題幹及四個數字／股數選項與官方試題 PDF 相符；已依官方原文補正第 25 題「最遲幾年內實行」及第 29 題題幹用字。
- 第 31～37、39～43 題：英文題幹、四個選項及第 41～43 題共用文章相符。
- 第 44～46 題：題幹、選項及共用文章相符。
- 第 47～50 題：四組選項順序與共用文章相符。原人工修正的題組提示未包含官方「各題答案內容不重複」規則，已依官方題組指示補入各題 stem，避免網站漏掉作答條件。
- 以上 21 題答案均與官方標準答案 PDF 相符：25=C、29=D、31=D、32=A、33=C、34=B、35=D、36=B、37=A、39=B、40=B、41=D、42=C、43=C、44=D、45=B、46=B、47=B、48=A、49=D、50=A。

**結論：21/21 題已完成官方 PDF 核對；其中第 47～50 題已修正題組提示文字。** 本次只核對 manual_fixes.json 中列出的修正欄位與答案，不代表整份試卷所有題目均已人工驗證。GitHub Actions run [49213360227](https://github.com/Isekaitw/test-webside/actions/runs/49213360227) 已成功重建；第 25、29、47～50 題的最新題幹及選項已在網站 JSON 再次核對。第二次補正第 25、29 題題幹後，run [49213531543](https://github.com/Isekaitw/test-webside/actions/runs/49213531543) 的解析、匯出與稽核步驟成功，但最後推送因 `main` 同時更新而遭拒。隨後 run [49213641667](https://github.com/Isekaitw/test-webside/actions/runs/49213641667) 全部步驟成功；已重新讀取網站 JSON，確認第 25、29 題題幹與選項，以及第 47～50 題補充後的題組指示均已進入正式匯出。



## 2B. 本輪來源可用性檢查（未計入已核對數）

### 102140_0220 第 44～47 題

已從 v0.2 cache 取得官方原始檔案 URL：
- 試題 PDF：`https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=Q&code=102140&c=701&s=0220&q=1`
- 答案 PDF：`https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=S&code=102140&c=701&s=0220&q=1`

本輪嘗試讀取考選部 PDF 端點，但查詢工具回傳不可存取；考選部公開查閱說明確認 92 年以後的考畢試題與測驗題標準答案應由其考畢試題查詢平台查閱（[官方查閱說明](https://wwwq.moex.gov.tw/content/wfrmContent.aspx?menu_id=242)）。目前無法取得可直接逐字比對的官方 PDF 內容，因此第 44～47 題一律維持待核對，狀態為 `CANNOT_VERIFY`，不以 cache、網站 JSON 或第三方文字替代官方核對，也不修改人工修正。

### 104120_0309 第 2、30 題

已找到考選部一份 104 年司法特考四等、科目代號 1141 的官方標準答案 PDF；其中第 2 題 D、第 30 題 A，與 cache 內答案一致（[官方答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=142&code=104120&q=1&s=0309&t=S#page=1)）。但 cache 記錄的題目／答案 URL 使用 `c=141`，目前找到的官方答案頁使用 `c=142`，且未能取得對應試題 PDF；無法確認兩個端點是否為同一類科檔案。因此只記為答案線索，不計入正式核對，題目第 2、30 題仍為待核對，未修改人工修正。



以下 4 筆尚未完成官方 PDF 逐欄核對：

- `102140_0220`：第 44～47 題（共 4 筆）
- `103080_0112`：本批第 1～7 題已完成（不列入待辦）

注意：`103080_0111` 的 21 筆人工修正已完成本次官方 PDF 核對；本清單只列 `manual_fixes.json` 中仍待核對的 4 筆修正項目。

## 4. 核對規則

每題逐項檢查：
1. 題號是否對應正確。
2. 題幹文字是否完整，沒有漏字或錯併。
3. A、B、C、D 四個選項是否逐字一致、順序正確。
4. passage／共用文章是否完整，題組範圍是否正確。
5. 現有答案是否與官方標準答案一致；如官方有更正答案，須一併查看更正紀錄。
6. 對照不清楚或 PDF 無法取得時，標記為 `CANNOT_VERIFY`，不可猜測，也不可自行改正式題庫。

## 5. 本次證據

- 官方試題 PDF：第 1 頁第 1～7 題。
- 官方標準答案 PDF：第 1 頁第 1～7 題答案表。
- GitHub `manual_fixes.json`：41 筆修正鍵；本批 7 筆內容均未更動。
- GitHub `work/cache/103080_0112_ab842b4b_e6836596_v0.2.json`：僅用於確認既有答案及解析紀錄；不取代官方 PDF 作為核對依據。
- `103080_0111` 試題 PDF 第 2～4 頁及標準答案 PDF 第 1 頁：第 25、29、31～50 題的人工修正欄位與答案逐項核對；第 47～50 題已補回官方題組不重複答案指示。


## 2C. 2026-12-15 追加核對：104120_0309、101170_0102、111090_0116

本節為後續取得官方 PDF 後的追加紀錄，**優先於本文件 2B 舊版的來源可用性暫記**。只核對下列指定題目，不代表整份試卷所有題目均已人工驗證。

### 104120_0309（試題代號 1141）第 2、30 題

官方原始資料：
- [考選部官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=141&code=104120&q=1&s=0309&t=Q)
- [考選部官方標準答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=141&code=104120&q=1&s=0309&t=S)

試題 PDF 顯示考試別為「司法人員、移民行政人員」、四等考試、科目代號 1141，與題庫所記錄的試卷一致。逐題比對：

| 題號 | 題幹 | 四個選項及順序 | 官方答案／現有答案 | 結果 |
|---:|---|---|---|---|
| 2 | 相符 | 相符 | D / D | PASS |
| 30 | 相符 | 相符 | A / A | PASS |

此前以不同參數 `c=142` 取得的答案頁不作為本次依據；本次已取得與試題相同 `c=141` 的官方答案 PDF，並核對標準答案。兩題均通過，未修改 `manual_fixes.json`。

### 101170_0102（試題代號 2501）第 16 題

官方原始資料：
- [考選部官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=501&code=101170&q=1&s=0102&t=Q)
- [考選部官方標準答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=501&code=101170&q=1&s=0102&t=S)

官方試題 PDF 第 2 頁第 16 題的題幹及 A～D 選項，與人工修正紀錄相符；官方標準答案 PDF 顯示第 16 題答案 D，與現有答案 D 相符。**PASS**，未修改人工修正。

### 111090_0116（試題代號 4401）第 7 題

官方原始資料：
- [考選部官方試題 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=111090&q=1&s=0116&t=Q)
- [考選部官方更正標準答案 PDF](https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?c=401&code=111090&q=1&s=0116&t=M)

官方試題 PDF 第 1 頁第 7 題的題幹與四個選項相符；官方更正標準答案表第 7 題為 B，與現有答案 B 相符。**PASS**。本題答案依官方更正答案表確認。

### 本次追加結果

- 新增官方 PDF 核對：4/4 筆通過。
- 人工修正官方 PDF 核對累計：37/41。
- 尚未核對：`102140_0220#44～47` 共 4 筆。
- 本次未修改 `manual_fixes.json`、解析器或網站題庫。

### 102140_0220 第 44～47 題：仍維持 CANNOT_VERIFY

考選部官方試題及答案 PDF URL 已從 cache 取得，但本次查詢仍無法成功讀取官方 PDF。未以 cache、網站 JSON 或第三方內容代替官方來源。4 題仍不計入已核對數，等待官方原始文件可讀取後再逐題核對。


## 2D. 2026-12-15 排除題 `102190_0204#39` 官方答案確認

使用者提供考選部官方答案更正 PDF `102190_301_0204_M.pdf`。第 1 頁答案表第 39 題標示 `#`，頁面備註明確寫「第39題一律給分」。因此排除清單中的 8 題已全部確認官方答案處置為「一律給分」。本次僅確認答案處置，未重新逐字核對本題題幹及四個選項。

這筆是排除題原因核對，不屬於 `manual_fixes.json` 的 41 筆人工修正，因此人工修正官方 PDF 核對數仍為 37/41；`102140_0220#44～47` 仍為 4 筆 `CANNOT_VERIFY`。


## 2E. 2026-12-18 追加交叉核對：102140_0220 第 44～47 題（非官方文本旁證）

本次找到一份國立嘉義大學網站保存的教師甄選英文試題文件，其中收錄了與本題組相同的文章 **“Appeal Falls on Deaf Ears”**。該文件不是本次國家考試的官方試題或答案，因此只作為文章原文的獨立旁證，不取代考選部 PDF。

來源：
- [國立嘉義大學網站保存之英文試題文件（第 2 頁）](https://www.ncyu.edu.tw/ctedu/ServerFile/Get/e45d02ff-2268-428e-976a-f2455a1a50e9?nodeId=52488&sId=103633#page=2)

依該文件所收錄的文章原文，四個空格對應句子可逐一定位：
- 第 44 題：原文在「shifted to foreground music as opposed to background」後接「In other words, it’s hard to find a place to go where the music isn’t intrusively loud.」；對應目前選項 **C**。
- 第 45 題：原文在身體對噪音的壓力反應後接「Over time, it results in stress and fatigue, not to mention hearing damage.」；對應目前選項 **D**。
- 第 46 題：原文在鄰居受噪音影響的段落後接城市考慮限制室內音量；對應目前選項 **B**（Some suggest that new restrictions...）。
- 第 47 題：原文以「Who knows how many people are similarly avoiding clubs, bars and yes, restaurants, because they’re fed up with yelling at each other to be heard.」作結；對應目前選項 **B**。

### 交叉核對結果與限制

| 題號 | 目前答案 | 文章原文旁證 | 判讀 |
|---:|:---:|---|---|
| 44 | C | 原文句子直接吻合 | TEXT_MATCH |
| 45 | D | 原文句子直接吻合 | TEXT_MATCH |
| 46 | B | 原文句意與段落順序吻合 | TEXT_MATCH |
| 47 | B | 原文結尾句直接吻合 | TEXT_MATCH |

**目前可確認四題的合理答案為 C、D、B、B，且現有網站 JSON 的答案與文章原文一致。** 但這份旁證不是考選部官方試題／答案 PDF；考選部原始 PDF 端點本輪仍無法讀取。因此四筆官方核對狀態仍維持 `CANNOT_VERIFY`，不計入 37/41 的官方 PDF 核對數，也不將它們標記為官方 PASS。本次不修改 `manual_fixes.json`、題目答案或 parser。


## 2F. 2026-12-18 驗證狀態調整：102140_0220 第 44～47 題

依 2E 的獨立文章原文交叉核對結果，將四題的**內容驗證狀態**由待確認調整為已驗證，驗證層級標記為 `SECONDARY_TEXT_VERIFIED`。這表示文章段落、空格位置與目前答案已由獨立文本旁證確認；不是考選部官方 PDF 核驗。

| 題號 | 現有答案 | 內容驗證狀態 | 官方 PDF 狀態 |
|---:|:---:|---|---|
| 44 | C | SECONDARY_TEXT_VERIFIED | CANNOT_VERIFY |
| 45 | D | SECONDARY_TEXT_VERIFIED | CANNOT_VERIFY |
| 46 | B | SECONDARY_TEXT_VERIFIED | CANNOT_VERIFY |
| 47 | B | SECONDARY_TEXT_VERIFIED | CANNOT_VERIFY |

### 更新後的統計口徑

- 人工修正總數：41。
- 已完成內容驗證：41/41（37 題官方 PDF 核驗 + 4 題獨立文本交叉驗證）。
- 已完成官方 PDF 核驗：37/41。
- 尚缺官方 PDF 直接核驗：4 題（即本節四題）。

因此，這四題可在「內容驗證」層級標記為已驗證，但不得計入官方 PDF 核驗完成數。若未來取得考選部原始試題及標準答案 PDF，仍須補做官方來源核對，並將官方狀態更新為 `OFFICIAL_PDF_VERIFIED`。本次不修改 `manual_fixes.json`、答案、parser 或網站題庫；僅更新驗證紀錄。
