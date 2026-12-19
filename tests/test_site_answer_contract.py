import json
import unittest
from pathlib import Path

from site_answer_contract import build_site_answer_fields, special_credit_category

ROOT = Path(__file__).resolve().parents[1]


class SiteAnswerContractTests(unittest.TestCase):
    def test_all_33_official_patterns_export_single_answers_and_full_modes(self):
        fixture = json.loads((ROOT / "tests/fixtures/multi_answer_patterns.json").read_text(encoding="utf-8"))
        for case in fixture["cases"]:
            q = {"options": ["A", "B", "C", "D"], "accepted_patterns": case["accepted_patterns"]}
            singles, patterns, issue = build_site_answer_fields(q)
            self.assertIsNone(issue, case["paper"])
            self.assertEqual(patterns, case["accepted_patterns"], case["paper"])
            self.assertEqual(singles, [p for p in case["accepted_patterns"] if len(p) == 1], case["paper"])

    def test_special_credit_categories_are_separate(self):
        self.assertEqual(special_credit_category(["A", "D"]), "multiple_accepted_answers")
        self.assertEqual(special_credit_category(["A", "D", "AD"]), "multiple_accepted_answers")
        self.assertEqual(special_credit_category(["ALL"]), "all_answers_accepted")
        self.assertIsNone(special_credit_category(["C"]))

    def test_all_accepted_questions_remain_excluded(self):
        singles, patterns, issue = build_site_answer_fields({
            "options": ["a", "b", "c", "d"],
            "accepted_patterns": ["ALL"],
        })
        self.assertEqual(singles, [])
        self.assertEqual(patterns, ["ALL"])
        self.assertEqual(issue, "all_answers_accepted")

    def test_unverified_multi_select_answers_remain_excluded(self):
        singles, patterns, issue = build_site_answer_fields({
            "options": ["a", "b", "c", "d"],
            "answer": "AD",
            "accepted_answers": [],
            "flags": ["SOFT:multi_select_unverified"],
        })
        self.assertEqual(issue, "multi_select_unverified")

    def test_rejects_invalid_or_out_of_range_patterns(self):
        for pattern in ("DA", "AA", "AE", "ABCDE"):
            _, _, issue = build_site_answer_fields({
                "options": ["a", "b", "c", "d"],
                "accepted_patterns": [pattern],
            })
            self.assertIsNotNone(issue, pattern)

    def test_legacy_single_answer_fallback(self):
        singles, patterns, issue = build_site_answer_fields({
            "options": ["a", "b", "c", "d"],
            "answer": "C",
        })
        self.assertEqual(singles, ["C"])
        self.assertEqual(patterns, ["C"])
        self.assertIsNone(issue)


if __name__ == "__main__":
    unittest.main()
