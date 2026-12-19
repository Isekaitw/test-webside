import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "topic_import", "scripts/import_topic_annotations.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TopicAnnotationImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.queue = self.root / "queue.csv"
        self.annotations = self.root / "annotations.csv"
        self.taxonomy = self.root / "taxonomy.json"
        with self.queue.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question_id", "paper_id", "subject_id"])
            writer.writeheader()
            writer.writerow({"question_id":"p1#1","paper_id":"p1","subject_id":"general"})
            writer.writerow({"question_id":"p2#1","paper_id":"p2","subject_id":"indigenous"})
        self.taxonomy.write_text(json.dumps({
            "subjects": [
                {"id":"general","components":[
                    {"id":"constitution","topics":[{"id":"constitution.rights","name":"權利"}]},
                    {"id":"law_intro","topics":[{"id":"law_intro.civil","name":"民法"}]}
                ]},
                {"id":"indigenous","components":[
                    {"id":"constitution","reuse_subject_component":"general/constitution"},
                    {"id":"indigenous_law","topics":[{"id":"indigenous.rights","name":"權利"}]}
                ]}
            ]
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def write_annotations(self, rows):
        fields = ["question_id","topic_ids","topic_status","difficulty",
                  "reviewer","reviewed_at","source_version","review_notes"]
        with self.annotations.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def verified_row(self, reviewed_at="2026-12-17T10:00:00+08:00"):
        return {
            "question_id":"p1#1","topic_ids":"constitution.rights",
            "topic_status":"verified","difficulty":"medium","reviewer":"reviewer-a",
            "reviewed_at":reviewed_at,"source_version":"moex_constitution_2026"
        }

    def test_verified_annotation_requires_audit_metadata_and_valid_topic(self):
        self.write_annotations([self.verified_row()])
        records = MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)
        self.assertEqual(records[0]["topic_status"], "verified")
        self.assertEqual(records[0]["topic_ids"], ["constitution.rights"])

    def test_reused_component_is_allowed_but_unrelated_subject_topic_is_rejected(self):
        self.write_annotations([{
            "question_id":"p2#1","topic_ids":"constitution.rights",
            "topic_status":"draft","difficulty":"unknown"
        }])
        self.assertEqual(len(MODULE.validate_annotations(
            self.queue, self.annotations, self.taxonomy)), 1)
        self.write_annotations([{
            "question_id":"p2#1","topic_ids":"law_intro.civil",
            "topic_status":"draft","difficulty":"unknown"
        }])
        with self.assertRaisesRegex(ValueError, "不適用科目"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_unknown_question_and_duplicate_rows_are_rejected(self):
        self.write_annotations([
            {"question_id":"missing#1","topic_status":"unclassified"},
            {"question_id":"p1#1","topic_status":"unclassified"},
            {"question_id":"p1#1","topic_status":"unclassified"}
        ])
        with self.assertRaisesRegex(ValueError, "題號不在待審清單|重複題號"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_verified_requires_reviewer_source_and_timestamp(self):
        row = self.verified_row()
        row.update({"reviewer":"", "source_version":"", "reviewed_at":""})
        self.write_annotations([row])
        with self.assertRaisesRegex(ValueError, "reviewer|source_version|reviewed_at"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_verified_timestamp_must_include_timezone_offset(self):
        for timestamp in ("2026-12-17T10:00:00", "2026-12-17"):
            self.write_annotations([self.verified_row(timestamp)])
            with self.subTest(timestamp=timestamp):
                with self.assertRaisesRegex(ValueError, "含時區 offset"):
                    MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_unclassified_cannot_contain_topics_and_difficulty_is_enum(self):
        self.write_annotations([{
            "question_id":"p1#1","topic_ids":"constitution.rights",
            "topic_status":"unclassified","difficulty":"extreme"
        }])
        with self.assertRaisesRegex(ValueError, "unclassified|difficulty"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_empty_annotation_csv_is_rejected(self):
        self.write_annotations([])
        with self.assertRaisesRegex(ValueError, "沒有任何資料列"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_duplicate_question_ids_in_queue_are_rejected(self):
        with self.queue.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["p1#1", "p1-duplicate", "general"])
        self.write_annotations([{"question_id":"p1#1","topic_status":"unclassified"}])
        with self.assertRaisesRegex(ValueError, "待審清單.*重複題號"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)

    def test_atomic_writer_replaces_complete_sidecar_without_temp_files(self):
        output = self.root / "nested" / "annotations.jsonl"
        output.parent.mkdir()
        output.write_text("old content\n", encoding="utf-8")
        MODULE.write_jsonl_atomic(output, [{"question_id":"p1#1","topic_status":"draft"}])
        lines = output.read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(lines[0]), {"question_id":"p1#1","topic_status":"draft"})
        self.assertEqual(list(output.parent.glob(".annotations.jsonl.*.tmp")), [])

    def test_missing_annotation_header_is_rejected(self):
        self.annotations.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "缺少必要欄位 question_id"):
            MODULE.validate_annotations(self.queue, self.annotations, self.taxonomy)


if __name__ == "__main__":
    unittest.main()
