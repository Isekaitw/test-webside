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
    parsed_records = []
    for folder in artifact_dirs:
        year = os.path.basename(folder).split("-", 1)[1]
        for url, row in read_manifest(os.path.join(folder, "manifest.csv")).items():
            manifests[url] = row
        paper_dir = os.path.join(folder, "output", "papers")
        if os.path.isdir(paper_dir):
            for path in glob.glob(os.path.join(paper_dir, "*.json")):
                try:
                    with open(path, encoding="utf-8") as f:
                        data = json.load(f)
                    meta = data.get("meta", {})
                    parsed_records.append({
                        "key": meta.get("key") or os.path.basename(path)[:-5],
                        "path": path,
                        "question_url": meta.get("question_url", ""),
                        "answer_url": meta.get("answer_url", ""),
                        "data": data,
                    })
                except (OSError, json.JSONDecodeError) as exc:
                    parsed_records.append({
                        "key": os.path.basename(path)[:-5],
                        "path": path,
                        "question_url": "",
                        "answer_url": "",
                        "data": None,
                        "error": str(exc),
                    })

    # Every yearly artifact currently carries copies of some legacy JSONs.
    # Deduplicate archive copies by their embedded paper key before counting records.
    unique_records = {}
    for record in parsed_records:
        key = record["key"]
        if key not in unique_records:
            record["artifact_copy_count"] = 1
            record["artifact_copies_identical"] = True
            unique_records[key] = record
        else:
            first = unique_records[key]["data"] or {}
            other = record["data"] or {}
            same = (
                first.get("questions") == other.get("questions")
                and first.get("expected_count") == other.get("expected_count")
                and first.get("parser_version") == other.get("parser_version")
                and first.get("meta", {}).get("question_url") == other.get("meta", {}).get("question_url")
                and first.get("meta", {}).get("answer_url") == other.get("meta", {}).get("answer_url")
                and first.get("meta", {}).get("question_sha256") == other.get("meta", {}).get("question_sha256")
                and first.get("meta", {}).get("answer_sha256") == other.get("meta", {}).get("answer_sha256")
            )
            unique_records[key]["artifact_copy_count"] += 1
            unique_records[key]["artifact_copies_identical"] = unique_records[key]["artifact_copies_identical"] and same

    parsed_by_urls = defaultdict(list)
    for record in unique_records.values():
        parsed_by_urls[(record["question_url"], record["answer_url"])].append(record)

    official_url_pairs = set()
    detail = []
    status_counts = defaultdict(int)
    missing_parses = []
    duplicate_groups = []
    for year in sorted(expected_years, key=int):
        for key, rows in sorted(source_by_year.get(year, [])):
            q_url = rows[0].get("試題網址", "")
            a_url = rows[0].get("測驗式試題答案網址", "")
            url_pair = (q_url, a_url)
            official_url_pairs.add(url_pair)
            q_status = manifests.get(q_url, {}).get("status", "missing")
            a_status = manifests.get(a_url, {}).get("status", "missing") if a_url else "no_answer_url"
            if q_status == "failed" and a_url and a_status == "missing":
                a_status = "not_attempted_after_question_failure"
            q_hash = manifests.get(q_url, {}).get("sha256", "")
            a_hash = manifests.get(a_url, {}).get("sha256", "") if a_url else ""
            matches = parsed_by_urls.get(url_pair, [])
            parsed = bool(matches)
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

            duplicate_identical = True
            if len(matches) > 1:
                first = matches[0]["data"] or {}
                for other in matches[1:]:
                    other_data = other["data"] or {}
                    if (first.get("questions") != other_data.get("questions")
                        or first.get("expected_count") != other_data.get("expected_count")
                        or first.get("parser_version") != other_data.get("parser_version")
                        or first.get("meta", {}).get("question_sha256") != other_data.get("meta", {}).get("question_sha256")
                        or first.get("meta", {}).get("answer_sha256") != other_data.get("meta", {}).get("answer_sha256")):
                        duplicate_identical = False
                duplicate_groups.append({
                    "paper_key": key,
                    "matching_json_count": len(matches),
                    "json_keys": ";".join(x["key"] for x in matches),
                    "content_identical": duplicate_identical,
                })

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
                "parsed_json_present": parsed,
                "parsed_json_count": len(matches),
                "parsed_json_keys": ";".join(x["key"] for x in matches),
                "duplicate_json_content_identical": duplicate_identical if len(matches) > 1 else "",
                "status": status,
            })

    unmatched_records = [
        record for record in unique_records.values()
        if (record["question_url"], record["answer_url"]) not in official_url_pairs
    ]
    duplicate_json_count = sum(max(0, len(records) - 1) for pair, records in parsed_by_urls.items() if pair in official_url_pairs)
    repeated_archive_copies = len(parsed_records) - len(unique_records)
    unique_papers_with_parsed_json = sum(
        1 for pair in official_url_pairs if parsed_by_urls.get(pair)
    )
    expected_keys = set(source_groups)
    extra_parses = sorted(record["key"] for record in unmatched_records)
    fields = list(detail[0]) if detail else []
    with open(os.path.join(REPORT_DIR, "paper_comparison.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(detail)

    summary = {
        "source_rows": len(source_rows),
        "official_source_paper_pairs": len(source_groups),
        "artifact_json_file_instances": len(parsed_records),
        "unique_parsed_json_records_by_key": len(unique_records),
        "repeated_archive_copies_of_same_key": repeated_archive_copies,
        "unique_official_papers_with_parsed_json": unique_papers_with_parsed_json,
        "duplicate_alias_records_for_official_papers": duplicate_json_count,
        "unmatched_unique_parsed_json_records": len(unmatched_records),
        "artifact_copy_conflicts": [r["key"] for r in unique_records.values() if not r["artifact_copies_identical"]],
        "duplicate_groups": duplicate_groups,
        "complete_pairs": status_counts["complete"],
        "status_counts": dict(sorted(status_counts.items())),
        "missing_or_incomplete_paper_keys": missing_parses,
        "unmatched_unique_parsed_json_keys": extra_parses,
        "note": "Read-only audit: no PDF download, no parsing, no changes to existing question data."
    }
    with open(os.path.join(REPORT_DIR, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
