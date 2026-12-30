import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import exam_pipeline


class PdfFilenameCollisionTests(unittest.TestCase):
    def test_distinct_urls_with_same_official_tuple_get_distinct_files(self):
        url1 = "https://example.invalid/file?t=Q&code=115080&c=383&s=0401&q=1"
        url2 = "https://example.invalid/file?t=Q&code=115080&c=383&s=0401&q=2"
        payloads = {
            url1: b"%PDF-1.4\nfirst source\n",
            url2: b"%PDF-1.4\nsecond source\n",
        }

        def fake_fetch(url, dest):
            path = Path(dest)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payloads[url])
            return payloads[url]

        with tempfile.TemporaryDirectory() as td, patch.object(exam_pipeline, "fetch", side_effect=fake_fetch):
            manifest = {}
            first, _ = exam_pipeline.get_file(url1, td, manifest, "")
            second, _ = exam_pipeline.get_file(url2, td, manifest, "")
            self.assertNotEqual(Path(first).name, Path(second).name)
            self.assertEqual(Path(first).read_bytes(), payloads[url1])
            self.assertEqual(Path(second).read_bytes(), payloads[url2])
            self.assertEqual(Path(manifest[url1]["file"]).name, Path(first).name)
            self.assertEqual(Path(manifest[url2]["file"]).name, Path(second).name)

    def test_identical_pdf_bytes_share_one_content_addressed_file(self):
        url1 = "https://example.invalid/file?t=Q&code=115080&c=301&s=0401"
        url2 = "https://example.invalid/file?t=Q&code=115080&c=302&s=0401"
        payload = b"%PDF-1.4\nidentical shared source pdf\n"

        def fake_fetch(url, dest):
            path = Path(dest)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            return payload

        with tempfile.TemporaryDirectory() as td, patch.object(exam_pipeline, "fetch", side_effect=fake_fetch):
            manifest = {}
            first, first_hash = exam_pipeline.get_file(url1, td, manifest, "")
            second, second_hash = exam_pipeline.get_file(url2, td, manifest, "")
            self.assertEqual(first_hash, second_hash)
            self.assertEqual(first, second)
            self.assertEqual(manifest[url1]["file"], manifest[url2]["file"])
            self.assertEqual(len(list((Path(td) / "pdf").rglob("*.pdf"))), 1)


if __name__ == "__main__":
    unittest.main()
