import importlib.util
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "topic_queue", "scripts/build_topic_review_queue.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TopicQueueTests(unittest.TestCase):
    def test_builds_blank_rows_for_scored_questions_only(self):
        with tempfile.TemporaryDirectory() as temp:
            paper_dir = Path(temp)
            (paper_dir / "paper-a.json").write_text(
                '[{"n":1,"a":["A"]},{"n":2,"a":["A","B"]},'
                '{"n":3,"a":["ALL"]}]',
                encoding="utf-8",
            )
            rows = MODULE.build_rows(
                [{"k":"paper-a","subject_id":"law_knowledge_english","subject":"法學知識與英文"}],
                paper_dir,
            )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "paper-a#1")
        self.assertEqual(rows[0][4], "")
        self.assertEqual(rows[0][5], "unclassified")
        self.assertEqual(rows[0][6], "unknown")

    def test_preserves_existing_review_status_and_topic_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            paper_dir = Path(temp)
            (paper_dir / "paper-b.json").write_text(
                '[{"n":7,"a":["C"],"topic_ids":["law_intro.public_law"],'
                '"topic_status":"draft","difficulty":"unknown"}]',
                encoding="utf-8",
            )
            rows = MODULE.build_rows([{"k":"paper-b"}], paper_dir)
        self.assertEqual(rows[0][4], "law_intro.public_law")
        self.assertEqual(rows[0][5], "draft")

    def test_fails_if_an_indexed_paper_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                MODULE.build_rows([{"k":"missing"}], temp)


if __name__ == "__main__":
    unittest.main()
