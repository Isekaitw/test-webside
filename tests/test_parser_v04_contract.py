import unittest
from unittest.mock import patch

import exam_pipeline


class ParserV04ContractTests(unittest.TestCase):
    def test_parser_version(self):
        self.assertEqual(exam_pipeline.PARSER_VERSION, "0.4.0")


    def test_fifth_option_marker_e190_is_parsed_as_option_e(self):
        line = [{
            "text": "1題幹\ue18c甲選項\ue18d乙選項\ue18e丙選項\ue18f丁選項\ue190戊選項",
            "x0": 50, "x1": 500, "top": 10, "bottom": 20,
        }]
        with patch("exam_pipeline.read_lines", return_value=([(line, True)], "共1題")):
            parsed, _, _ = exam_pipeline.parse_exam("unused.pdf")

        question = parsed[1]
        self.assertEqual(question["options"], ["甲選項", "乙選項", "丙選項", "丁選項", "戊選項"])
        self.assertEqual(question["labels"], ["A", "B", "C", "D", "E"])
        self.assertNotIn("HARD:private_use_chars", question["flags"])
        self.assertNotIn("HARD:text_not_conserved", question["flags"])
        self.assertIn("SOFT:five_options", question["flags"])

    def test_multi_answer_tokens_are_preserved(self):
        parsed = exam_pipeline.parse_accepted_answer_notes(
            "第1題答Ａ或Ｄ或AD者均給分。第2題答ABC者均給分。"
        )
        self.assertEqual(parsed[1], ["A", "D", "AD"])
        self.assertEqual(parsed[2], ["ABC"])

    def test_all_answers_accepted_is_distinct(self):
        parsed = exam_pipeline.parse_accepted_answer_notes("第3題一律給分。")
        self.assertEqual(parsed[3], ["ALL"])

    def test_official_correction_reason_is_retained(self):
        reasons = exam_pipeline.extract_official_correction_reasons("第4題一律給分。")
        self.assertEqual(reasons[4], "第4題一律給分")


if __name__ == "__main__":
    unittest.main()
