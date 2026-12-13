#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare the official source CSV scope with downloaded, parsed, and website-exported papers.

This audit intentionally uses the same default filters as exam_pipeline.py:
subject=法學知識與英文, type=測驗題. It does not claim coverage of all subjects.
"""
import csv
import glob
import json
import os
import urllib.parse
from collections import defaultdict

SOURCE_CSV = "ExamQandA_Csv.csv"
WORK = "work"
PAPERS_DIR = os.path.join(WORK, "output", "papers")
MANIFEST_PATH = os.path.join(WORK, "manifest.csv")
SITE_INDEX = os.path.join("site", "data", "index.json")
EXCLUDED_PATH = os.path.join("site", "excluded.csv")
OUT = os.path.join(WORK, "output", "coverage")
SUBJECT_FILTER = "法學知識與英文"
TYPE_FILTER = "測驗題"


def read_source_rows():
    rows = []
    with open(SOURCE_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            subject = row["科目全名"].split("（", 1)[0].split("(", 1)[0].strip()
            if subject == SUBJECT_FILTER and row["試題型態"] == TYPE_FILTER and row["測驗式試題答案網址"]:
                rows.append(row)
    return rows


def read_manifest():
    result = {}
    if os.path.exists(MANIFEST_PATH):
        with open(MANIFEST_PATH, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                result[row["url"]] = row
    return result


def read_index():
    if not os.path.exists(SITE_INDEX):
        return {}
    with open(SITE_INDEX, encoding="utf-8") as f:
        return {item["k"]: item for item in json.load(f)}


def read_excluded():
    result = defaultdict(int)
    if os.path.exists(EXCLUDED_PATH):
        with open(EXCLUDED_PATH, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                result[row["paper"]] += 1
    return result


def local_pdf_exists(url):
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    code = (query.get("code") or [""])[0]
    category = (query.get("c") or [""])[0]
    session = (query.get("s") or [""])[0]
    file_type = (query.get("t") or [""])[0]
    path = os.path.join(WORK, "pdf", f"{code}_{category}_{session}_{file_type}.pdf")
    return bool(code and category and session and file_type and os.path.isfile(path))


def main():
    os.makedirs(OUT, exist_ok=True)
    source_rows = read_source_rows()
    groups = defaultdict(list)
    for row in source_rows:
        query = urllib.parse.parse_qs(urllib.parse.urlparse(row["試題網址"]).query)
        code = (query.get("code") or [""])[0]
        session = (query.get("s") or [""])[0]
        if code and session:
            groups[f"{code}_{session}"].append(row)

    manifest = read_manifest()
    site_index = read_index()
    excluded = read_excluded()
    paper_paths = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(PAPERS_DIR, "*.json"))}

    paper_rows = []
    subject_rows = []
    year_data = defaultdict(lambda: {
        "source_papers": 0, "downloaded_papers": 0, "parsed_papers": 0,
        "website_papers": 0, "parsed_questions": 0, "website_questions": 0,
        "excluded_questions": 0
    })

    for key in sorted(groups):
        rows = groups[key]
        first = rows[0]
        code = key.rsplit("_", 1)[0]
        year = first.get("考試年度", "")
        question_url = first["試題網址"]
        answer_url = first["測驗式試題答案網址"]
        q_manifest = manifest.get(question_url, {})
        a_manifest = manifest.get(answer_url, {})
        q_exists = local_pdf_exists(question_url)
        a_exists = local_pdf_exists(answer_url)
        downloaded = q_manifest.get("status") == "ok" and a_manifest.get("status") == "ok" and q_exists and a_exists
        paper_path = paper_paths.get(key)
        parsed_questions = 0
        meta = {}
        if paper_path:
            with open(paper_path, encoding="utf-8") as f:
                parsed = json.load(f)
            meta = parsed.get("meta", {})
            parsed_questions = len(parsed.get("questions", []))
        site_item = site_index.get(key)
        website_questions = int(site_item.get("n", 0)) if site_item else 0
        website_exported = site_item is not None
        status = ("website_exported" if website_exported else
                  "parsed_not_exported" if paper_path else
                  "downloaded_not_parsed" if downloaded else
                  "download_incomplete" if q_manifest.get("status") == "ok" or a_manifest.get("status") == "ok" else
                  "not_downloaded")

        class_codes = sorted({r.get("類科代碼", "") for r in rows if r.get("類科代碼")})
        class_names = sorted({r.get("類科組別", "") for r in rows if r.get("類科組別")})
        exam_name = meta.get("exam") or first.get("考試名稱", "")
        level = meta.get("level") or first.get("等級分類", "")
        subject = first.get("科目全名", "")
        item = {
            "paper_key": key, "year": year, "exam_code": code,
            "exam_name": exam_name, "level": level,
            "subject": subject, "class_codes": ";".join(class_codes),
            "class_names": ";".join(class_names), "session": first.get("節次", ""),
            "source_rows": len(rows), "downloaded": downloaded,
            "parsed": bool(paper_path), "parsed_questions": parsed_questions,
            "website_exported": website_exported, "website_questions": website_questions,
            "excluded_questions": excluded.get(key, 0), "status": status,
            "question_pdf_url": question_url, "answer_pdf_url": answer_url
        }
        paper_rows.append(item)
        y = year_data[year]
        y["source_papers"] += 1
        y["downloaded_papers"] += int(downloaded)
        y["parsed_papers"] += int(bool(paper_path))
        y["website_papers"] += int(website_exported)
        y["parsed_questions"] += parsed_questions
        y["website_questions"] += website_questions
        y["excluded_questions"] += excluded.get(key, 0)

        for row in rows:
            subject_rows.append({
                "year": year, "exam_code": code,
                "exam_name": row.get("考試名稱", ""),
                "level": row.get("等級分類", ""),
                "class_code": row.get("類科代碼", ""),
                "class_name": row.get("類科組別", ""),
                "subject": row.get("科目全名", ""),
                "session": row.get("節次", ""), "paper_key": key,
                "parsed": bool(paper_path), "website_exported": website_exported
            })

    def write_csv(path, fieldnames, rows):
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    paper_fields = list(paper_rows[0]) if paper_rows else [
        "paper_key", "year", "exam_code", "exam_name", "level", "subject",
        "class_codes", "class_names", "session", "source_rows", "downloaded",
        "parsed", "parsed_questions", "website_exported", "website_questions",
        "excluded_questions", "status", "question_pdf_url", "answer_pdf_url"
    ]
    write_csv(os.path.join(OUT, "coverage_by_paper.csv"), paper_fields, paper_rows)
    write_csv(os.path.join(OUT, "coverage_by_exam_subject.csv"), [
        "year", "exam_code", "exam_name", "level", "class_code", "class_name",
        "subject", "session", "paper_key", "parsed", "website_exported"
    ], subject_rows)

    year_rows = [{"year": year, **values} for year, values in sorted(year_data.items())]
    write_csv(os.path.join(OUT, "coverage_by_year.csv"), [
        "year", "source_papers", "downloaded_papers", "parsed_papers",
        "website_papers", "parsed_questions", "website_questions", "excluded_questions"
    ], year_rows)

    statuses = defaultdict(int)
    for row in paper_rows:
        statuses[row["status"]] += 1
    years = sorted(year_data)
    summary = {
        "scope": {"source_csv": SOURCE_CSV, "subject_filter": SUBJECT_FILTER,
                  "question_type_filter": TYPE_FILTER,
                  "note": "Coverage is limited to rows matching these exact pipeline filters; it is not all exams or all subjects."},
        "source_rows": len(source_rows),
        "source_papers": len(groups),
        "year_range": [years[0], years[-1]] if years else [],
        "year_count": len(years),
        "downloaded_papers": sum(1 for r in paper_rows if r["downloaded"]),
        "parsed_papers": sum(1 for r in paper_rows if r["parsed"]),
        "website_papers": sum(1 for r in paper_rows if r["website_exported"]),
        "parsed_questions": sum(r["parsed_questions"] for r in paper_rows),
        "website_questions": sum(r["website_questions"] for r in paper_rows),
        "excluded_questions": sum(r["excluded_questions"] for r in paper_rows),
        "status_counts": dict(sorted(statuses.items())),
        "years": year_rows,
        "limitations": [
            "The source CSV defines the comparison universe; it does not prove that the source dataset itself contains every exam administered.",
            "The parser groups source rows by exam code and session, matching exam_pipeline.py behavior.",
            "A paper is considered downloaded only when both manifest records are ok and both local PDFs exist.",
            "Website question counts exclude questions intentionally listed in site/excluded.csv."
        ]
    }
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("years", "limitations")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
