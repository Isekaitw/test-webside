import unittest

import exam_pipeline


class ParserV04ContractTests(unittest.TestCase):
    def test_parser_version(self):
        self.assertEqual(exam_pipeline.PARSER_VERSION, "0.4.0")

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
