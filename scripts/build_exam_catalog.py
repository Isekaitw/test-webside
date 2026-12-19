#!/usr/bin/env python3
"""Build the website's official exam/grade/class catalog from the MOEX CSV."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CSV = ROOT / "ExamQandA_Csv.csv"
PAPER_INDEX = ROOT / "site" / "data" / "index.json"
OUTPUT = ROOT / "site" / "data" / "exam_catalog.json"

LEVEL_NORMALIZATION = (
    "依考選部「考試及等別」原始名稱正規化同義寫法；原始值保留於 source_levels。"
)


def normalize_exam_level(value: str) -> str:
    """Normalize inconsistent historical labels without losing the raw source label."""
    label = "".join(str(value or "").split())
    if "高考三級" in label:
        return "高考三級"
    if "普通考試" in label:
        return "普通考試"
    if "高員三級" in label:
        return "高員三級"
    if "員級晉高員" in label:
        return "員級晉高員"
    if "佐級晉員級" in label:
        return "佐級晉員級"
    if "員級" in label:
        return "員級考試"
    if "警正" in label:
        return "警正"
    if "薦任" in label:
        return "薦任升官等"
    if "四等" in label:
        return "四等考試"
    if "三等" in label:
        return "三等考試"
    return label


def paper_key_from_row(row: dict[str, str]) -> str | None:
    url = row.get("試題網址", "")
    query = parse_qs(urlparse(url).query)
    code = row.get("考試代碼", "").strip()
    section = (query.get("s") or [""])[0].strip()
    if not code or not section:
        return None
    return f"{code}_{section}"


def build_catalog(root: Path = ROOT) -> dict:
    csv_path = root / "ExamQandA_Csv.csv"
    index_path = root / "site" / "data" / "index.json"
    with index_path.open("r", encoding="utf-8") as handle:
        paper_index = json.load(handle)
    if not isinstance(paper_index, list):
        raise ValueError("site/data/index.json must contain a JSON array")

    raw: dict[str, dict[str, dict]] = defaultdict(dict)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            key = paper_key_from_row(row)
            if not key:
                continue
            level_source = row.get("考試及等別", "").strip()
            class_code = row.get("類科代碼", "").strip()
            class_name = row.get("類科組別", "").strip()
            if not level_source or not class_code or not class_name:
                continue
            level = normalize_exam_level(level_source)
            group = raw[key].setdefault(
                level, {"level": level, "source_levels": set(), "classes": {}}
            )
            group["source_levels"].add(level_source)
            group["classes"][(class_code, class_name)] = {
                "code": class_code,
                "name": class_name,
            }

    keys = [paper.get("k", "") for paper in paper_index]
    if len(keys) != len(set(keys)):
        raise ValueError("site/data/index.json contains duplicate paper keys")

    papers = []
    missing = []
    for key in keys:
        if key not in raw:
            missing.append(key)
            continue
        groups = []
        for level, group in raw[key].items():
            groups.append(
                {
                    "level": level,
                    "source_levels": sorted(group["source_levels"]),
                    "classes": sorted(
                        group["classes"].values(),
                        key=lambda item: (item["name"], item["code"]),
                    ),
                }
            )
        papers.append(
            {
                "k": key,
                "groups": sorted(groups, key=lambda item: item["level"]),
            }
        )
    if missing:
        raise ValueError(
            f"{len(missing)} indexed papers have no official exam/class mapping: "
            + ", ".join(missing[:20])
        )

    return {
        "schema_version": 1,
        "source": "ExamQandA_Csv.csv",
        "matching_rule": "考試代碼 + 試題網址中的 s 參數",
        "level_normalization": LEVEL_NORMALIZATION,
        "papers": papers,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the catalog is stale")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()

    output_path = args.root / "site" / "data" / "exam_catalog.json"
    generated = json.dumps(
        build_catalog(args.root), ensure_ascii=False, separators=(",", ":")
    ) + "\n"
    if args.check:
        if not output_path.exists() or output_path.read_text(encoding="utf-8") != generated:
            print("exam_catalog.json is missing or stale; run scripts/build_exam_catalog.py", file=sys.stderr)
            return 1
        print("exam_catalog.json matches the official CSV and paper index.")
        return 0

    output_path.write_text(generated, encoding="utf-8")
    print(f"Wrote {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
