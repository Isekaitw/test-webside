import csv
import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "archive_source_pdfs", ROOT / "scripts" / "archive_source_pdfs.py"
)
ARCHIVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ARCHIVER)


class SourcePdfArchiveTests(unittest.TestCase):
    def make_work(self, root):
        work = root / "work"
        pdf_dir = work / "pdf"
        pdf_dir.mkdir(parents=True)
        data = b"%PDF-1.4\nsource pdf test fixture\n"
        (pdf_dir / "115080_383_0401_Q.pdf").write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        with (work / "manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["url", "file", "sha256", "bytes", "downloaded_at", "status"]
            )
            writer.writeheader()
            writer.writerow({
                "url": "https://example.invalid/question.pdf",
                "file": "115080_383_0401_Q.pdf",
                "sha256": digest,
                "bytes": len(data),
                "downloaded_at": "2026-12-30T00:00:00",
                "status": "ok",
            })
        return work, data, digest

    def test_archive_contains_pdf_manifest_and_sha_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work, data, digest = self.make_work(root)
            outputs, metadata = ARCHIVER.build_archive(work, "115", root / "out")
            self.assertEqual(metadata["pdf_count"], 1)
            self.assertEqual(len(outputs), 1)
            with zipfile.ZipFile(outputs[0]) as z:
                self.assertEqual(z.read("pdf/115080_383_0401_Q.pdf"), data)
                self.assertIn("manifest_115.csv", z.namelist())
                stored = json.loads(z.read("archive_metadata_115.json"))
                self.assertEqual(stored["files"][0]["sha256"], digest)

    def test_large_archive_is_split_below_asset_limit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work, _, _ = self.make_work(root)
            outputs, _ = ARCHIVER.build_archive(
                work, "115", root / "out", max_asset_bytes=100
            )
            self.assertGreater(len(outputs), 1)
            self.assertTrue(all(p.name.startswith("source-pdfs-115.zip.part") for p in outputs))
            self.assertTrue(all(p.stat().st_size <= 100 for p in outputs))

    def test_manifest_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work, _, _ = self.make_work(root)
            with (work / "manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(
                    f, fieldnames=["url", "file", "sha256", "bytes", "downloaded_at", "status"]
                )
                writer.writeheader()
                writer.writerow({
                    "url": "https://example.invalid/question.pdf",
                    "file": "115080_383_0401_Q.pdf",
                    "sha256": "0" * 64,
                    "bytes": 32,
                    "downloaded_at": "2026-12-30T00:00:00",
                    "status": "ok",
                })
            with self.assertRaises(RuntimeError):
                ARCHIVER.build_archive(work, "115", root / "out")


if __name__ == "__main__":
    unittest.main()
