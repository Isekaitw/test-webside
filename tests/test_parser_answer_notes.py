"""Regression tests using the actual official MOEX answer PDFs."""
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
        cls.parsed_papers = {}
        cls.correction_reasons = {}
        for case in cls.cases:
            pdf_path = case["answer_pdf"]
            if pdf_path not in cls.parsed_papers:
                # Exercise the same pdfplumber extraction path used by the production parser.
                _, accepted, _ = PARSER.parse_answers(str(ROOT / pdf_path))
                cls.parsed_papers[pdf_path] = accepted
                cls.correction_reasons[pdf_path] = PARSER.parse_official_correction_reasons(
                    str(ROOT / pdf_path)
                )

    def test_all_33_patterns_from_actual_official_pdfs(self):
        for case in self.cases:
            accepted = self.parsed_papers[case["answer_pdf"]]
            self.assertEqual(
                accepted.get(case["question"]),
                case["accepted_patterns"],
                msg=f'{case["paper"]}#{case["question"]}: {case["answer_pdf"]}',
            )


    def test_all_33_official_multi_answer_notes_are_preserved_for_display(self):
        for case in self.cases:
            reasons = self.correction_reasons[case["answer_pdf"]]
            self.assertTrue(
                reasons.get(case["question"]),
                msg=f'No official correction reason for {case["paper"]}#{case["question"]}',
            )

    def test_build_paper_carries_full_patterns_into_question_records(self):
        examples = [
            (
                "work/pdf/102170_507_0106_Q.pdf",
                "work/pdf/102170_507_0106_M.pdf",
                25,
                ["A", "D", "AD"],
            ),
            (
                "work/pdf/114120_201_0204_Q.pdf",
                "work/pdf/114120_201_0204_M.pdf",
                18,
                ["A", "B", "C", "AB", "AC", "BC", "ABC"],
            ),
            (
                "work/pdf/108130_201_0223_Q.pdf",
                "work/pdf/108130_201_0223_M.pdf",
                25,
                ["ALL"],
            ),
        ]
        for question_pdf, answer_pdf, number, expected in examples:
            paper = PARSER.build_paper(
                str(ROOT / question_pdf),
                str(ROOT / answer_pdf),
                {"key": question_pdf},
            )
            question = next(q for q in paper["questions"] if q["n"] == number)
            self.assertEqual(question.get("accepted_patterns"), expected, question_pdf)
            if expected != ["ALL"]:
                self.assertEqual(
                    question.get("accepted_answers"),
                    expected,
                    question_pdf,
                )

    def test_extract_official_correction_reasons_keeps_original_reason_text(self):
        text = "備註：第25題答Ａ或Ｄ或AD者均給分，第26題一律給分。"
        reasons = PARSER.extract_official_correction_reasons(text)
        self.assertEqual(reasons[25], "第25題答A或D或AD者均給分")
        self.assertEqual(reasons[26], "第26題一律給分")
        self.assertEqual(PARSER.extract_official_correction_reasons("備註：第27題答Ｂ或Ｃ者均給分。").get(27), "第27題答B或C者均給分")

    def test_transcribed_note_lines_match_expected_patterns(self):
        for case in self.cases:
            parsed = PARSER.parse_accepted_answer_notes(case["raw_note"])
            self.assertEqual(
                parsed.get(case["question"]),
                case["accepted_patterns"],
                msg=f'{case["paper"]}#{case["question"]}: {case["raw_note"]}',
            )

    def test_multi_question_note_line_parses_each_clause(self):
        note = (
            "備　　註： 第17題答Ａ或Ｄ或AD者均給分，"
            "第20題答Ａ或Ｃ者均給分。"
        )
        parsed = PARSER.parse_accepted_answer_notes(note)
        self.assertEqual(parsed[17], ["A", "D", "AD"])
        self.assertEqual(parsed[20], ["A", "C"])

    def test_all_answers_accepted_and_multi_answer_can_share_one_note(self):
        note = "備　　註： 第25題一律給分，第33題答Ｂ或Ｃ或BC者均給分。"
        parsed = PARSER.parse_accepted_answer_notes(note)
        self.assertEqual(parsed[25], ["ALL"])
        self.assertEqual(parsed[33], ["B", "C", "BC"])

    def test_full_width_letters_and_three_letter_combinations(self):
        parsed = PARSER.parse_accepted_answer_notes(
            "備　　註： 第18題答Ａ或Ｂ或C或AB或AC或BC或ABC者均給分。"
        )
        self.assertEqual(parsed[18], ["A", "B", "C", "AB", "AC", "BC", "ABC"])

    def test_single_answer_correction_remains_single(self):
        parsed = PARSER.parse_accepted_answer_notes("第12題答Ｄ者均給分")
        self.assertEqual(parsed[12], ["D"])

    def test_does_not_invent_combination_tokens(self):
        parsed = PARSER.parse_accepted_answer_notes("第13題答B或D者均給分")
        self.assertEqual(parsed[13], ["B", "D"])
        self.assertNotIn("BD", parsed[13])


if __name__ == "__main__":
    unittest.main()
