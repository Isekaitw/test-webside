import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "topic_reconcile", "scripts/reconcile_topic_annotations.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TopicAnnotationReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.index = self.root / "index.json"
        self.papers = self.root / "papers"
        self.papers.mkdir()
        self.annotations = self.root / "annotations.jsonl"
        self.output = self.root / "report"
        self.index.write_text(json.dumps([
            {"k":"paper1","subject_id":"general"},
            {"k":"paper2","subject_id":"general"}
        ]), encoding="utf-8")
        self.write_paper("paper1", [
            {"n":1,"a":["A"]},
            {"n":2,"a":["B"],"topic_ids":["old.topic"],"topic_status":"verified","difficulty":"medium"},
            {"n":3,"a":["C"],"topic_ids":["existing.topic"],"topic_status":"draft","difficulty":"unknown"},
            {"n":4,"a":["ALL"],"scoring_status":"special_credit_browse_only"}
        ])
        self.write_paper("paper2", [{"n":1,"a":["A"]}])

    def tearDown(self):
        self.temp.cleanup()

    def write_paper(self, paper_id, questions):
        (self.papers / f"{paper_id}.json").write_text(
            json.dumps(questions), encoding="utf-8"
        )

    def write_annotations(self, rows):
        self.annotations.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    def row(self, qid="paper1#1", **overrides):
        row = {
            "question_id":qid, "paper_id":qid.split("#")[0], "subject_id":"general",
            "topic_ids":["constitution.rights"], "topic_status":"draft",
            "difficulty":"unknown", "reviewer":"reviewer-a",
            "reviewed_at":None, "source_version":None, "review_notes":None,
        }
        row.update(overrides)
        if row["topic_status"] == "verified":
            if not row["reviewed_at"]:
                row["reviewed_at"] = "2026-12-17T10:00:00+08:00"
            if not row["source_version"]:
                row["source_version"] = "official-2026"
        return row

    def reconcile(self):
        return MODULE.reconcile_annotations(self.annotations, self.index, self.papers)

    def test_default_question_produces_candidate_without_modifying_bank(self):
        self.write_annotations([self.row()])
        candidates, conflicts, unchanged = self.reconcile()
        self.assertEqual(len(candidates), 1)
        self.assertEqual(conflicts, [])
        self.assertEqual(unchanged, [])
        bank = json.loads((self.papers / "paper1.json").read_text(encoding="utf-8"))
        self.assertNotIn("topic_status", bank[0])

    def test_different_candidate_cannot_replace_existing_verified_metadata(self):
        self.write_annotations([self.row("paper1#2", topic_status="verified")])
        candidates, conflicts, unchanged = self.reconcile()
        self.assertEqual(candidates, [])
        self.assertEqual(unchanged, [])
        self.assertEqual(conflicts[0]["resolution"], "preserve_existing_and_require_manual_review")
        self.assertEqual(conflicts[0]["existing"]["topic_ids"], ["old.topic"])

    def test_non_default_draft_metadata_also_requires_manual_conflict_review(self):
        self.write_annotations([self.row("paper1#3", topic_status="verified")])
        candidates, conflicts, unchanged = self.reconcile()
        self.assertEqual(candidates, [])
        self.assertEqual(len(conflicts), 1)

    def test_identical_existing_verified_metadata_is_reported_unchanged(self):
        existing = {
            "question_id":"paper1#2", "paper_id":"paper1", "subject_id":"general",
            "topic_ids":["old.topic"], "topic_status":"verified", "difficulty":"medium",
            "reviewer":"reviewer-a", "reviewed_at":"2026-12-17T10:00:00+08:00",
            "source_version":"official-2026"
        }
        self.write_annotations([existing])
        candidates, conflicts, unchanged = self.reconcile()
        self.assertEqual(candidates, [])
        self.assertEqual(conflicts, [])
        self.assertEqual(unchanged[0]["reason"], "already_matches")

    def test_special_credit_question_is_rejected(self):
        self.write_annotations([self.row("paper1#4")])
        with self.assertRaisesRegex(ValueError, "不是一般計分題"):
            self.reconcile()

    def test_missing_question_and_subject_mismatch_are_rejected(self):
        self.write_annotations([self.row("paper1#99")])
        with self.assertRaisesRegex(ValueError, "不存在於正式題庫"):
            self.reconcile()
        self.write_annotations([self.row(subject_id="indigenous")])
        with self.assertRaisesRegex(ValueError, "subject_id 與網站索引不一致"):
            self.reconcile()

    def test_duplicate_annotation_ids_are_rejected(self):
        self.write_annotations([self.row(), self.row()])
        with self.assertRaisesRegex(ValueError, "重複題號"):
            self.reconcile()

    def test_verified_candidate_requires_timezone_aware_audit_metadata(self):
        row = self.row(topic_status="verified", reviewed_at="2026-12-17T10:00:00")
        self.write_annotations([row])
        with self.assertRaisesRegex(ValueError, "必須含時區 offset"):
            self.reconcile()

    def test_verified_candidate_requires_at_least_one_topic(self):
        row = self.row(topic_status="verified", topic_ids=[])
        self.write_annotations([row])
        with self.assertRaisesRegex(ValueError, "verified 卻沒有 topic_ids"):
            self.reconcile()

    def test_report_directory_contains_separate_candidate_and_conflict_sidecars(self):
        self.write_annotations([
            self.row("paper1#1"),
            self.row("paper1#2", topic_status="verified")
        ])
        candidates, conflicts, unchanged = self.reconcile()
        MODULE.write_report_directory(self.output, candidates, conflicts, unchanged)
        self.assertTrue((self.output / "candidates.jsonl").exists())
        self.assertTrue((self.output / "conflicts.jsonl").exists())
        summary = json.loads((self.output / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["candidate_count"], 1)
        self.assertEqual(summary["conflict_count"], 1)
        self.assertFalse(summary["official_question_bank_modified"])

    def test_existing_output_directory_is_never_overwritten(self):
        self.output.mkdir()
        marker = self.output / "keep.txt"
        marker.write_text("preserve", encoding="utf-8")
        with self.assertRaisesRegex(FileExistsError, "避免覆寫"):
            MODULE.write_report_directory(self.output, [], [], [])
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")


if __name__ == "__main__":
    unittest.main()
