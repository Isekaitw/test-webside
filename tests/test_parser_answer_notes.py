"""Regression tests for official answer-note parsing, including full-width A-E and intact combinations."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "multi_answer_patterns.json"
SPEC = importlib.util.spec_from_file_location("exam_pipeline", ROOT / "exam_pipeline.py")
PARSER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PARSER)


class ParseAcceptedAnswerNotesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]

    def test_all_33_official_patterns_are_preserved(self):
        # Build text in the same shape as official answer-note sentences.
        notes = []
        expected = {}
        for case in self.cases:
            number = case["question"]
            patterns = case["accepted_patterns"]
            notes.append(f"第{number}題答" + "或".join(patterns) + "者均給分")
            # Different papers may reuse question numbers, so test each note separately below.
        for case in self.cases:
            note = f"第{case['question']}題答" + "或".join(case["accepted_patterns"]) + "者均給分"
            parsed = PARSER.parse_accepted_answer_notes(note)
            self.assertEqual(parsed.get(case["question"]), case["accepted_patterns"],
                             msg=f"{case['paper']}#{case['question']}: {note}")

    def test_full_width_letters_and_combination_tokens(self):
        parsed = PARSER.parse_accepted_answer_notes("第25題答Ａ或Ｄ或AD者均給分")
        self.assertEqual(parsed[25], ["A", "D", "AD"])

    def test_three_letter_combinations_are_not_flattened(self):
        parsed = PARSER.parse_accepted_answer_notes(
            "第18題答A或B或C或AB或AC或BC或ABC者均給分"
        )
        self.assertEqual(parsed[18], ["A", "B", "C", "AB", "AC", "BC", "ABC"])

    def test_all_answers_accepted_remains_all(self):
        parsed = PARSER.parse_accepted_answer_notes("第39題一律給分")
        self.assertEqual(parsed[39], ["ALL"])

    def test_single_answer_correction_remains_single(self):
        parsed = PARSER.parse_accepted_answer_notes("第12題答Ｄ者均給分")
        self.assertEqual(parsed[12], ["D"])

    def test_does_not_invent_combination_tokens(self):
        parsed = PARSER.parse_accepted_answer_notes("第13題答B或D者均給分")
        self.assertEqual(parsed[13], ["B", "D"])
        self.assertNotIn("BD", parsed[13])


if __name__ == "__main__":
    unittest.main()
