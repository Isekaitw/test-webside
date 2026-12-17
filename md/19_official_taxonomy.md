# 19 官方命題大綱知識點分類

> 建立日期：2026-12-17。依考選部公開命題大綱與本專案 183 份試卷來源 metadata 建立。
> 本文件建立的是「官方命題範圍分類架構」，不是已完成的逐題分類；尚未人工核對的題目不得用於知識點弱點分析。

## 1. 題庫科目盤點

`work/output/coverage/coverage_by_paper.csv` 的 183 份試卷只有三種科目文字形式，正規化後分為兩種：

| 正規化科目 | 試卷數 | 備註 |
|---|---:|---|
| 法學知識與英文 | 159 | 含全形／半形括號兩種文字形式 |
| 法學知識與英文（含原住民族行政及法規） | 24 | 原住民族考試三、四等 |
| 合計 | 183 | 183/183 都有來源科目 |

`export_site.py` 現在會把原始 `subject` 與正規化 `subject_id` 寫入網站索引。原始名稱保留，不因正規化而丟失來源差異。

## 2. 官方大綱架構

分類資料位於 `site/data/taxonomy.json`。主要組成如下：

### 2.1 中華民國憲法

依考選部公布的憲法命題大綱，建立憲法基本原理、憲法本文各章、增修條文、大法官解釋及相關法律等節點。官方大綱來源：
- [考選部命題大綱總覽](https://wwwc.moex.gov.tw/main/content/wfrmcontentlink4.aspx?inc_url=1&menu_id=154&sub_menu_id=611)
- [考選部普通考試命題大綱彙編：中華民國憲法](https://wwwc.moex.gov.tw/Main/Exam/..%5C..%5Cmain/content/wHandMenuFile.ashx?file_id=5223#page=82)

考選部於民國 115 年 9 月 17 日公告修正「中華民國憲法」命題大綱。現行架構供網站建立分類導覽；歷年題目實際適用版本仍需依各年度公告判斷。

### 2.2 法學緒論

依考選部法學緒論大綱建立十個主題：法的概念與淵源、法律繼受、法律效力、法律適用、公法、民法、刑法、財經法、勞動與社會法、性別相關法律。
- [考選部高普考命題大綱彙編：法學緒論](https://wwwc.moex.gov.tw/Main/Exam/..%5C..%5Cmain/content/wHandMenuFile.ashx?file_id=5221#page=146)

大綱內容是命題範圍例示，不代表每題只能對應單一節點；綜合題可多標籤或暫不分類。

### 2.3 原住民族行政及法規

依考選部「原住民族行政與法規概要（同：原住民族行政及法規）」大綱，建立四個主題：原住民族行政、原住民族法規、原住民族權利、原住民族重要施政。
- [考選部普通考試命題大綱彙編：原住民族行政與法規概要](https://wwwc.moex.gov.tw/Main/Exam/..%5C..%5Cmain/content/wHandMenuFile.ashx?file_id=5223#page=85)

### 2.4 英文

考選部 FAQ 針對初等考試說明英文尚未建置命題大綱；本題庫的英文子科目前未找到可直接適用的官方大綱，因此本專案不自創「官方英文考點」。
- [考選部常見問答：國文、英文考試範圍](https://wwwc.moex.gov.tw/main/Questions/wfrmQuestions.aspx?menu_id=72&questions_id=459)

## 3. 分類狀態與治理

每題預留欄位：
- `topic_ids`：可為空陣列；一題可以對應多個知識點。
- `topic_status`：`unclassified`、`draft`、`verified`。
- `difficulty`：初始為 `unknown`，不以直覺或答對率推斷題目難度。
- `scoring_status`：只有一般單一正解題可進入一般計分分析；特殊給分題維持瀏覽用途。

分析規則：
1. 只有 `topic_status=verified` 的標籤可以進入知識點統計。
2. `draft` 僅供人工檢查，不影響弱點分析、複習排程或推薦。
3. `unclassified` 不等於沒有考點，只代表尚未完成可靠標註。
4. 不從題幹關鍵字直接自動產生 verified 標籤。
5. 跨年度命題大綱有修訂時，須保留來源版本與適用年度；不能把最新大綱視為所有舊年度的唯一依據。
6. 大綱明示範圍為例示，實際試題可能為綜合性命題；可多標籤或留白，不強迫分類。

## 4. 逐題人工核對工作流程

已新增 `scripts/build_topic_review_queue.py`，在專案根目錄執行：

```powershell
python scripts/build_topic_review_queue.py
```

預設產生 `work/output/topic_review_queue.csv`，欄位包含題號、試卷、科目、目前 topic_ids、分類狀態、難度及審查備註。它會：
- 只列一般可計分題。
- 對舊題庫缺少 metadata 的題目，安全預設為 `unclassified`、`unknown`。
- 不分析題幹、不猜知識點、不自動把任何題目設為 verified。
- 若索引中的試卷 JSON 缺漏，直接報錯，不輸出看似完整的清單。

人工審核時，應對照該年度適用的官方命題大綱及題目本身；確認後才填入 topic IDs 並將狀態設為 `verified`。如無法明確歸類，維持 `unclassified`。

## 5. 驗收與限制

- 183 份試卷均已在網站索引補上來源科目與正規化科目 ID：一般法學知識與英文 159 份、含原住民族行政及法規 24 份。
- exporter 新輸出的題目預設 `topic_ids=[]`、`topic_status=unclassified`、`difficulty=unknown`。
- 網站統計頁顯示官方大綱分類架構，並明確提示逐題分類尚未開始。
- taxonomy 檔案載入失敗時，不阻斷題庫索引與一般練習。
- 自動化驗收：PR #2 最新 CI run 50007002760 成功；Node 20 測試 36 項、Python 測試 32 項（含 importer 與 reconciliation 回歸測試）。
- 目前尚未完成 9,142 題逐題人工標註；因此知識點弱點分析仍不會顯示推測結果。
- 本階段不新增帳號、雲端同步、AI API、付款或訂閱。

## 6. 標註匯入與稽核 sidecar

新增 `scripts/import_topic_annotations.py`，將人工填寫的 CSV 轉成獨立 JSONL sidecar；不會直接改寫正式題庫，也不會自動把標籤套用到網站。

待審清單新增 `reviewer`、`reviewed_at`、`source_version` 欄位。填寫後可執行：

```powershell
python scripts/import_topic_annotations.py --annotations work/output/topic_annotations_filled.csv
```

預設讀取 `work/output/topic_review_queue.csv` 與 `site/data/taxonomy.json`，輸出 `work/output/topic_annotations.jsonl`。匯入器採全有或全無驗證：只要有一列錯誤就停止，不產生部分成功檔案；完成驗證後先寫入同目錄暫存檔，再以原子替換更新 sidecar，避免中斷時留下半份輸出。

驗證規則：
- 題號必須存在於本次待審清單，且標註檔與待審清單均不得有重複題號；待審清單必要欄位不可缺漏。
- topic ID 必須存在於 taxonomy，並適用該題的 subject；共用憲法節點依 taxonomy 的 component reuse 設定跨科目共用，不會把法學緒論節點錯誤套到原住民族科目。
- `topic_status` 僅允許 `unclassified`、`draft`、`verified`；`difficulty` 僅允許 `unknown`、`easy`、`medium`、`hard`。
- `unclassified` 不可帶 topic IDs；`verified` 至少要有一個 topic ID，且必填 reviewer、含明確時區 offset 的 ISO 8601 reviewed_at 與 source_version。
- 沒有資料列的空白標註 CSV 會被拒絕，不會產生空 sidecar；缺少 question_id 標頭也會拒絕。
- draft 可供後續人工檢查，但不會進入分析；匯入器不會替人工補上審查者或來源版本。

JSONL sidecar 每列保留 question_id、paper_id、subject_id、topic_ids、狀態、難度、審查者、審查時間、來源版本與備註。只有後續經過明確整合及測試，且狀態為 verified 的標籤才可進入知識點分析。現階段仍未宣稱任何實際題目已完成逐題核對。

## 7. 科目分批審核

題目量大時，不需要一次處理整份待審 CSV。新增 `scripts/split_topic_review_batches.py`，依 `subject_id` 分組、以 `question_id` 穩定排序，再切成預設每批 100 題的 CSV：

```powershell
python scripts/split_topic_review_batches.py
```

預設輸出至 `work/output/topic_review_batches/<subject_id>/batch_001.csv` 等路徑。可用 `--batch-size 50` 調整每批大小，或用 `--input`、`--output-dir` 指定檔案位置。分批器會拒絕重複題號、缺少必要欄位或空白題號／科目，不會遺失原 CSV 的欄位。

建議流程：先產生完整待審清單，再按科目分批；逐批由人工核對官方大綱與題目內容；填寫 reviewer、reviewed_at、source_version；最後使用匯入器驗證並輸出 sidecar。批次檔只是工作分配單，不代表已完成分類，也不會自動把任何題目標成 verified。

## 8. 匯入器與審核批次工具的現況

目前工具鏈：
- build_topic_review_queue.py 產生待審清單，僅列一般計分題，未分類題預設 unclassified。
- split_topic_review_batches.py 依科目分組、題號穩定排序，預設每批 100 題；拒絕重複題號及必要欄位缺漏。
- import_topic_annotations.py 驗證人工標註 CSV，成功時以原子替換輸出 JSONL sidecar，不直接改寫正式題庫。
- reconcile_topic_annotations.py 對照題庫現況，輸出候選標註、衝突與已一致清單，不修改正式題庫。

已完成的 importer 邊界防護：
1. verified 的 reviewed_at 必須是含時區 offset 的 ISO 8601 日期時間，拒絕 naive datetime 與只有日期的字串。
2. 空白標註檔、缺少 question_id 標頭的檔案會明確拒絕。
3. 待審清單缺少必要欄位、空白題號或重複 question_id 時會在建立索引前拒絕，不會被 dict 覆蓋。
4. sidecar 先寫入同目錄暫存檔、flush/fsync 後以 os.replace 原子替換；驗證失敗不會進入輸出階段。
5. reconcile_topic_annotations.py 已實作獨立 candidates／conflicts／unchanged sidecar；任何既有非預設 metadata 不會被自動覆寫，尤其保留既有 verified 標籤。

上述程式防護已加入回歸測試；PR #2 最新 CI run 50007002760 已成功，包含 Node 36 項測試、Python 語法編譯及五組 Python 測試腳本。逐題人工標註尚未開始，PR #2 仍未合併、未部署。


## 9. 標註 reconciliation 與衝突保護

新增 `scripts/reconcile_topic_annotations.py`，供 CSV 匯入器產生 JSONL sidecar 後使用：

```powershell
python scripts/reconcile_topic_annotations.py --annotations work/output/topic_annotations.jsonl --output-dir work/output/topic_reconciliation
```

它會先核對題號、paper_id、subject_id、網站索引及正式題庫 JSON；並再次確認題目存在且屬於一般單一正解計分題。特殊給分／瀏覽題不允許進入知識點標註。

比對策略：
- 正式題庫仍是預設狀態（空 topic_ids、unclassified、unknown）時，將已驗證的人工標註列入 candidates.jsonl。
- 若正式題庫已有相同 metadata，列入 unchanged.jsonl。
- 若正式題庫已有任何非預設 metadata，且與候選標註不同，列入 conflicts.jsonl；不論現有狀態是 draft 或 verified，都不自動覆蓋。衝突報告保留現有值與候選值，標示需要人工審查。
- 特別是既有 verified 標籤，絕不因新 sidecar 而自動降級或改寫。

輸出目錄包含：
- candidates.jsonl：可供後續人工確認／整合的候選標註。
- conflicts.jsonl：需要人工判斷的衝突及雙方資料。
- unchanged.jsonl：正式題庫與候選 metadata 已一致的紀錄。
- summary.json：三類筆數及 official_question_bank_modified=false。

安全措施：
- 正式題庫 JSON 僅讀取，程式不會寫入或改名。
- 輸出先在同一父目錄的暫存目錄完整建立，再以目錄原子重新命名。
- 若指定 output-dir 已存在，直接拒絕執行，避免覆蓋先前報告；請另指定新的輸出目錄。
- 目前尚未有逐題人工標註資料，因此工具已由測試驗證，但尚未對實際人工標註批次執行。

最新自動化驗收：PR #2 CI run 50007002760 通過，Node 36 項、Python 32 項，且 reconciliation script 語法編譯成功。PR #2 仍為 draft、未合併、未部署。
