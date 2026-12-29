#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit official source coverage by subject, year, download, parse, and site export.

Default scope is every subject whose source row is a multiple-choice test. This is
an inventory of the supplied MOEX CSV, not proof that the CSV itself lists every
exam ever administered.
"""
import argparse
import csv
import glob
import json
import os
import urllib.parse
from collections import defaultdict
from exam_pipeline import paper_key_for_row

DEFAULT_CSV = "ExamQandA_Csv.csv"
DEFAULT_WORK = "work"
DEFAULT_SITE_DATA = os.path.join("site", "data")


def normalize_subject(value):
    return (value or "").strip()


def select_source_rows(rows, subject_filter="all", type_filter="測驗題"):
    """Filter CSV rows; keep rows without an answer URL so missing sources are visible."""
    from source_exclusions import excluded_url_pairs
    excluded_pairs = excluded_url_pairs()
    all_subjects = str(subject_filter).strip().lower() in ("all", "*")
    selected = []
    for row in rows:
        subject = normalize_subject(row.get("科目全名", ""))
        base_subject = subject.split("（", 1)[0].split("(", 1)[0].strip()
        matches_subject = all_subjects or base_subject == subject_filter
        matches_type = row.get("試題型態", "") == type_filter
        pair = (row.get("試題網址", ""), row.get("測驗式試題答案網址", ""))
        if matches_subject and matches_type and row.get("試題網址") and pair not in excluded_pairs:
            selected.append(row)
    return selected


def read_source_rows(path, subject_filter="all", type_filter="測驗題"):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return select_source_rows(csv.DictReader(f), subject_filter, type_filter)


def source_paper_key(row):
    return paper_key_for_row(row)


def group_source_rows(rows):
    groups = defaultdict(list)
    for row in rows:
        key = source_paper_key(row)
        if key:
            groups[key].append(row)
    return dict(sorted(groups.items()))


def read_manifest(path):
    result = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                result[row["url"]] = row
    return result


def read_index(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {item["k"]: item for item in json.load(f)}


def read_excluded(path):
    result = defaultdict(int)
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                result[row["paper"]] += 1
    return result


def local_pdf_exists(url, work_dir):
    if not url:
        return False
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    code = (query.get("code") or [""])[0]
    category = (query.get("c") or [""])[0]
    session = (query.get("s") or [""])[0]
    file_type = (query.get("t") or [""])[0]
    if not all((code, category, session, file_type)):
        return False
    path = os.path.join(work_dir, "pdf", f"{code}_{category}_{session}_{file_type}.pdf")
    return os.path.isfile(path)


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_audit(source_rows, groups, manifest, site_index, paper_paths, excluded, work_dir,
                subject_filter="all", type_filter="測驗題"):
    paper_rows = []
    source_detail_rows = []
    year_data = defaultdict(lambda: {
        "source_papers": 0, "eligible_papers": 0, "downloaded_papers": 0,
        "parsed_papers": 0, "website_papers": 0, "parsed_questions": 0,
        "website_questions": 0, "excluded_questions": 0
    })
    subject_data = defaultdict(lambda: {
        "source_papers": 0, "eligible_papers": 0, "downloaded_papers": 0,
        "parsed_papers": 0, "website_papers": 0, "parsed_questions": 0,
        "website_questions": 0, "missing_answer_papers": 0
    })

    for key, rows in groups.items():
        # Prefer a row with a standard-answer URL when class rows share the same PDF.
        first = next((r for r in rows if r.get("測驗式試題答案網址")), rows[0])
        year = first.get("考試年度", "")
        question_url = first.get("試題網址", "")
        answer_url = first.get("測驗式試題答案網址", "")
        q_manifest = manifest.get(question_url, {})
        a_manifest = manifest.get(answer_url, {}) if answer_url else {}
        eligible = bool(answer_url)
        # The consolidated workflow intentionally keeps source PDFs in temporary
        # Actions workspaces, not in Git. A successful manifest hash is the durable
        # evidence that both source files were downloaded and validated as PDFs.
        downloaded = bool(eligible and q_manifest.get("status") == "ok"
                          and a_manifest.get("status") == "ok")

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

        if not eligible:
            status = "missing_answer_source"
        elif website_exported:
            status = "website_exported"
        elif paper_path:
            status = "parsed_not_exported"
        elif downloaded:
            status = "downloaded_not_parsed"
        elif q_manifest.get("status") == "ok" or a_manifest.get("status") == "ok":
            status = "download_incomplete"
        else:
            status = "not_downloaded"

        class_codes = sorted({r.get("類科代碼", "") for r in rows if r.get("類科代碼")})
        class_names = sorted({r.get("類科組別", "") for r in rows if r.get("類科組別")})
        subjects = sorted({normalize_subject(r.get("科目全名", "")) for r in rows
                           if normalize_subject(r.get("科目全名", ""))})
        exam_name = meta.get("exam") or first.get("考試名稱", "")
        level = meta.get("level") or first.get("等級分類", "")
        subject_names = ";".join(subjects)
        paper_rows.append({
            "paper_key": key, "year": year, "exam_code": first.get("考試代碼", ""),
            "exam_name": exam_name, "level": level, "subject": subject_names,
            "class_codes": ";".join(class_codes), "class_names": ";".join(class_names),
            "session": first.get("節次", ""), "source_rows": len(rows),
            "answer_source_available": eligible, "downloaded": downloaded,
            "parsed": bool(paper_path), "parsed_questions": parsed_questions,
            "website_exported": website_exported, "website_questions": website_questions,
            "excluded_questions": excluded.get(key, 0), "status": status,
            "question_pdf_url": question_url, "answer_pdf_url": answer_url
        })

        y = year_data[year]
        y["source_papers"] += 1
        y["eligible_papers"] += int(eligible)
        y["downloaded_papers"] += int(downloaded)
        y["parsed_papers"] += int(bool(paper_path))
        y["website_papers"] += int(website_exported)
        y["parsed_questions"] += parsed_questions
        y["website_questions"] += website_questions
        y["excluded_questions"] += excluded.get(key, 0)

        for subject in subjects:
            s = subject_data[subject]
            s["source_papers"] += 1
            s["eligible_papers"] += int(eligible)
            s["downloaded_papers"] += int(downloaded)
            s["parsed_papers"] += int(bool(paper_path))
            s["website_papers"] += int(website_exported)
            s["parsed_questions"] += parsed_questions
            s["website_questions"] += website_questions
            s["missing_answer_papers"] += int(not eligible)

        for row in rows:
            source_detail_rows.append({
                "year": row.get("考試年度", ""), "exam_code": row.get("考試代碼", ""),
                "exam_name": row.get("考試名稱", ""), "level": row.get("等級分類", ""),
                "class_code": row.get("類科代碼", ""), "class_name": row.get("類科組別", ""),
                "subject": row.get("科目全名", ""), "question_type": row.get("試題型態", ""),
                "session": row.get("節次", ""), "paper_key": key,
                "answer_source_available": bool(row.get("測驗式試題答案網址")),
                "parsed": bool(paper_path), "website_exported": website_exported
            })

    status_counts = defaultdict(int)
    for row in paper_rows:
        status_counts[row["status"]] += 1
    subject_rows = [{"subject": name, **values} for name, values in sorted(subject_data.items())]
    year_rows = [{"year": year, **values} for year, values in sorted(year_data.items())]
    from source_exclusions import load_source_exclusions
    source_exclusion_records = load_source_exclusions()
    summary = {
        "excluded_source_papers": len(source_exclusion_records),
        "source_exclusions": source_exclusion_records,
        "scope": {
            "subject_filter": subject_filter,
            "question_type_filter": type_filter,
            "note": "Coverage is measured against the supplied MOEX CSV. It does not prove that the CSV itself contains every exam ever administered."
        },
        "source_rows": len(source_rows),
        "source_papers": len(paper_rows),
        "subject_count": len(subject_rows),
        "year_range": [year_rows[0]["year"], year_rows[-1]["year"]] if year_rows else [],
        "year_count": len(year_rows),
        "eligible_papers": sum(1 for r in paper_rows if r["answer_source_available"]),
        "missing_answer_source_papers": sum(1 for r in paper_rows if not r["answer_source_available"]),
        "downloaded_papers": sum(1 for r in paper_rows if r["downloaded"]),
        "parsed_papers": sum(1 for r in paper_rows if r["parsed"]),
        "website_papers": sum(1 for r in paper_rows if r["website_exported"]),
        "parsed_questions": sum(r["parsed_questions"] for r in paper_rows),
        "website_questions": sum(r["website_questions"] for r in paper_rows),
        "excluded_questions": sum(r["excluded_questions"] for r in paper_rows),
        "status_counts": dict(sorted(status_counts.items())),
        "subjects": subject_rows,
        "years": year_rows
    }
    return paper_rows, source_detail_rows, subject_rows, year_rows, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", default=DEFAULT_CSV)
    ap.add_argument("--subject", default="all", help="科目名稱或 all（預設 all）")
    ap.add_argument("--type", default="測驗題", help="試題型態；預設只稽核測驗題")
    ap.add_argument("--work", default=DEFAULT_WORK)
    ap.add_argument("--site-data", default=DEFAULT_SITE_DATA)
    ap.add_argument("--output", default=None, help="報表目錄；預設 work/output/coverage")
    args = ap.parse_args()

    source_rows = read_source_rows(args.csv, args.subject, args.type)
    groups = group_source_rows(source_rows)
    manifest = read_manifest(os.path.join(args.work, "manifest.csv"))
    site_index = read_index(os.path.join(args.site_data, "index.json"))
    excluded = read_excluded(os.path.join(os.path.dirname(args.site_data), "excluded.csv"))
    paper_paths = {
        os.path.basename(path)[:-5]: path
        for path in glob.glob(os.path.join(args.work, "output", "papers", "*.json"))
    }

    paper_rows, detail_rows, subject_rows, year_rows, summary = build_audit(
        source_rows, groups, manifest, site_index, paper_paths, excluded, args.work,
        args.subject, args.type
    )
    output = args.output or os.path.join(args.work, "output", "coverage")
    write_csv(os.path.join(output, "coverage_by_paper.csv"), list(paper_rows[0]) if paper_rows else [
        "paper_key", "year", "exam_code", "exam_name", "level", "subject", "class_codes",
        "class_names", "session", "source_rows", "answer_source_available", "downloaded",
        "parsed", "parsed_questions", "website_exported", "website_questions",
        "excluded_questions", "status", "question_pdf_url", "answer_pdf_url"
    ], paper_rows)
    write_csv(os.path.join(output, "coverage_by_exam_subject.csv"), [
        "year", "exam_code", "exam_name", "level", "class_code", "class_name",
        "subject", "question_type", "session", "paper_key", "answer_source_available",
        "parsed", "website_exported"
    ], detail_rows)
    write_csv(os.path.join(output, "coverage_by_subject.csv"), [
        "subject", "source_papers", "eligible_papers", "downloaded_papers",
        "parsed_papers", "website_papers", "parsed_questions", "website_questions",
        "missing_answer_papers"
    ], subject_rows)
    write_csv(os.path.join(output, "coverage_by_year.csv"), [
        "year", "source_papers", "eligible_papers", "downloaded_papers",
        "parsed_papers", "website_papers", "parsed_questions", "website_questions",
        "excluded_questions"
    ], year_rows)
    with open(os.path.join(output, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    printable = {k: v for k, v in summary.items() if k not in ("subjects", "years")}
    print(json.dumps(printable, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
