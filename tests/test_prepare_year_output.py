import json
import tempfile
import unittest
from pathlib import Path

from scripts.prepare_year_output import prepare_year_output


class PrepareYearOutputTests(unittest.TestCase):
    def test_removes_stale_papers_but_preserves_source_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            papers = work / "output" / "papers"
            papers.mkdir(parents=True)
            stale = papers / "101140_0217.json"
            stale.write_text(json.dumps({"parser_version": "0.3.1"}), encoding="utf-8")
            pdf = work / "pdf" / "source.pdf"
            pdf.parent.mkdir(parents=True)
            pdf.write_bytes(b"%PDF-preserve")
            manifest = work / "manifest.csv"
            manifest.write_text("url,status\\n", encoding="utf-8")

            prepare_year_output(work)

            self.assertTrue(papers.is_dir())
            self.assertEqual(list(papers.iterdir()), [])
            self.assertEqual(pdf.read_bytes(), b"%PDF-preserve")
            self.assertEqual(manifest.read_text(encoding="utf-8"), "url,status\\n")


if __name__ == "__main__":
    unittest.main()
