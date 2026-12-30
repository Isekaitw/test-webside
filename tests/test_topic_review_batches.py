import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "topic_batches", "scripts/split_topic_review_batches.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TopicReviewBatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "queue.csv"
        self.output = self.root / "batches"

    def tearDown(self):
        self.temp.cleanup()

    def write_rows(self, rows):
        fields = ["question_id", "subject_id", "topic_status"]
        with self.source.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_splits_by_subject_in_stable_batches(self):
        self.write_rows([
            {"question_id":"g#03","subject_id":"general","topic_status":"unclassified"},
            {"question_id":"i#01","subject_id":"indigenous","topic_status":"unclassified"},
            {"question_id":"g#01","subject_id":"general","topic_status":"unclassified"},
            {"question_id":"g#02","subject_id":"general","topic_status":"unclassified"},
        ])
        files = MODULE.split_batches(self.source, self.output, 2)
        self.assertEqual([count for _, count in files], [2, 1, 1])
        first = self.output / "general" / "batch_001.csv"
        with first.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["question_id"] for row in rows], ["g#01", "g#02"])

    def test_duplicate_question_id_is_rejected(self):
        self.write_rows([
            {"question_id":"same#1","subject_id":"general"},
            {"question_id":"same#1","subject_id":"indigenous"},
        ])
        with self.assertRaisesRegex(ValueError, "Duplicate question_id"):
            MODULE.split_batches(self.source, self.output)

    def test_missing_required_columns_is_rejected(self):
        with self.source.open("w", encoding="utf-8", newline="") as handle:
            handle.write("question_id,topic_status\na#1,unclassified\n")
        with self.assertRaisesRegex(ValueError, "must contain"):
            MODULE.split_batches(self.source, self.output)

    def test_invalid_batch_size_is_rejected(self):
        self.write_rows([{"question_id":"a#1","subject_id":"general"}])
        with self.assertRaisesRegex(ValueError, "at least 1"):
            MODULE.split_batches(self.source, self.output, 0)


if __name__ == "__main__":
    unittest.main()
