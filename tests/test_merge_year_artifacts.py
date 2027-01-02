import csv
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import merge_year_artifacts


class MergeYearArtifactDedupTests(unittest.TestCase):
    def test_same_pdf_pair_across_years_merges_to_one_paper_and_keeps_sources(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            artifacts = root / "artifacts"
            artifacts.mkdir()
            csv_rows = [
                {"考試年度": "114", "考試代碼": "114080", "類科代碼": "301",
                 "考試名稱": "考試甲", "等級分類": "普通考試", "科目全名": "法學知識與英文",
                 "試題型態": "測驗題", "節次": "0401",
                 "試題網址": "https://example.test/q?code=114080&c=301&s=0401&t=Q",
                 "測驗式試題答案網址": "https://example.test/a?code=114080&c=301&s=0401&t=S"},
                {"考試年度": "115", "考試代碼": "115080", "類科代碼": "302",
                 "考試名稱": "考試乙", "等級分類": "普通考試", "科目全名": "法學知識與英文",
                 "試題型態": "測驗題", "節次": "0401",
                 "試題網址": "https://example.test/q?code=115080&c=302&s=0401&t=Q",
                 "測驗式試題答案網址": "https://example.test/a?code=115080&c=302&s=0401&t=S"},
            ]
            with (root / "ExamQandA_Csv.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0]))
                writer.writeheader()
                writer.writerows(csv_rows)

            qhash, ahash = "q" * 64, "a" * 64
            for year in range(101, 116):
                year_dir = artifacts / f"year-{year}"
                output = year_dir / "output"
                papers = output / "papers"
                papers.mkdir(parents=True)
                with (year_dir / "manifest.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=merge_year_artifacts.MANIFEST_FIELDS)
                    writer.writeheader()
                    if year in (114, 115):
                        row = csv_rows[0 if year == 114 else 1]
                        writer.writerow({"url": row["試題網址"], "file": "sha256/" + qhash + ".pdf",
                                         "sha256": qhash, "bytes": "100", "downloaded_at": "", "status": "ok"})
                        writer.writerow({"url": row["測驗式試題答案網址"], "file": "sha256/" + ahash + ".pdf",
                                         "sha256": ahash, "bytes": "100", "downloaded_at": "", "status": "ok"})
                with (output / "review_list.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=merge_year_artifacts.REVIEW_FIELDS)
                    writer.writeheader()
                    if year in (114, 115):
                        row = csv_rows[0 if year == 114 else 1]
                        key = f"paper-{year}"
                        writer.writerow({
                            "paper": key, "question": "1", "severity": "REVIEW",
                            "flags": "HARD:test", "stem_preview": "stem",
                            "options_preview": "A | B", "answer": "A",
                            "exam": row["考試名稱"], "level": row["等級分類"],
                            "year": str(year), "question_pdf_url": row["試題網址"],
                            "answer_pdf_url": row["測驗式試題答案網址"],
                        })
                (output / "summary.txt").write_text("試卷數：1\n題目數：1\n", encoding="utf-8")
                if year in (114, 115):
                    row = csv_rows[0 if year == 114 else 1]
                    key = f"paper-{year}"
                    paper = {
                        "meta": {
                            "key": key, "exam": row["考試名稱"], "level": row["等級分類"],
                            "year": str(year), "subject": row["科目全名"],
                            "question_url": row["試題網址"],
                            "answer_url": row["測驗式試題答案網址"],
                            "question_sha256": qhash, "answer_sha256": ahash,
                            "sources": [{
                                "source_key": key, "question_url": row["試題網址"],
                                "answer_url": row["測驗式試題答案網址"],
                                "year": str(year), "subject": row["科目全名"],
                                "class_code": row["類科代碼"], "class_name": row["類科代碼"],
                            }],
                        },
                        "expected_count": 1, "parser_version": merge_year_artifacts.PARSER_VERSION,
                        "paper_flags": [],
                        "questions": [{"n": 1, "stem": "same", "options": ["A", "B"],
                                       "answer": "A", "flags": ["HARD:test"]}],
                    }
                    (papers / f"{key}.json").write_text(json.dumps(paper), encoding="utf-8")

            old_cwd = os.getcwd()
            try:
                os.chdir(root)
                with patch.object(merge_year_artifacts, "ARTIFACTS", str(artifacts)), \
                     patch.object(merge_year_artifacts, "WORK", str(root / "work")):
                    merge_year_artifacts.main()
            finally:
                os.chdir(old_cwd)

            output_papers = list((root / "work" / "output" / "papers").glob("*.json"))
            self.assertEqual(len(output_papers), 1)
            merged = json.loads(output_papers[0].read_text(encoding="utf-8"))
            self.assertEqual({item["year"] for item in merged["meta"]["sources"]}, {"114", "115"})
            self.assertEqual(len(merged["questions"]), 1)
            summary = (root / "work" / "output" / "summary.txt").read_text(encoding="utf-8")
            self.assertIn("試卷數：1", summary)
            self.assertIn("來源試卷配對數：2", summary)
            self.assertIn("重複來源配對數：1", summary)
            self.assertIn(f"解析程式版本：{merge_year_artifacts.PARSER_VERSION}", summary)
            with (root / "work" / "output" / "review_list.csv").open(encoding="utf-8-sig", newline="") as handle:
                review_rows = list(csv.DictReader(handle))
            self.assertEqual(len(review_rows), 1)
            self.assertEqual(review_rows[0]["paper"], merged["meta"]["key"])

    def test_parser_version_validation_rejects_old_or_mixed_artifacts(self):
        with self.assertRaises(ValueError):
            merge_year_artifacts.validated_parser_version([
                {"parser_version": "0.4.0"}
            ])
        with self.assertRaises(ValueError):
            merge_year_artifacts.validated_parser_version([
                {"parser_version": merge_year_artifacts.PARSER_VERSION},
                {"parser_version": "0.4.0"},
            ])


if __name__ == "__main__":
    unittest.main()
