import csv
import os
import tempfile
import unittest

from exam_pipeline import read_csv, group_rows, paper_key_for_row, collapse_ready_by_content, make_meta


class ExamPipelineScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "source.csv")
        rows = [
            {"科目全名": "法學知識與英文（包括憲法）", "試題型態": "測驗題",
             "測驗式試題答案網址": "https://example.test/a", "試題網址": "https://example.test/q"},
            {"科目全名": "行政法", "試題型態": "測驗題",
             "測驗式試題答案網址": "https://example.test/b", "試題網址": "https://example.test/q2"},
            {"科目全名": "英文", "試題型態": "測驗題",
             "測驗式試題答案網址": "https://example.test/c", "試題網址": "https://example.test/q3"},
            {"科目全名": "行政法", "試題型態": "申論題",
             "測驗式試題答案網址": "https://example.test/d", "試題網址": "https://example.test/q4"},
            {"科目全名": "缺答案科目", "試題型態": "測驗題",
             "測驗式試題答案網址": "", "試題網址": "https://example.test/q5"},
        ]
        with open(self.path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def tearDown(self):
        self.temp.cleanup()

    def test_all_subjects_keeps_question_type_filter(self):
        rows = read_csv(self.path, "all", "測驗題")
        self.assertEqual({r["科目全名"] for r in rows}, {
            "法學知識與英文（包括憲法）", "行政法", "英文"
        })

    def test_specific_subject_keeps_parenthetical_normalization(self):
        rows = read_csv(self.path, "法學知識與英文", "測驗題")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["科目全名"], "法學知識與英文（包括憲法）")

    def test_all_is_case_insensitive_and_star_alias_works(self):
        self.assertEqual(len(read_csv(self.path, "ALL", "測驗題")), 3)
        self.assertEqual(len(read_csv(self.path, "*", "測驗題")), 3)

    def test_year_filter_limits_selected_subjects(self):
        rows = [
            {"科目全名": "法學知識與英文", "試題型態": "測驗題",
             "測驗式試題答案網址": "https://example.test/a", "試題網址": "https://example.test/q",
             "考試年度": "114"},
            {"科目全名": "行政法", "試題型態": "測驗題",
             "測驗式試題答案網址": "https://example.test/b", "試題網址": "https://example.test/q2",
             "考試年度": "115"},
        ]
        with open(self.path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        selected = read_csv(self.path, "all", "測驗題", "115")
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["科目全名"], "行政法")


    def test_distinct_class_pdf_pairs_are_not_collapsed(self):
        rows = [
            {"考試年度": "115", "考試代碼": "115010", "類科代碼": "301", "節次": "11",
             "試題網址": "https://example.test/file?code=115010&c=301&s=11&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115010&c=301&s=11&t=M"},
            {"考試年度": "115", "考試代碼": "115010", "類科代碼": "302", "節次": "11",
             "試題網址": "https://example.test/file?code=115010&c=302&s=11&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115010&c=302&s=11&t=M"},
        ]
        groups = group_rows(rows)
        self.assertEqual(len(groups), 2)
        self.assertNotEqual(paper_key_for_row(rows[0]), paper_key_for_row(rows[1]))

    def test_identical_url_pair_uses_one_stable_key(self):
        row = {"試題網址": "https://example.test/file?code=115010&c=301&s=11&t=Q",
               "測驗式試題答案網址": "https://example.test/file?code=115010&c=301&s=11&t=M"}
        self.assertEqual(paper_key_for_row(row), paper_key_for_row(dict(row)))

    def test_identical_content_pairs_parse_once_and_keep_all_source_rows(self):
        rows = [
            {"考試名稱": "測試考試", "等級分類": "普通考試", "考試年度": "115",
             "科目全名": "法學知識與英文", "考試代碼": "115080", "類科代碼": "301",
             "類科組別": "類科甲", "節次": "0401",
             "試題網址": "https://example.test/file?code=115080&c=301&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115080&c=301&s=0401&t=S"},
            {"考試名稱": "測試考試", "等級分類": "普通考試", "考試年度": "115",
             "科目全名": "法學知識與英文", "考試代碼": "115080", "類科代碼": "302",
             "類科組別": "類科乙", "節次": "0401",
             "試題網址": "https://example.test/file?code=115080&c=302&s=0401&t=Q",
             "測驗式試題答案網址": "https://example.test/file?code=115080&c=302&s=0401&t=S"},
        ]
        ready = [
            (paper_key_for_row(row), paper_key_for_row(row), row,
             "shared-question.pdf", "shared-answer.pdf", "q" * 64, "a" * 64, [row])
            for row in rows
        ]
        collapsed = collapse_ready_by_content(ready)
        self.assertEqual(len(collapsed), 1)
        meta = make_meta(collapsed[0][1], collapsed[0][2], "q" * 64, "a" * 64, collapsed[0][7])
        self.assertEqual({source["class_code"] for source in meta["sources"]}, {"301", "302"})
        self.assertEqual({source["class_name"] for source in meta["sources"]}, {"類科甲", "類科乙"})

    def test_answer_url_requirement_remains_for_parser(self):
        rows = read_csv(self.path, "all", "測驗題")
        self.assertNotIn("缺答案科目", {r["科目全名"] for r in rows})


if __name__ == "__main__":
    unittest.main()
