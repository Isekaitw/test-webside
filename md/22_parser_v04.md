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
