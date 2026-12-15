"""Contract tests for exact multi-answer grading; no production parser/UI changes."""
import json
import re
import unittest
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "multi_answer_patterns.json"


def normalize_selection(value):
    """Normalize a selected answer string to unique A-E letters in canonical order."""
    if not isinstance(value, str) or not value:
        return None
    letters = value.upper()
    if not re.fullmatch(r"[A-E]+", letters):
        return None
    return "".join(letter for letter in "ABCDE" if letter in letters)


def is_correct(selection, accepted_patterns):
    """Exact-match grading contract; no partial-credit/contains-any-letter behavior."""
    normalized = normalize_selection(selection)
    if normalized is None:
        return False
    accepted = {normalize_selection(pattern) for pattern in accepted_patterns}
    return normalized in accepted


class MultiAnswerContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.cases = cls.data["cases"]

    def test_fixture_contains_all_33_audited_questions(self):
        self.assertEqual(len(self.cases), 33)
        self.assertEqual(len({(c["paper"], c["question"]) for c in self.cases}), 33)

    def test_every_pattern_is_valid_and_canonical(self):
        for case in self.cases:
            with self.subTest(question=f'{case["paper"]}#{case["question"]}'):
                patterns = case["accepted_patterns"]
                self.assertTrue(patterns)
                self.assertEqual(len(patterns), len(set(patterns)))
                for pattern in patterns:
                    self.assertEqual(normalize_selection(pattern), pattern)

    def test_all_official_patterns_are_accepted_exactly(self):
        for case in self.cases:
            for pattern in case["accepted_patterns"]:
                with self.subTest(question=f'{case["paper"]}#{case["question"]}', pattern=pattern):
                    self.assertTrue(is_correct(pattern, case["accepted_patterns"]))

    def test_order_is_normalized_and_duplicates_removed(self):
        self.assertEqual(normalize_selection("DA"), "AD")
        self.assertEqual(normalize_selection("AAD"), "AD")
        self.assertTrue(is_correct("DA", ["A", "D", "AD"]))
        self.assertTrue(is_correct("AAD", ["A", "D", "AD"]))

    def test_unlisted_combinations_are_not_partially_accepted(self):
        self.assertFalse(is_correct("AB", ["A", "D", "AD"]))
        self.assertFalse(is_correct("A", ["AB"]))
        self.assertFalse(is_correct("ABC", ["A", "B", "C", "AB", "AC", "BC"]))

    def test_invalid_or_empty_selections_are_rejected(self):
        for selection in ("", "AF", "A1", " A", "A D", None):
            with self.subTest(selection=selection):
                self.assertFalse(is_correct(selection, ["A", "D"]))

    def test_legacy_single_choice_data_remains_single_choice(self):
        legacy_answers = ["B", "D"]
        self.assertTrue(is_correct("B", legacy_answers))
        self.assertTrue(is_correct("D", legacy_answers))
        self.assertFalse(is_correct("BD", legacy_answers))

    def test_all_answers_accepted_is_not_a_scored_pattern(self):
        # ALL questions are excluded from the ordinary scored question bank.
        self.assertFalse(is_correct("A", ["ALL"]))
        self.assertFalse(is_correct("ALL", ["ALL"]))


if __name__ == "__main__":
    unittest.main()
