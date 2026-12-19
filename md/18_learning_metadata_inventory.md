# 18 題目中繼資料盤點與作答資料遷移狀態

> 更新日期：2026-12-17。本文同時記錄 main 原始盤點及 PR #2 分支目前狀態；不可把未合併分支當成正式網站。

## 1. main 原始基準

- 183 份試卷；9,142 題一般可計分題；8 題全選項給分題在排除清單。
- main 的 site/data/index.json 原先有 k、exam、level、year、n，沒有 subject／subject_id。
- main 題目 JSON 主要欄位為 n、s、o、a，可選 p、c；沒有逐題 topic、difficulty、topic_status、scoring_status metadata。
- main 使用 localStorage exam_v1，以 question ID 保存 box/due/w/r/last 等累計狀態，沒有逐次 attempts 或完整 session。

## 2. PR #2 分支已補上的試卷 metadata

- site/data/index.json 目前在 PR #2 分支為 183 筆，包含原始 subject 及正規化 subject_id。
- 正規化後：159 份一般「法學知識與英文」、24 份含「原住民族行政及法規」，合計 183。
- 原始 subject 保留，避免正規化時丟失來源文字；subject_id 用於篩選及 taxonomy 適用性。
- export_site.py 與 taxonomy_metadata.py 共同提供 subject 正規化及新題目 metadata 預設值。

## 3. PR #2 分支題目層級 metadata

新匯出題目預設：
- topic_ids：空陣列。
- topic_status：unclassified。
- difficulty：unknown。
- scoring_status：依計分資格設定；只有單一正解的一般題可進一般計分，特殊給分題為瀏覽／非計分狀態。

這些預設值是資料治理欄位，不表示題目已完成分類。逐題人工標註尚未開始；不可依試卷 subject、題幹關鍵字或 AI 猜測自動建立 verified topic。

## 4. PR #2 分支作答資料模型

PR #2 新增 site/storage-v2.js，並在 site/index.html 接線：
- localStorage exam_v2，包含 schema_version、created_at、updated_at、user_key、question_state、attempts、sessions、legacy_summary、migration。
- 遷移前將 exam_v1 原始字串備份到 exam_v1_backup；原始 exam_v1 保留不刪除。
- 舊版逐題狀態複製至 question_state；舊累計摘要保存在 legacy_summary，不拆成虛構 attempts，也不補造日期。
- 新提交才新增 attempts；練習入口建立 sessions；重複提交以 attempt ID／提交狀態避免重複計數。
- 損壞資料、備份失敗、無效 v2 或儲存失敗時採安全失敗，不以空資料覆蓋舊紀錄。
- 新版分析以 legacy_summary 作為舊資料基線，再加上新 attempts；進步曲線只呈現開始記錄事件後的時間序列。

## 5. 分析資料邊界

- 錯題本保留歷史錯誤；最近結果可更新，但不抹除曾經答錯的紀錄。
- 日／週進步曲線只聚合有時間戳的有效新事件，不把 legacy aggregate 當作每日歷史。
- 題目級待加強提示是題目層級的保守提示，不等於科目或知識點弱點診斷。
- 知識點分析只允許 topic_status=verified；目前沒有已完成人工核對的逐題標籤。
- 特殊給分題及多個可接受答案題不建立一般計分 attempt；PR #1 的瀏覽專區仍是獨立未合併分支。

## 6. 分類審核工具鏈

- scripts/build_topic_review_queue.py：產生一般計分題的人工審核清單；不猜測 topic。
- scripts/split_topic_review_batches.py：依 subject_id 分組、question_id 穩定排序後分批，預設每批 100 題。
- scripts/import_topic_annotations.py：驗證人工填寫 CSV，輸出獨立 JSONL sidecar；檢查題號、topic 適用性、狀態、難度及 verified 必要審查 metadata。
- 匯入器不直接改寫 site/data 正式題庫；reconciliation 工具已完成並通過測試，會分開輸出 candidates／conflicts／unchanged，保留既有非預設標籤。

## 7. 已知缺口與下一步

1. taxonomy 逐題人工標註尚未開始；未驗證前不輸出知識點弱點排名。
2. reconciliation 工具已實作並通過 CI，但尚無真實人工標註資料可供執行；每批完成後才產生候選／衝突報告。
3. 瀏覽器端整合及 localStorage 容量／寫入失敗情境仍需實際驗收。
4. 手機／桌面主要任務流程尚未完成驗收。
5. localStorage 仍是單一瀏覽器本機資料；沒有帳號、跨裝置同步或雲端備份。
6. PR #1 與 PR #2 尚未整合；兩者同時修改 exporter 與前端入口，需先完成分支整合再進行完整端到端驗收。

## 8. 狀態聲明

PR #2 CI run 50007002760 通過 Node 36 項、Python 32 項及 Python 語法編譯。PR #2 尚未合併或部署；main 仍是 exam_v1 基準。

## 9. 2026-12-19 考試／類科對照資料

為取代只依試卷 `subject` 欄位篩選的舊介面，新增正式考試類科對照資料：

- 新檔：`site/data/exam_catalog.json`；重建工具：`scripts/build_exam_catalog.py`。
- 執行 `python scripts/build_exam_catalog.py` 可從來源 CSV 與目前試卷索引重建；`python scripts/build_exam_catalog.py --check` 可在 CI 中檢查是否過期。
- 來源：專案內考選部試題清單 `ExamQandA_Csv.csv`。
- 對應方式：以試題網址中的 `code`（考試代碼）及 `s`（節次／試題代碼）組合成網站 paper key，對應每份試卷的官方「考試及等別」與「類科代碼／類科組別」。
- 對現有 `site/data/index.json` 的 183 份試卷逐一比對，183 份全部匹配，未匹配 0 份。
- 每份試卷可以對應一個或多個考試及等別；每個等別保留官方類科代碼與名稱。考試及等別的歷年寫法經規則正規化為 10 個選項（高考三級、普通考試、三等、四等、高員三級、員級、警正、薦任升官等、員級晉高員、佐級晉員級等）；原始官方名稱完整保留在 `source_levels`，不丟失來源資訊。網站前端以此資料建立考試選單與類科核取方塊。
- 類科多選以 OR 聯集方式篩選；只有同時符合年度、考試及所選類科的試卷題目才可進入隨機候選池。「全部類科」與個別類科互斥。
- 開始練習、錯題總覽、勘誤題目、相關法條修正及複習的共用範圍篩選已改為考試／類科；不再以科目下拉選單作為使用者的第一層選擇。
- 本資料是現有 183 份試卷可證實的對照，不宣稱涵蓋考選部全部考試或所有未收錄題庫。官方清單沒有提供的考試與類科關係不自行猜測。
## 10. 2026-12-19 類科與科目兩層篩選（取代第 9 節舊版多選類科操作）

- 練習流程改為「年度 → 考試及等別 → 類科單選 → 科目複選 → 抽題」。
- 類科是單選下拉選單，另設搜尋欄即時過濾選項；搜尋不會改變已選類科。切換考試或選定年度後，若原類科不再適用，清除類科與科目選擇。
- 科目清單由所選年度、考試及等別、類科所對應的試卷 subject_id／subject 動態產生；使用核取方塊複選，沒有「全部類科」或「全部科目」選項。
- 抽題候選必須同時符合年度、考試及等別、單一類科及至少一個所選科目；科目多選採聯集。
- 錯題總覽、勘誤題目、相關法條修正與複習的共用範圍篩選同步使用可搜尋類科單選及科目複選。這些瀏覽頁可不指定類科／科目，以維持原本的寬範圍檢視能力。
- 類科與科目資料仍以官方考試清單及現有試卷索引為準，不推測缺漏的考試對應。
