# Parser v0.4

## Version contract

`PARSER_VERSION = "0.4.0"` is the combined parser version for the exam-bank integration branch.

- Question/stem extraction retains the v0.2 `parse_exam()` implementation unchanged. The v0.2 and v0.3.1 `parse_exam()` function bodies were compared during implementation and are byte-for-byte identical.
- Answer-note extraction uses the v0.3.1 token-preserving implementation. Multi-answer tokens such as `AD` and `ABC` remain intact instead of being flattened into individual letters.
- `ALL` remains distinct from a multiple-answer pattern and represents an official all-answers-accepted / full-credit disposition.
- Official correction/disposition text is retained in `official_correction_reason` for the special-credit archive.
- Complete source scope is preserved: `--subject all`, per-year processing, and one stable key per exact official question/answer URL pair.
- Special-credit questions continue to use the existing browse-only archive contract and must not enter ordinary scored practice.

## Source PDF retention

Raw PDFs are source material, not parser output. v0.4 keeps them separate from JSON and cache data.

- Local originals live in `work/pdf/`; `work/manifest.csv` records source URLs, filenames, download status, byte counts, and SHA-256.
- The v0.4 rebuild workflow creates one verified archive per ROC year and uploads it as a persistent asset to the repository's GitHub Release `source-pdf-archive-v1`.
- Each archive contains the original PDFs, a year-specific manifest, and a metadata file with per-file SHA-256 hashes.
- `scripts/restore_source_pdfs.py --year 115` restores one year's originals; `--year all` restores all 101–115 archives. Restored files are hash-verified before use.
- Release assets are attached to this project but are not ordinary Git-tracked files. This avoids adding tens of thousands of binary PDFs to every Git clone and every commit.
- The rebuild workflow first restores existing archives. It downloads only missing PDFs, then re-archives verified originals. A later parser-only rebuild can therefore reuse the saved PDFs.

## Important limits

The official CSV contains 15,919 question/answer pairs. One pair (115080 / class 383 / subject 0401) is explicitly recorded as a temporary exclusion in source_exclusions.json, following the project decision to skip it because the question PDF endpoint failed and the answer PDF has not been independently confirmed. The active v0.4 processing scope is therefore 15,918 pairs. The repository currently contains 376 tracked PDFs (188 question/answer pairs), leaving 15,730 active pairs without archived originals. The historical annual Actions artifacts retained parsed JSON and manifests but did not preserve the full raw-PDF set. Therefore the first complete v0.4 rebuild must download the missing originals. Existing tracked PDFs can be reused. Once the first archive run succeeds, future rebuilds can restore the originals from the project release rather than re-download them.

The release archive workflow is defined on branch `parser-v0.4` but has not been run yet. No large archive has been uploaded and no full-bank reparse has been started.


## 2026-12-30 首次 v0.4 workflow 執行紀錄

- Workflow 已合併至 `main`（PR #5；merge commit `19cbd7d05527316a71028fbea4d6e63f761f7d6b`），狀態 active，支援手動選擇 `all` 或單一民國年度。
- 首次可查到的手動執行：run `52648079341`，結果 failure；[執行紀錄](https://github.com/Isekaitw/test-webside/actions/runs/52648079341)。
- 前置環境安裝、archive restore 檢查及 parser version check 成功；parser 版本確認為 `0.4.0`。
- Release 尚無 101–115 年來源 PDF archive，還原數量為 0，符合首次封存前狀態。
- 失敗點為官方來源清單更新：`scripts/refresh_official_source.py` 執行時 runner 發生 `OSError: [Errno 101] Network is unreachable`。
- 因此年度下載／解析、PDF 封存及網站資料合併均未啟動；目前沒有 v0.4 新解析資料，也沒有建立 `source-pdf-archive-v1` 年度資產。
- 此問題屬於 workflow runner 到官方來源的網路連線／來源刷新階段，不能據此判定 parser 本身失敗。
- 公開 run 摘要沒有顯示手動輸入參數，故不記錄本次選擇的年度，避免推測。
- 後續需先處理來源清單更新的連線與重試／復原策略，再重跑單年度驗證。

### 2026-12-30 後續修正：單年度執行不再依賴即時來源連線

- 已合併 PR #6： [Allow single-year v0.4 rebuilds to use committed official inventory](https://github.com/Isekaitw/test-webside/pull/6)。
- Merge commit：`c4f331c977f0877fa9274ead2148abe7b5448736`。
- 單年度執行（例如 101 年）改用 `parser-v0.4` 分支中已提交的 `ExamQandA_Csv.csv`，並先驗證必要欄位及 101–115 年範圍。
- 完整重建（`all`）仍會即時向考選部更新官方來源清單；不降低全量重建的來源新鮮度要求。
- 這項修正只排除單年度測試對即時來源連線的依賴，不代表 PDF 下載端點一定可連線；真正下載仍需在年度 job 中驗證。
- PR #6 合併後尚未重新執行 workflow；目前仍沒有 101 年下載／解析結果。下一步需重新從 Actions 手動選擇 101 年啟動。
