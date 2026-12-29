import unittest

from source_exclusions import excluded_url_pairs, is_excluded_source_row, load_source_exclusions


class SourceExclusionTests(unittest.TestCase):
    def test_only_the_exact_approved_pair_is_excluded(self):
        pairs = excluded_url_pairs()
        row = {
            "試題網址": "https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=Q&code=115080&c=383&s=0401&q=1",
            "測驗式試題答案網址": "https://wwwq.moex.gov.tw/exam/wHandExamQandA_File.ashx?t=S&code=115080&c=383&s=0401&q=1",
        }
        self.assertTrue(is_excluded_source_row(row, pairs))
        near_miss = dict(row, 試題網址=row["試題網址"].replace("c=383", "c=382"))
        self.assertFalse(is_excluded_source_row(near_miss, pairs))

    def test_exclusion_is_explicitly_temporary(self):
        records = load_source_exclusions()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "115080_383_0401")
        self.assertEqual(records[0]["status"], "temporary")


if __name__ == "__main__":
    unittest.main()
