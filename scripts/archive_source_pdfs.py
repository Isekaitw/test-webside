#!/usr/bin/env python3
"""Create durable, year-scoped source-PDF archives for GitHub Release assets."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import zipfile

MAX_ASSET_BYTES = 1_800_000_000


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_archive(work, year, output_dir, max_asset_bytes=MAX_ASSET_BYTES):
    work = Path(work)
    pdf_dir = work / "pdf"
    manifest_path = work / "manifest.csv"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    with manifest_path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if Path(r.get("file", "")).name.startswith(f"{year}")]
    if not rows:
        raise RuntimeError(f"No manifest rows found for ROC year {year}")

    good = [r for r in rows if r.get("status") == "ok"]
    missing = []
    verified = []
    for row in good:
        path = pdf_dir / Path(row["file"]).name
        if not path.is_file():
            missing.append(row["file"])
            continue
        actual = sha256(path)
        if row.get("sha256") and actual != row["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch: {path}")
        with path.open("rb") as f:
            if f.read(4) != b"%PDF":
                raise RuntimeError(f"Not a PDF: {path}")
        verified.append((path, actual))
    if missing:
        raise RuntimeError(f"{len(missing)} manifest-success PDFs are missing: {missing[:10]}")
    recorded_names = {Path(r.get("file", "")).name for r in good}
    untracked = sorted(
        p.name for p in pdf_dir.glob(f"{year}*.pdf") if p.name not in recorded_names
    )
    if untracked:
        raise RuntimeError(f"Found {len(untracked)} year PDFs absent from the manifest: {untracked[:10]}")
    if not verified:
        raise RuntimeError(f"No verified PDF files found for ROC year {year}")

    manifest_out = output_dir / f"manifest_{year}.csv"
    with manifest_out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "schema_version": 1,
        "roc_year": str(year),
        "pdf_count": len(verified),
        "manifest_rows": len(rows),
        "failed_manifest_rows": sum(1 for r in rows if r.get("status") != "ok"),
        "files": [{"name": p.name, "sha256": digest, "bytes": p.stat().st_size}
                  for p, digest in verified],
    }
    metadata_path = output_dir / f"archive_metadata_{year}.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    zip_path = output_dir / f"source-pdfs-{year}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as z:
        z.write(manifest_out, arcname=f"manifest_{year}.csv")
        z.write(metadata_path, arcname=f"archive_metadata_{year}.json")
        for path, _ in verified:
            z.write(path, arcname=f"pdf/{path.name}")

    if zip_path.stat().st_size <= max_asset_bytes:
        outputs = [zip_path]
    else:
        outputs = []
        part_size = max_asset_bytes
        with zip_path.open("rb") as src:
            index = 1
            while True:
                chunk = src.read(part_size)
                if not chunk:
                    break
                part = output_dir / f"source-pdfs-{year}.zip.part{index:03d}"
                part.write_bytes(chunk)
                outputs.append(part)
                index += 1
        zip_path.unlink()

    manifest_out.unlink(missing_ok=True)
    metadata_path.unlink(missing_ok=True)
    return outputs, metadata


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", default="work")
    p.add_argument("--year", required=True)
    p.add_argument("--output-dir", default="source-pdf-archives")
    args = p.parse_args()
    outputs, metadata = build_archive(args.work, args.year, args.output_dir)
    print(json.dumps({
        "year": metadata["roc_year"],
        "pdf_count": metadata["pdf_count"],
        "manifest_rows": metadata["manifest_rows"],
        "failed_manifest_rows": metadata["failed_manifest_rows"],
        "assets": [str(p) for p in outputs],
        "asset_bytes": [p.stat().st_size for p in outputs],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
