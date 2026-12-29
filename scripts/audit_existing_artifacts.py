#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare existing parsed artifacts with the checked-in official MOEX inventory.
This audit never downloads PDFs and never runs the parser.
"""
import csv
import glob
import json
import os
import sys
from collections import defaultdict

# Running a script from scripts/ puts that directory, not the repository root,
# on sys.path. The pipeline module lives at the repository root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from exam_pipeline import read_csv, group_rows

ARTIFACT_ROOT = "artifacts"
REPORT_DIR = "audit-report"


def read_manifest(path):
    rows = {}
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rows[row.get("url", "")] = row
    return rows


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    source_rows = read_csv("ExamQandA_Csv.csv", "all", "測驗題")
    source_groups = group_rows(source_rows)
    source_by_year = defaultdict(list)
    for key, rows in source_groups.items():
        year = str(rows[0].get("考試年度", "")).strip()
        source_by_year[year].append((key, rows))

    artifact_dirs = sorted(glob.glob(os.path.join(ARTIFACT_ROOT, "year-*")))
    artifact_years = {os.path.basename(p).split("-", 1)[1] for p in artifact_dirs}
    expected_years = {str(y) for y in range(101, 116)}
    if artifact_years != expected_years:
        raise SystemExit(
            "年度成果不完整：缺少 " + ",".join(sorted(expected_years-artifact_years))
            + "；多出 " + ",".join(sorted(artifact_years-expected_years))
        )

    manifests = {}
    parsed_files = set()
    for folder in artifact_dirs:
        year = os.path.basename(folder).split("-", 1)[1]
        for url, row in read_manifest(os.path.join(folder, "manifest.csv")).items():
            manifests[url] = row
        paper_dir = os.path.join(folder, "output", "papers")
        if os.path.isdir(paper_dir):
            for path in glob.glob(os.path.join(paper_dir, "*.json")):
                parsed_files.add(os.path.basename(path)[:-5])

    detail = []
    status_counts = defaultdict(int)
    missing_parses = []
    for year in sorted(expected_years, key=int):
        for key, rows in sorted(source_by_year.get(year, [])):
            q_url = rows[0].get("試題網址", "")
            a_url = rows[0].get("測驗式試題答案網址", "")
            # If a pair is represented by multiple class rows, URLs are identical by key.
            q_status = manifests.get(q_url, {}).get("status", "missing")
            a_status = manifests.get(a_url, {}).get("status", "missing")
            q_hash = manifests.get(q_url, {}).get("sha256", "")
            a_hash = manifests.get(a_url, {}).get("sha256", "")
            parsed = key in parsed_files
            downloaded = q_status == "ok" and a_status == "ok" and bool(q_hash) and bool(a_hash)
            if not a_url:
                status = "missing_answer_url"
            elif parsed and downloaded:
                status = "complete"
            elif parsed and not downloaded:
                status = "parsed_but_source_manifest_incomplete"
            elif downloaded and not parsed:
                status = "downloaded_but_not_parsed"
            elif q_status == "failed" or a_status == "failed":
                status = "download_failed"
            else:
                status = "missing_download_and_parse"
            status_counts[status] += 1
            if status != "complete":
                missing_parses.append(key)
            detail.append({
                "year": year, "paper_key": key,
                "exam": rows[0].get("考試名稱", ""),
                "level": rows[0].get("等級分類", ""),
                "class_codes": ";".join(sorted({r.get("類科代碼", "") for r in rows})),
                "class_names": ";".join(sorted({r.get("類科組別", "") for r in rows})),
                "subjects": ";".join(sorted({r.get("科目全名", "") for r in rows})),
                "question_url": q_url, "answer_url": a_url,
                "question_download_status": q_status,
                "answer_download_status": a_status,
                "question_sha256_present": bool(q_hash),
                "answer_sha256_present": bool(a_hash),
                "parsed_json_present": parsed, "status": status,
            })

    expected_keys = {key for key, _ in source_groups.items()}
    extra_parses = sorted(parsed_files - expected_keys)
    fields = list(detail[0]) if detail else []
    with open(os.path.join(REPORT_DIR, "paper_comparison.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(detail)

    summary = {
        "source_rows": len(source_rows),
        "official_source_paper_pairs": len(source_groups),
        "existing_parsed_json_files": len(parsed_files),
        "complete_pairs": status_counts["complete"],
        "status_counts": dict(sorted(status_counts.items())),
        "missing_or_incomplete_paper_keys": missing_parses,
        "extra_parsed_json_keys": extra_parses,
        "note": "Read-only audit: no PDF download, no parsing, no changes to existing question data."
    }
    with open(os.path.join(REPORT_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
