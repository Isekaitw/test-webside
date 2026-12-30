#!/usr/bin/env python3
"""Create year-scoped archives with one stored PDF per SHA-256 and every URL mapping retained."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import urllib.parse
import zipfile

MAX_ASSET_BYTES = 1_800_000_000


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def source_year(url):
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    code = (query.get("code") or [""])[0]
    return code[:3] if len(code) >= 3 else ""


def manifest_pdf_path(pdf_dir, row):
    relative = row.get("file", "")
    if not relative:
        raise RuntimeError(f"Manifest row has no PDF path: {row.get('url')}")
    path = (pdf_dir / relative).resolve()
    if pdf_dir.resolve() not in path.parents:
        raise RuntimeError(f"Manifest PDF path escapes archive directory: {relative}")
    return path


def build_archive(work, year, output_dir, max_asset_bytes=MAX_ASSET_BYTES):
    work = Path(work)
    pdf_dir = work / "pdf"
    manifest_path = work / "manifest.csv"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    with manifest_path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if source_year(r.get("url", "")) == str(year)]
    if not rows:
        raise RuntimeError(f"No manifest rows found for ROC year {year}")

    good = [r for r in rows if r.get("status") == "ok"]
    missing = []
    unique_files = {}
    for row in good:
        path = manifest_pdf_path(pdf_dir, row)
        if not path.is_file():
            missing.append(row["file"])
            continue
        actual = sha256(path)
        if row.get("sha256") and actual != row["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch: {path}")
        with path.open("rb") as f:
            if f.read(4) != b"%PDF":
                raise RuntimeError(f"Not a PDF: {path}")
        canonical_name = f"sha256/{actual}.pdf"
        unique_files.setdefault(actual, (path, canonical_name))
        # Every source URL remains in the manifest but points to the shared content object.
        row["file"] = canonical_name
        row["sha256"] = actual
        row["bytes"] = str(path.stat().st_size)
    if missing:
        raise RuntimeError(f"{len(missing)} manifest-success PDFs are missing: {missing[:10]}")
    if not unique_files:
        raise RuntimeError(f"No verified PDF files found for ROC {year}")

    metadata = {
        "schema_version": 2,
        "roc_year": str(year),
        "pdf_count": len(unique_files),
        "manifest_rows": len(rows),
        "failed_manifest_rows": sum(1 for r in rows if r.get("status") != "ok"),
        "files": [{"name": name, "sha256": digest, "bytes": path.stat().st_size}
                  for digest, (path, name) in sorted(unique_files.items())],
    }
    manifest_out = output_dir / f"manifest_{year}.csv"
    with manifest_out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    metadata_path = output_dir / f"archive_metadata_{year}.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    zip_path = output_dir / f"source-pdfs-{year}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as z:
        z.write(manifest_out, arcname=f"manifest_{year}.csv")
        z.write(metadata_path, arcname=f"archive_metadata_{year}.json")
        for digest, (path, name) in sorted(unique_files.items()):
            z.write(path, arcname=f"pdf/{name}")

    if zip_path.stat().st_size <= max_asset_bytes:
        outputs = [zip_path]
    else:
        outputs = []
        with zip_path.open("rb") as src:
            index = 1
            while True:
                chunk = src.read(max_asset_bytes)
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
