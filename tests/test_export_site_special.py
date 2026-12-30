import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ExportSpecialCreditTests(unittest.TestCase):
    def test_special_questions_are_archived_and_removed_from_practice_bank(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "source"
            source.mkdir()
            paper = {
                "meta": {
                    "key": "demo", "exam": "測試考試", "level": "測試級別",
                    "year": "2026", "subject": "法學知識與英文(包括中華民國憲法,法學緒論,英文)"
                },
                "paper_flags": [],
                "questions": [
                    {
                        "n": 1, "stem": "多答案給分題", "options": ["甲", "乙", "丙", "丁"],
                        "accepted_patterns": ["A", "D"], "accepted_answers": ["A", "D"],
                        "flags": ["SOFT:multi_answer"],
                        "official_correction_reason": "第1題答Ａ或Ｄ者均給分", "explanation": "測試解析內容"
                    },
                    {
                        "n": 2, "stem": "全題給分", "options": ["甲", "乙", "丙", "丁"],
                        "accepted_patterns": ["ALL"], "accepted_answers": ["ALL"],
                        "flags": ["SOFT:multi_answer"]
                    },
                    {
                        "n": 3, "stem": "一般單選題", "options": ["甲", "乙", "丙", "丁"],
                        "answer": "C", "accepted_patterns": ["C"], "accepted_answers": ["C"],
                        "flags": []
                    }
                ]
            }
            (source / "demo.json").write_text(json.dumps(paper, ensure_ascii=False), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(ROOT / "export_site.py"), str(source)],
                cwd=base, check=True, capture_output=True, text=True
            )
            data = base / "site" / "data"
            normal = json.loads((data / "papers" / "demo.json").read_text(encoding="utf-8"))
            index = json.loads((data / "index.json").read_text(encoding="utf-8"))
            special = json.loads((data / "special_questions.json").read_text(encoding="utf-8"))
            search_index = json.loads((data / "search_index.json").read_text(encoding="utf-8"))

            self.assertEqual([q["n"] for q in normal], [3])
            self.assertEqual(index[0]["n"], 1)
            self.assertEqual(index[0]["subject"], "法學知識與英文(包括中華民國憲法,法學緒論,英文)")
            self.assertEqual(index[0]["subject_id"], "law_knowledge_english")
            self.assertEqual(index[0]["source_keys"], ["demo"])
            self.assertEqual(index[0]["sources"][0]["source_key"], "demo")
            self.assertEqual(normal[0]["scoring_status"], "scored")
            self.assertEqual(normal[0]["topic_status"], "unclassified")
            self.assertEqual(normal[0]["topic_ids"], [])
            self.assertEqual(len(search_index), 1)
            self.assertEqual(search_index[0]["k"], "demo")
            self.assertEqual(search_index[0]["n"], 3)
            self.assertEqual(search_index[0]["s"], "一般單選題")
            self.assertEqual(
                [q["category"] for q in special],
                ["multiple_accepted_answers", "all_answers_accepted"]
            )
            self.assertEqual(special[0]["accepted_patterns"], ["A", "D"])
            self.assertEqual(special[0]["official_correction_reason"], "第1題答Ａ或Ｄ者均給分")
            self.assertEqual(special[0]["explanation"], "測試解析內容")
            self.assertNotIn("official_answer_url", special[0])
            self.assertNotIn("official_question_url", special[0])


if __name__ == "__main__":
    unittest.main()
