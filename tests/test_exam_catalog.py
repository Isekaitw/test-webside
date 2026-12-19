import json
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_exam_catalog import build_catalog, normalize_exam_level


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
        self.assertEqual(len(levels), 10)
        self.assertTrue(
            all(
                group["source_levels"]
                for paper in catalog["papers"]
                for group in paper["groups"]
            )
        )

    def test_high_exam_three_contains_the_expected_selectable_classes(self):
        catalog = build_catalog(ROOT)
        paper = next(item for item in catalog["papers"] if item["k"] == "101090_0401")
        group = next(item for item in paper["groups"] if item["level"] == "高考三級")
        names = {item["name"] for item in group["classes"]}
        self.assertTrue({"一般行政", "教育行政", "財稅行政", "資訊處理"} <= names)


if __name__ == "__main__":
    unittest.main()
