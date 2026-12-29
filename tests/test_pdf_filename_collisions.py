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
            self.assertEqual(manifest[url1]["file"], Path(first).name)
            self.assertEqual(manifest[url2]["file"], Path(second).name)


if __name__ == "__main__":
    unittest.main()
