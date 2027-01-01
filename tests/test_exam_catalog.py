import csv
import json
import tempfile
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_exam_catalog import build_catalog, normalize_exam_level
from exam_pipeline import paper_key_for_row


class ExamCatalogTests(unittest.TestCase):
    def test_generated_catalog_matches_committed_data_and_covers_every_paper(self):
        generated = build_catalog(ROOT)
        saved = json.loads(
            (ROOT / "site" / "data" / "exam_catalog.json").read_text(encoding="utf-8")
        )
        self.assertEqual(generated, saved)
        paper_index = json.loads(
            (ROOT / "site" / "data" / "index.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(generated["papers"]), len(paper_index))
        self.assertEqual(
            {paper["k"] for paper in generated["papers"]},
            {paper["k"] for paper in paper_index},
        )

    def test_historical_exam_level_labels_are_canonicalized_and_preserved(self):
        self.assertEqual(normalize_exam_level("司法三等三等考試"), "三等考試")
        self.assertEqual(normalize_exam_level("地方政府公務人員考試四等"), "四等考試")
        self.assertEqual(normalize_exam_level("交通事業鐵路人員考試高員三級"), "高員三級")
        self.assertEqual(normalize_exam_level("普通考試"), "普通考試")

        catalog = build_catalog(ROOT)
        levels = {
            group["level"]
            for paper in catalog["papers"]
            for group in paper["groups"]
        }
        self.assertTrue({"三等考試", "四等考試", "高員三級", "普通考試"} <= levels)
        self.assertTrue(
            all(
                group["source_levels"]
                for paper in catalog["papers"]
                for group in paper["groups"]
            )
        )

    def test_multiple_source_aliases_resolve_to_one_content_paper(self):
        rows = [
            {"試題網址": "https://example.test/file?code=115080&c=301&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115080&c=301&s=0401&t=S",
             "考試及等別": "普通考試", "類科代碼": "301", "類科組別": "類科甲"},
            {"試題網址": "https://example.test/file?code=115080&c=302&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115080&c=302&s=0401&t=S",
             "考試及等別": "普通考試", "類科代碼": "302", "類科組別": "類科乙"},
        ]
        source_keys = [paper_key_for_row(row) for row in rows]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "site" / "data").mkdir(parents=True)
            with (root / "ExamQandA_Csv.csv").open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            (root / "site" / "data" / "index.json").write_text(
                json.dumps([{"k": "canonical-content-paper", "source_keys": source_keys}]),
                encoding="utf-8",
            )
            catalog = build_catalog(root)
        self.assertEqual(len(catalog["papers"]), 1)
        classes = catalog["papers"][0]["groups"][0]["classes"]
        self.assertEqual({item["code"] for item in classes}, {"301", "302"})
        self.assertEqual({item["name"] for item in classes}, {"類科甲", "類科乙"})

    def test_high_exam_three_contains_the_expected_selectable_classes(self):
        catalog = build_catalog(ROOT)
        names = {
            item["name"]
            for paper in catalog["papers"]
            for group in paper["groups"]
            if group["level"] == "高考三級"
            for item in group["classes"]
        }
        self.assertTrue({"一般行政", "教育行政", "財稅行政", "資訊處理"} <= names)


if __name__ == "__main__":
    unittest.main()
