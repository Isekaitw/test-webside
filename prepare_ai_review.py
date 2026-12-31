#!/usr/bin/env python3
"""Prepare AI-review and human-confirmation queues from parser v0.2 output.

Reads work/output/papers/*.json plus manual_fixes.json and site audit CSVs.
Does not modify parser output, website data, or manual_fixes.json.
"""
from __future__ import annotations

import csv
import gzip
import json
import shutil
from collections import Counter
from pathlib import Path

from exam_pipeline import parse_url

ROOT = Path(__file__).resolve().parent
PAPERS_DIR = ROOT / "work" / "output" / "papers"
OUT_DIR = ROOT / "work" / "output" / "ai_review"
FIXES_PATH = ROOT / "manual_fixes.json"
EXCLUDED_PATH = ROOT / "site" / "excluded.csv"
LONG_STEMS_PATH = ROOT / "site" / "check_long_stems.csv"

def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))

def read_csv(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path: Path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fixes = read_json(FIXES_PATH, {})
    excluded_rows = read_csv(EXCLUDED_PATH)
    long_rows = read_csv(LONG_STEMS_PATH)
    excluded_map = {(r["paper"], str(r["question"])): r for r in excluded_rows}
    long_map = {(r["paper"], str(r["question"])): r for r in long_rows}

    records = []
    question_counts = Counter()
    flag_counts = Counter()
    paper_issue_records = []
    matched_fix_keys = set()

    for path in sorted(PAPERS_DIR.glob("*.json")):
        paper = read_json(path, {})
        meta = paper.get("meta", {})
        key = meta.get("key") or path.stem
        paper_flags = paper.get("paper_flags", []) or []
        # Manual-fix keys historically use CODE_SESSION#QUESTION. A merged
        # content paper may have several official source aliases, so derive
        # every legacy alias from this paper's own source metadata.
        legacy_keys = set()
        source_rows = meta.get("sources") or []
        for source in source_rows:
            source_url = source.get("question_url", "")
            if source_url:
                code, _category, session, _kind = parse_url(source_url)
                if code and session:
                    legacy_keys.add(f"{code}_{session}")
        if not legacy_keys and meta.get("question_url"):
            code, _category, session, _kind = parse_url(meta.get("question_url", ""))
            if code and session:
                legacy_keys.add(f"{code}_{session}")
        for pf in paper_flags:
            paper_issue_records.append({
                "record_type": "paper_issue",
                "paper": key,
                "question": "",
                "severity": "人工確認",
                "classification": "paper_level",
                "flags": [pf],
                "paper_flags": paper_flags,
                "stem": "",
                "options": [],
                "answer": "",
                "accepted_answers": [],
                "passage": "",
                "manual_fix_exists": False,
                "manual_fix": None,
                "excluded_reason": "",
                "long_stem": None,
                "exam": meta.get("exam", ""),
                "level": meta.get("level", ""),
                "year": meta.get("year", ""),
                "subject": meta.get("subject", ""),
                "parser_version": paper.get("parser_version", ""),
                "question_pdf_url": meta.get("question_url", ""),
                "answer_pdf_url": meta.get("answer_url", ""),
                "question_pdf_sha256": meta.get("question_sha256", ""),
                "answer_pdf_sha256": meta.get("answer_sha256", ""),
                "ai_task": "檢查整份試卷版面警示，找出受影響題號；不可自行猜補。",
            })

        for q in paper.get("questions", []):
            n = str(q.get("n", ""))
            qkey = f"{key}#{n}"
            flags = q.get("flags", []) or []
            hard = [x for x in flags if x.startswith("HARD")]
            soft = [x for x in flags if x.startswith("SOFT")]
            excluded = excluded_map.get((key, n))
            long_stem = long_map.get((key, n))
            fix_key = next(
                (
                    candidate
                    for candidate in [qkey] + [f"{legacy}#{n}" for legacy in sorted(legacy_keys)]
                    if candidate in fixes
                ),
                None,
            )
            fix = fixes.get(fix_key) if fix_key else None
            if fix_key:
                matched_fix_keys.add(fix_key)
            if not (flags or excluded or long_stem or fix):
                continue

            if hard and soft:
                severity, classification = "AI檢查後人工確認", "hard_and_soft"
            elif hard or excluded or long_stem:
                severity, classification = "人工確認優先", "human_confirmation"
            elif soft:
                severity, classification = "AI檢查", "ai_review"
            else:
                severity, classification = "人工確認（已有修正待核對）", "manual_fix_verification"

            task_parts = []
            if hard:
                task_parts.append("檢查解析結構及原始 PDF，列出無法確認的欄位")
            if soft:
                task_parts.append("判斷提醒是否合理，勿因旗標本身推定解析錯誤")
            if fix:
                task_parts.append("逐欄對照 manual_fixes 修正與原始 PDF")
            if excluded:
                task_parts.append("判斷排除原因是否成立；未核實前不可自動納入網站")
            if long_stem:
                task_parts.append("檢查題幹是否混入 passage 或相鄰題目內容")
            if not task_parts:
                task_parts.append("檢查題目資料完整性與原始 PDF 一致性")

            rec = {
                "record_type": "question",
                "paper": key,
                "question": q.get("n"),
                "severity": severity,
                "classification": classification,
                "flags": flags,
                "paper_flags": paper_flags,
                "stem": q.get("stem", ""),
                "options": q.get("options", []),
                "labels": q.get("labels", []),
                "answer": q.get("answer", ""),
                "accepted_answers": q.get("accepted_answers", []),
                "passage": q.get("passage", ""),
                "method": q.get("method", ""),
                "manual_fix_exists": bool(fix),
                "manual_fix_key": fix_key or "",
                "manual_fix": fix,
                "excluded_reason": excluded.get("reason", "") if excluded else "",
                "long_stem": long_stem,
                "exam": meta.get("exam", ""),
                "level": meta.get("level", ""),
                "year": meta.get("year", ""),
                "subject": meta.get("subject", ""),
                "parser_version": paper.get("parser_version", ""),
                "question_pdf_url": meta.get("question_url", ""),
                "answer_pdf_url": meta.get("answer_url", ""),
                "question_pdf_sha256": meta.get("question_sha256", ""),
                "answer_pdf_sha256": meta.get("answer_sha256", ""),
                "ai_task": "；".join(task_parts),
            }
            records.append(rec)
            question_counts[classification] += 1
            for flag in flags:
                flag_counts[flag] += 1

    # Include excluded rows that did not appear in parser question JSON.
    known = {(r["paper"], str(r["question"])) for r in records}
    for (paper_key, qn), row in excluded_map.items():
        if (paper_key, qn) not in known:
            records.append({
                "record_type": "excluded_question",
                "paper": paper_key,
                "question": int(qn) if qn.isdigit() else qn,
                "severity": "人工確認優先",
                "classification": "human_confirmation",
                "flags": [],
                "paper_flags": [],
                "stem": "",
                "options": [],
                "answer": "",
                "accepted_answers": [],
                "passage": "",
                "manual_fix_exists": False,
                "manual_fix": None,
                "excluded_reason": row.get("reason", ""),
                "long_stem": None,
                "exam": "",
                "level": "",
                "year": "",
                "subject": "",
                "parser_version": "0.2",
                "question_pdf_url": "",
                "answer_pdf_url": "",
                "question_pdf_sha256": "",
                "answer_pdf_sha256": "",
                "ai_task": "從原始 PDF 重新確認題目、選項與官方答案；不可直接取消排除。",
            })

    all_records = records + paper_issue_records
    with (OUT_DIR / "ai_review.jsonl").open("w", encoding="utf-8") as f:
        for rec in all_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    csv_fields = [
        "record_type", "paper", "question", "severity", "classification",
        "flags", "paper_flags", "stem", "options", "passage", "answer",
        "accepted_answers", "manual_fix_exists", "manual_fix_key", "manual_fix", "excluded_reason",
        "long_stem", "exam", "level", "year", "question_pdf_url", "answer_pdf_url",
        "ai_task"
    ]
    flattened = []
    for r in all_records:
        x = dict(r)
        for field in ("flags", "paper_flags", "options", "accepted_answers", "manual_fix", "long_stem"):
            x[field] = json.dumps(x.get(field), ensure_ascii=False) if x.get(field) is not None else ""
        flattened.append(x)
    write_csv(OUT_DIR / "ai_review.csv", flattened, csv_fields)
    human_rows = [
        x for x in flattened
        if x["classification"] in (
            "human_confirmation", "hard_and_soft", "manual_fix_verification", "paper_level"
        ) or x["manual_fix_exists"]
    ]
    ai_only_rows = [
        x for x in flattened
        if x["classification"] == "ai_review" and not x["manual_fix_exists"]
    ]

    # Fail loudly if a manual fix or excluded question silently disappears.
    record_keys = {
        (str(x.get("paper", "")), str(x.get("question", "")))
        for x in all_records if x.get("question") not in (None, "")
    }
    missing_fix_keys = sorted(set(fixes) - matched_fix_keys)
    missing_excluded_keys = sorted(set(excluded_map) - record_keys)
    human_fix_keys = {
        x.get("manual_fix_key", "")
        for x in human_rows
        if x.get("manual_fix_exists") and x.get("manual_fix_key")
    }
    missing_human_fix_keys = sorted(set(fixes) - human_fix_keys)
    if missing_fix_keys or missing_excluded_keys or missing_human_fix_keys:
        raise RuntimeError(
            "AI review package validation failed: "
            f"missing_fix_keys={missing_fix_keys}; "
            f"missing_excluded_keys={missing_excluded_keys}; "
            f"missing_human_fix_keys={missing_human_fix_keys}"
        )

    write_csv(OUT_DIR / "human_confirmation.csv", human_rows, csv_fields)
    write_csv(OUT_DIR / "ai_only_review.csv", ai_only_rows, csv_fields)
    write_csv(OUT_DIR / "excluded_review.csv",
              [x for x in flattened if x["record_type"] == "excluded_question" or x["excluded_reason"]],
              csv_fields)

    # Keep the human-readable working files locally, but publish compressed
    # copies. The full JSONL/CSV files contain repeated passage text and can
    # exceed GitHub's 100 MB single-file limit when committed uncompressed.
    compressed_files = [
        "ai_review.jsonl",
        "ai_review.csv",
        "ai_only_review.csv",
        "human_confirmation.csv",
        "excluded_review.csv",
    ]
    for filename in compressed_files:
        source = OUT_DIR / filename
        target = OUT_DIR / f"{filename}.gz"
        with source.open("rb") as src, gzip.open(target, "wb", compresslevel=9) as dst:
            shutil.copyfileobj(src, dst)

    summary = {
        "parser_version": "0.2",
        "flagged_or_special_question_records": len(records),
        "paper_level_issue_records": len(paper_issue_records),
        "classification_counts": dict(question_counts),
        "flag_occurrences": dict(flag_counts),
        "excluded_records": len(excluded_map),
        "excluded_records_in_review_package": sum(1 for x in records if x.get("excluded_reason")),
        "manual_fix_records": sum(1 for x in records if x["manual_fix_exists"]),
        "manual_fix_records_in_human_confirmation": sum(
            1 for x in human_rows if x.get("manual_fix_exists")
        ),
        "human_confirmation_csv_records": len(human_rows),
        "ai_only_csv_records": len(ai_only_rows),
        "long_stem_records": sum(1 for x in records if x["long_stem"]),
        "validation": {
            "all_manual_fixes_in_review_package": not missing_fix_keys,
            "all_manual_fixes_in_human_confirmation": not missing_human_fix_keys,
            "all_excluded_questions_in_review_package": not missing_excluded_keys,
        },
        "files": [
            "ai_review.jsonl.gz",
            "ai_review.csv.gz",
            "ai_only_review.csv.gz",
            "human_confirmation.csv.gz",
            "excluded_review.csv.gz",
            "summary.json",
            "README_AI_REVIEW.md",
            "AI_REVIEW_PROMPT.md",
        ],
        "important": "AI output is advisory only. Never overwrite parser JSON, website data, or manual_fixes.json automatically."
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
