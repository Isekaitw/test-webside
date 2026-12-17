# 09 新對話的 AI 必須知道的事

返回 [PROJECT_INDEX](PROJECT_INDEX.md)｜相關：[07 已知問題](07_known_issues.md)、[08 進度](08_status_and_todo.md)

## 1. 專案背景

這是既有的台灣國家考試測驗題練習站專案。使用者不寫程式，主要透過繁體中文與 Windows PowerShell 操作。回答要直接、清楚區分已驗證與未驗證，不要要求使用者重複執行已成功的工作。

## 2. 最新 GitHub 狀態（2026-12-17）

- main 題庫：183 份試卷、9,150 題解析、9,142 題一般網站題、8 題全選項給分題排除；民國 101–115 年。
- 品質：OK 8,777、CAUTION 338、REVIEW 題目 35，另 1 筆試卷層級警示。
- 人工修正 41 筆均對應題庫，官方 PDF 核對 37/41；102140_0220#44～47 維持 CANNOT_VERIFY。
- PR #1 feature/parser-v03-multiselect：特殊給分題瀏覽專區，41 題，預覽成功；draft、未合併、未部署。
- PR #2 feature/exam-v2-storage：exam_v2 遷移、attempt/session、事件式統計、曲線、錯題本、規則推薦、taxonomy 與人工標註工具；draft、未合併、未部署。
- PR #1 與 PR #2 是不同分支；不得把其中一個分支的功能描述為另一個分支或 main 已有。
- PR #2 CI 曾通過 Node 32 項及 Python 16 項測試；後續只有文件更新，未另跑 CI。

## 3. 必須遵守的產品與工程邊界

1. 網站本身不呼叫 AI API。AI 詳解與選項分析仍是未來規劃，且使用者希望把付費 AI 成本留到最後；不得自行花費或建立付費依賴。
2. 目前不實作帳號、雲端同步、金流、付款、訂閱或公開部署，除非使用者明確要求。
3. 不合併 PR #1 或 PR #2，除非使用者明確要求。
4. 不刪除 PDF、manifest、cache、原始 exam_v1 或 exam_v1_backup。
5. main 仍是 exam_v1 基準；exam_v2 只在 PR #2 分支。遷移需先備份原始 v1，不能把舊累計值拆成虛構 attempts 或日期。
6. 事件統計以 legacy baseline + 新 attempts 計算；進步曲線只呈現開始記錄事件後的期間。
7. taxonomy 逐題人工標註尚未開始。只有 topic_status=verified 可進知識點分析；不可從題幹關鍵字或 AI 推測後標 verified。
8. annotation importer 目前輸出獨立 JSONL sidecar，不直接改寫題庫；尚待檢查時區、空白輸入、重複 queue ID、原子輸出及 reconciliation。
9. 特殊給分題瀏覽專區屬 PR #1；PR #2 的一般計分保護會排除多答案給分題。特殊題不得混入一般計分、SRS 或弱點分析。
10. 4 題 102140_0220#44～47 仍為 CANNOT_VERIFY，不猜測或以 cache／第三方資料代替官方 PDF。

## 4. 合作方式

- 使用繁體中文，先講結論；使用者偏好端到端處理，不要每個普通步驟都要求批准。
- 只有真正需要產品方向決策，或涉及付款、刪除、公開部署、合併 PR 等高影響動作時才詢問。
- 使用者不會寫程式；若必須讓使用者執行命令，提供完整可貼上的 Windows PowerShell 指令及預期結果。
- 不要求使用者逐階段下載預覽 artifact；曾表示手機操作不方便。
- 發現前後文件或程式不一致時，直接指出舊說法及修正依據，不要掩飾。
- 將 main、PR 分支、CI、預覽與正式部署分開描述。

## 5. 題庫與法律注意

- 範圍只涵蓋目前來源 CSV 中「法學知識與英文／測驗題」的 183 份試卷，不是所有國考或所有科目。
- OK 只表示沒有觸發 parser 旗標，不代表逐字正確。
- 官方更正答案可接受模式須保留完整 token；33 題已用 27 份實際官方答案 PDF 端到端測試。
- 著作權法第 9 條第 1 項第 5 款僅排除依法令舉行之考試試題及備用試題；不可擴張到 PDF 其他文字、解析、第三方素材或所有政府網站內容。考試法源及素材權利需逐項確認。
- 外部價格、服務額度、條款與法規需重新查證並標明日期。

## 6. 建議新對話閱讀順序

先讀 PROJECT_INDEX.md、08_status_and_todo.md、07_known_issues.md；接著依工作讀 03/04/05 或 17/18/19。歷史文件的舊日期快照不能覆蓋最新狀態。

## 7. 最新待辦

1. 稽核 annotation importer 的 timezone、空白檔、重複 queue ID 與 atomic output。
2. 設計 reconciliation／衝突報告 sidecar，保護既有 verified 記錄。
3. 完成可行的瀏覽器整合驗收；保持 PR draft。
4. 逐題知識點標註尚未開始；不輸出正式知識點弱點排名。