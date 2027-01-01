import json
import tempfile
import unittest
from pathlib import Path

from coverage_audit import build_audit, group_source_rows, select_source_rows, source_paper_key
from exam_pipeline import PARSER_VERSION


class CoverageAuditScopeTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"科目全名": "法學知識與英文（包括憲法）", "試題型態": "測驗題",
             "試題網址": "https://example.test/file?code=101010&c=301&s=11&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=101010&c=301&s=11&t=M"},
            {"科目全名": "行政法", "試題型態": "測驗題",
             "試題網址": "https://example.test/file?code=101010&c=302&s=22&t=Q",
             "測驗式試題答案網址": ""},
            {"科目全名": "行政法", "試題型態": "申論題",
             "試題網址": "https://example.test/file?code=101010&c=302&s=33&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=101010&c=302&s=33&t=M"},
            {"科目全名": "英文", "試題型態": "測驗題",
             "試題網址": "https://example.test/file?code=101010&c=301&s=44&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=101010&c=301&s=44&t=M"},
        ]

    def test_all_subjects_includes_rows_with_missing_answer_source(self):
        rows = select_source_rows(self.rows, "all", "測驗題")
        self.assertEqual(len(rows), 3)
        self.assertIn("行政法", {r["科目全名"] for r in rows})
        self.assertTrue(source_paper_key(rows[1]).startswith("101010_302_22_"))

    def test_specific_subject_uses_base_name(self):
        rows = select_source_rows(self.rows, "法學知識與英文", "測驗題")
        self.assertEqual(len(rows), 1)

    def test_grouping_deduplicates_only_identical_url_pairs(self):
        duplicated = [dict(self.rows[0]), dict(self.rows[0], **{"類科組別": "另一類科"})]
        grouped = group_source_rows(duplicated)
        self.assertEqual(len(grouped), 1)
        self.assertEqual(len(next(iter(grouped.values()))), 2)
        distinct = group_source_rows([dict(self.rows[0]), dict(self.rows[0],
            **{"試題網址": "https://example.test/file?code=101010&c=302&s=11&t=Q",
               "測驗式試題答案網址": "https://example.test/file?code=101010&c=302&s=11&t=M"})])
        self.assertEqual(len(distinct), 2)

    def test_audit_counts_source_aliases_but_counts_parsed_content_once(self):
        rows = [
            {"考試年度": "115", "考試代碼": "115080", "類科代碼": "301", "類科組別": "甲",
             "考試名稱": "測試考試", "等級分類": "普通考試", "科目全名": "法學知識與英文",
             "試題型態": "測驗題", "節次": "0401",
             "試題網址": "https://example.test/q?code=115080&c=301&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/a?code=115080&c=301&s=0401&t=S"},
            {"考試年度": "115", "考試代碼": "115080", "類科代碼": "302", "類科組別": "乙",
             "考試名稱": "測試考試", "等級分類": "普通考試", "科目全名": "法學知識與英文",
             "試題型態": "測驗題", "節次": "0401",
             "試題網址": "https://example.test/q?code=115080&c=302&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/a?code=115080&c=302&s=0401&t=S"},
        ]
        qhash, ahash = "q" * 64, "a" * 64
        manifest = {}
        for row in rows:
            manifest[row["試題網址"]] = {"status": "ok", "sha256": qhash}
            manifest[row["測驗式試題答案網址"]] = {"status": "ok", "sha256": ahash}
        with tempfile.TemporaryDirectory() as td:
            paper_path = Path(td) / "canonical.json"
            paper_path.write_text(json.dumps({
                "meta": {"question_sha256": qhash, "answer_sha256": ahash,
                         "year": "115", "subject": "法學知識與英文"},
                "questions": [{"n": 1, "flags": []}],
            }), encoding="utf-8")
            groups = group_source_rows(rows)
            paper_rows, _, _, _, summary = build_audit(
                rows, groups, manifest, {"canonical": {"k": "canonical", "n": 1}},
                {"canonical": str(paper_path)}, {}, td
            )
        self.assertEqual(summary["parser_version"], PARSER_VERSION)
        self.assertEqual(summary["dedup_schema_version"], 1)
        self.assertEqual(summary["source_papers"], 2)
        self.assertEqual(summary["eligible_papers"], 2)
        self.assertEqual(summary["downloaded_papers"], 2)
        self.assertEqual(summary["unique_content_papers"], 1)
        self.assertEqual(summary["duplicate_source_pairs"], 1)
        self.assertEqual(summary["parsed_papers"], 1)
        self.assertEqual(summary["website_papers"], 1)
        self.assertEqual(summary["parsed_questions"], 1)
        self.assertEqual(summary["website_questions"], 1)
        self.assertTrue(all(row["canonical_paper_key"] == "canonical" for row in paper_rows))

    def test_question_type_filter_is_not_broadened(self):
        rows = select_source_rows(self.rows, "all", "測驗題")
        self.assertNotIn("申論題", {r["試題型態"] for r in rows})


if __name__ == "__main__":
    unittest.main()
