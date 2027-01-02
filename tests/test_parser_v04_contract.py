import unittest
from unittest.mock import patch

import exam_pipeline


class ParserV04ContractTests(unittest.TestCase):
    def test_parser_version(self):
        self.assertEqual(exam_pipeline.PARSER_VERSION, "0.4.2")


    def test_question_number_with_3_point_baseline_offset_stays_on_stem_line(self):
        words = [
            {"text": "1", "x0": 46.08, "x1": 58.08, "top": 217.34, "bottom": 229.34},
            {"text": "題幹", "x0": 72.24, "x1": 100.00, "top": 211.32, "bottom": 229.32},
        ]
        lines = exam_pipeline.cluster_lines(words)
        self.assertEqual(len(lines), 1)
        joined = exam_pipeline.join_line(lines[0])
        self.assertEqual(joined.split(chr(0)), ["1", "題幹"])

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


    def _build_paper(self, stem, subject):
        line = [{
            "text": f"1{stem}\ue18cA\ue18dB\ue18eC\ue18fD",
            "x0": 50, "x1": 500, "top": 10, "bottom": 20,
        }]
        with patch("exam_pipeline.read_lines", return_value=([(line, False)], "共1題")), patch("exam_pipeline.parse_answers", return_value=({1: "A"}, {}, [])), patch("exam_pipeline.parse_official_correction_reasons", return_value={}):
            return exam_pipeline.build_paper(
                "unused-question.pdf", "unused-answer.pdf",
                {"key": "test-paper", "subject": subject, "year": "101"},
            )

    def test_chinese_finance_question_with_english_terms_is_not_flagged(self):
        paper = self._build_paper(
            "蓋布瑞斯（J. K. Galbraith）所稱之「社會平衡點」（social balance point）為：",
            "財政學大意",
        )
        flags = paper["questions"][0]["flags"]
        self.assertNotIn("SOFT:english_blank_unverified", flags)
        self.assertNotIn("SOFT:latin_blank_unverified", flags)

    def test_chinese_technical_question_with_english_terms_is_not_flagged(self):
        paper = self._build_paper(
            "IR（Institutional Repository，機構典藏）是指：",
            "圖書館學大意",
        )
        flags = paper["questions"][0]["flags"]
        self.assertNotIn("SOFT:english_blank_unverified", flags)
        self.assertNotIn("SOFT:latin_blank_unverified", flags)

    def test_english_subject_keeps_latin_blank_review(self):
        paper = self._build_paper(
            "The policeman manifested his disgust with a frown.",
            "英文",
        )
        self.assertIn("SOFT:latin_blank_unverified", paper["questions"][0]["flags"])

    def test_foreign_language_subject_keeps_latin_blank_review(self):
        paper = self._build_paper(
            "Kasut yang baru dibeli oleh Samsudin itu agak longgar.",
            "外國語（馬來語）",
        )
        self.assertIn("SOFT:latin_blank_unverified", paper["questions"][0]["flags"])

if __name__ == "__main__":
    unittest.main()
