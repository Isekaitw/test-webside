#!/usr/bin/env python3
"""Emit sanitized PDF line geometry and parser-shape diagnostics for one source PDF.

Question text is deliberately omitted. The report contains only coordinates,
line lengths, leading question numbers, option-marker codes, and parsed counts.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pdfplumber

# Running a script from scripts/ places that directory first on sys.path.
# Add the repository root so the parser module is importable in Actions and locally.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_pipeline as ep


def resolve_pdf_from_manifest(work: Path, manifest: Path, code: str, category: str, session: str, file_type: str, question: str) -> Path:
    matches = []
    with manifest.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            query = parse_qs(urlparse(row.get("url", "")).query)
            values = {
                "code": (query.get("code") or [""])[0],
                "category": (query.get("c") or [""])[0],
                "session": (query.get("s") or [""])[0],
                "file_type": (query.get("t") or [""])[0],
                "question": (query.get("q") or [""])[0],
            }
            if values == {
                "code": code,
                "category": category,
                "session": session,
                "file_type": file_type,
                "question": question,
            }:
                matches.append(work / "pdf" / row["file"])

    unique = list(dict.fromkeys(matches))
    if len(unique) != 1:
        raise FileNotFoundError(
            f"Expected one archived PDF for {code}/{category}/{session}/{file_type}; found {len(unique)}."
        )
    if not unique[0].is_file():
        raise FileNotFoundError(f"Restored PDF is missing: {unique[0]}")
    return unique[0]


def inspect_pdf(path: Path) -> dict:
    pages = []
    with pdfplumber.open(path) as pdf:
        for page_number, page in enumerate(pdf.pages, 1):
            words = page.extract_words(x_tolerance=1.5)
            for image in page.images:
                width = image["x1"] - image["x0"]
                height = image["bottom"] - image["top"]
                if 8 <= width <= 40 and 6 <= height <= 20:
                    words.append({
                        "text": "\ue1ff",
                        "x0": image["x0"],
                        "x1": image["x1"],
                        "top": image["top"],
                        "bottom": image["bottom"],
                    })

            lines = []
            for line in ep.cluster_lines(words):
                raw = "".join(word["text"] for word in line)
                if "代號：" in raw or "頁次：" in raw:
                    continue
                lines.append(line)

            right_edge = max((line[-1]["x1"] for line in lines), default=0)
            output_lines = []
            for line_number, line in enumerate(lines, 1):
                text = ep.join_line(line)
                match = re.match(r"^(\d{1,3})(?!\d)[\x00 ]?(.*)$", text)
                markers = [f"U+{ord(ch):04X}" for ch in text if ch in ep.MKALL]
                output_lines.append({
                    "line": line_number,
                    "x0": round(line[0]["x0"], 2),
                    "x1": round(line[-1]["x1"], 2),
                    "top": round(line[0]["top"], 2),
                    "bottom": round(line[-1]["bottom"], 2),
                    "right_edge": round(right_edge, 2),
                    "wrapped": line[-1]["x1"] >= right_edge - 18,
                    "leading_number": int(match.group(1)) if match else None,
                    "leading_number_x0": round(line[0]["x0"], 2) if match else None,
                    "marker_codes": markers,
                    "text_length": len(text),
                    "has_gap_marker": "\x00" in text,
                })
            pages.append({"page": page_number, "lines": output_lines})

    parsed, expected, _ = ep.parse_exam(str(path))
    questions = []
    for number, question in sorted(parsed.items()):
        options = question.get("options", [])
        questions.append({
            "number": number,
            "stem_empty": not bool(question.get("stem", "").strip()),
            "stem_length": len(question.get("stem", "")),
            "passage_length": len(question.get("passage", "")),
            "option_count": len(options),
            "option_lengths": [len(option) for option in options],
            "flags": question.get("flags", []),
        })

    return {
        "source_file": path.name,
        "page_count": len(pages),
        "expected_questions": expected,
        "parsed_questions": len(parsed),
        "summary": {
            "empty_stems": sum(item["stem_empty"] for item in questions),
            "questions_with_passage": sum(item["passage_length"] > 0 for item in questions),
            "no_block": sum("HARD:no_block" in item["flags"] for item in questions),
            "passage_without_header": sum("SOFT:passage_without_header" in item["flags"] for item in questions),
            "options_with_length_over_60": sum(
                any(length > 60 for length in item["option_lengths"]) for item in questions
            ),
        },
        "pages": pages,
        "questions": questions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--work", type=Path, default=Path("work"))
    parser.add_argument("--manifest", type=Path, default=Path("work/manifest.csv"))
    parser.add_argument("--code")
    parser.add_argument("--category")
    parser.add_argument("--session")
    parser.add_argument("--file-type", default="Q")
    parser.add_argument("--question", default="1")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.pdf:
        pdf_path = args.pdf
    else:
        required = (args.code, args.category, args.session)
        if not all(required):
            parser.error("provide --pdf or all of --code, --category and --session")
        pdf_path = resolve_pdf_from_manifest(
            args.work, args.manifest, args.code, args.category,
            args.session, args.file_type, args.question,
        )
    report = inspect_pdf(pdf_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
