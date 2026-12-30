import csv
import hashlib
import importlib.util
import json
import shutil
import tempfile
from unittest import mock
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "archive_source_pdfs", ROOT / "scripts" / "archive_source_pdfs.py"
)
ARCHIVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ARCHIVER)
RESTORE_SPEC = importlib.util.spec_from_file_location(
    "restore_source_pdfs", ROOT / "scripts" / "restore_source_pdfs.py"
)
RESTORER = importlib.util.module_from_spec(RESTORE_SPEC)
RESTORE_SPEC.loader.exec_module(RESTORER)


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
                "url": "https://example.invalid/file?code=115080&c=383&s=0401&t=Q",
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
                self.assertEqual(z.read(f"pdf/sha256/{digest}.pdf"), data)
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


    def test_restore_reassembles_split_assets_and_verifies_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work, data, digest = self.make_work(root)
            assets, _ = ARCHIVER.build_archive(
                work, "115", root / "assets", max_asset_bytes=100
            )
            target_work = root / "restored"
            target_work.mkdir()

            def fake_gh_download(command, text, capture_output):
                destination = Path(command[command.index("--dir") + 1])
                destination.mkdir(parents=True, exist_ok=True)
                for asset in assets:
                    shutil.copy2(asset, destination / asset.name)
                return type("Result", (), {"returncode": 0, "stdout": "", "stderr": ""})()

            with mock.patch.object(RESTORER.subprocess, "run", side_effect=fake_gh_download):
                count = RESTORER.restore_year("115", target_work, "source-pdf-archive-v1")

            restored_pdf = target_work / "pdf" / "sha256" / f"{digest}.pdf"
            self.assertEqual(count, 1)
            self.assertEqual(restored_pdf.read_bytes(), data)
            self.assertEqual(hashlib.sha256(restored_pdf.read_bytes()).hexdigest(), digest)
            with (target_work / "manifest.csv").open(encoding="utf-8-sig", newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)

    def test_identical_pdf_bytes_are_archived_once_but_all_source_urls_remain(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            work, data, digest = self.make_work(root)
            (work / "pdf" / "115080_384_0401_Q.pdf").write_bytes(data)
            with (work / "manifest.csv").open("a", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(
                    f, fieldnames=["url", "file", "sha256", "bytes", "downloaded_at", "status"]
                )
                writer.writerow({
                    "url": "https://example.invalid/file?code=115080&c=384&s=0401&t=Q",
                    "file": "115080_384_0401_Q.pdf",
                    "sha256": digest,
                    "bytes": len(data),
                    "downloaded_at": "2026-12-30T00:00:00",
                    "status": "ok",
                })
            outputs, metadata = ARCHIVER.build_archive(work, "115", root / "out")
            self.assertEqual(metadata["pdf_count"], 1)
            self.assertEqual(metadata["manifest_rows"], 2)
            with zipfile.ZipFile(outputs[0]) as archive:
                self.assertEqual(len([name for name in archive.namelist() if name.startswith("pdf/")]), 1)
                manifest_rows = list(csv.DictReader(
                    __import__("io").StringIO(archive.read("manifest_115.csv").decode("utf-8-sig"))
                ))
                self.assertEqual(len(manifest_rows), 2)
                self.assertEqual({row["file"] for row in manifest_rows}, {f"sha256/{digest}.pdf"})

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
                    "url": "https://example.invalid/file?code=115080&c=383&s=0401&t=Q",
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
