import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taxonomy_metadata import subject_id_for, question_taxonomy_defaults


class TaxonomyMetadataTests(unittest.TestCase):
    def test_normalizes_fullwidth_and_halfwidth_subject_names(self):
        self.assertEqual(
            subject_id_for("法學知識與英文（包括中華民國憲法、法學緒論、英文）"),
            "law_knowledge_english",
        )
        self.assertEqual(
            subject_id_for("法學知識與英文(包括中華民國憲法、法學緒論、英文)"),
            "law_knowledge_english",
        )
        self.assertEqual(
            subject_id_for("法學知識與英文(包括中華民國憲法、原住民族行政及法規、英文)"),
            "law_knowledge_english_indigenous",
        )

    def test_unknown_subject_is_not_guessed(self):
        self.assertEqual(subject_id_for("未知科目"), "unmapped")
        self.assertEqual(subject_id_for(None), "unmapped")

    def test_only_single_answer_questions_are_scored(self):
        self.assertEqual(
            question_taxonomy_defaults(["A"])["scoring_status"], "scored"
        )
        self.assertEqual(
            question_taxonomy_defaults(["A", "B"])["scoring_status"],
            "special_credit_browse_only",
        )
        self.assertEqual(
            question_taxonomy_defaults(["ALL"])["scoring_status"],
            "special_credit_browse_only",
        )

    def test_all_questions_start_unclassified(self):
        defaults = question_taxonomy_defaults(["C"])
        self.assertEqual(defaults["topic_ids"], [])
        self.assertEqual(defaults["topic_status"], "unclassified")
        self.assertEqual(defaults["difficulty"], "unknown")


if __name__ == "__main__":
    unittest.main()
