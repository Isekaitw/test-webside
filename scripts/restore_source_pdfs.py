#!/usr/bin/env python3
"""Restore original PDF files from year-scoped GitHub Release archives."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def restore_year(year, work, tag, ignore_missing=False):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"source-pdfs-{year}-") as td:
        tmp = Path(td)
        pattern = f"source-pdfs-{year}.zip*"
        proc = subprocess.run(
            ["gh", "release", "download", tag, "--pattern", pattern, "--dir", str(tmp), "--clobber"],
            text=True, capture_output=True,
        )
        if proc.returncode != 0:
            if ignore_missing:
                print(f"Archive unavailable for ROC {year}; it will be downloaded from the official source.")
                return 0
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"gh release download failed for {year}")

        parts = sorted(tmp.glob(f"source-pdfs-{year}.zip.part*"))
        zip_path = tmp / f"source-pdfs-{year}.zip"
        if parts:
            with zip_path.open("wb") as out:
                for part in parts:
                    with part.open("rb") as src:
                        shutil.copyfileobj(src, out)
        if not zip_path.exists():
            raise RuntimeError(f"Archive ZIP missing for ROC {year}")

        extract = tmp / "extract"
        extract.mkdir()
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(extract)
        metadata_path = extract / f"archive_metadata_{year}.json"
        manifest_path = extract / f"manifest_{year}.csv"
        if not metadata_path.exists() or not manifest_path.exists():
            raise RuntimeError(f"Archive metadata/manifest missing for ROC {year}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        pdf_dest = work / "pdf"
        pdf_dest.mkdir(parents=True, exist_ok=True)
        restored = 0
        for item in metadata["files"]:
            source = extract / "pdf" / item["name"]
            if not source.is_file() or sha256(source) != item["sha256"]:
                raise RuntimeError(f"Archive PDF failed SHA-256 verification: {item['name']}")
            destination = pdf_dest / item["name"]
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() and sha256(destination) != item["sha256"]:
                raise RuntimeError(f"Existing restored PDF has a different SHA-256: {destination}")
            if not destination.exists():
                shutil.copy2(source, destination)
            restored += 1

        # Merge this year's manifest into the shared manifest without losing other years.
        merged = {}
        current = work / "manifest.csv"
        if current.exists():
            with current.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    merged[row["url"]] = row
        with manifest_path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                merged[row["url"]] = row
        fields = ["url", "file", "sha256", "bytes", "downloaded_at", "status"]
        with current.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(merged.values())
        print(f"Restored ROC {year}: {restored} PDFs; verified every SHA-256.")
        return restored


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", default="work")
    p.add_argument("--year", default="all", help="ROC year, or all")
    p.add_argument("--tag", default="source-pdf-archive-v1")
    p.add_argument("--ignore-missing", action="store_true")
    args = p.parse_args()
    years = [str(y) for y in range(101, 116)] if args.year == "all" else [str(args.year)]
    total = 0
    for year in years:
        total += restore_year(year, args.work, args.tag, args.ignore_missing)
    print(f"Total restored PDFs: {total}")


if __name__ == "__main__":
    main()
