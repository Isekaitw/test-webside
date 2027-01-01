#!/usr/bin/env python3
"""Emit sanitized PDF line geometry and parser-shape diagnostics for one source PDF.

Question text is deliberately omitted. The report contains only coordinates,
line lengths, leading question numbers, option-marker codes, and parsed counts.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pdfplumber

import exam_pipeline as ep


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
                    "has_gap_marker": "\\x00" in text,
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
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = inspect_pdf(args.pdf)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
