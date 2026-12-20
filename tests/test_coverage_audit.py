import unittest

from coverage_audit import group_source_rows, select_source_rows, source_paper_key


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

    def test_question_type_filter_is_not_broadened(self):
        rows = select_source_rows(self.rows, "all", "測驗題")
        self.assertNotIn("申論題", {r["試題型態"] for r in rows})


if __name__ == "__main__":
    unittest.main()
