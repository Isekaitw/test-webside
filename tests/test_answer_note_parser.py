"""Integration tests for official correction-note token parsing."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from exam_pipeline import parse_accepted_answer_notes

FIXTURE = Path(__file__).parent / "fixtures" / "multi_answer_patterns.json"


class OfficialNoteParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]

    def test_production_note_parser_preserves_all_33_pattern_sets(self):
        for case in self.cases:
            with self.subTest(paper=case["paper"], question=case["question"]):
                parsed = parse_accepted_answer_notes(case["raw_note"])
                self.assertEqual(parsed.get(case["question"]), case["accepted_patterns"])

    def test_fullwidth_letters_and_combination_tokens_are_preserved(self):
        parsed = parse_accepted_answer_notes("備註：第18題答Ａ或Ｂ或Ｃ或AB或AC或BC或ABC者均給分。")
        self.assertEqual(parsed[18], ["A", "B", "C", "AB", "AC", "BC", "ABC"])

    def test_all_answers_accepted_remains_all_sentinel(self):
        parsed = parse_accepted_answer_notes("備註：第25題一律給分。")
        self.assertEqual(parsed[25], ["ALL"])

    def test_multiple_questions_in_one_note_are_separated(self):
        parsed = parse_accepted_answer_notes("備註：第17題答Ａ或Ｄ或AD者均給分，第20題答Ａ或Ｃ者均給分。")
        self.assertEqual(parsed[17], ["A", "D", "AD"])
        self.assertEqual(parsed[20], ["A", "C"])


if __name__ == "__main__":
    unittest.main()
