#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refresh the exam inventory from MOEX's official open-data CSV endpoint.

Dataset 170565 is published by the Ministry of Examination and updated daily:
https://data.gov.tw/dataset/170565
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import tempfile
import urllib.request
from pathlib import Path

OFFICIAL_CSV_URL = "https://wwwc.moex.gov.tw/main/Exam/wHandExamQandA_CSV.ashx"
REQUIRED_COLUMNS = {
    "考試年度", "考試代碼", "考試名稱", "等級分類", "類科代碼", "類科組別",
    "節次", "科目全名", "試題型態", "試題網址", "測驗式試題答案網址",
}


def validate_csv(data: bytes) -> tuple[int, int, set[str]]:
    if not data or data.lstrip().lower().startswith((b"<!doctype html", b"<html")):
        raise ValueError("官方來源回傳空檔或 HTML，不是 CSV。")
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    columns = set(reader.fieldnames or [])
    missing = REQUIRED_COLUMNS - columns
    if missing:
        raise ValueError("官方 CSV 缺少必要欄位：" + "、".join(sorted(missing)))
    rows = list(reader)
    if not rows:
        raise ValueError("官方 CSV 沒有任何資料列。")
    years = {str(row.get("考試年度", "")).strip() for row in rows}
    required_years = {str(year) for year in range(101, 116)}
    missing_years = required_years - years
    if missing_years:
        raise ValueError("官方 CSV 缺少年份：" + "、".join(sorted(missing_years)))
    eligible = sum(
        row.get("試題型態") == "測驗題"
        and bool(row.get("試題網址"))
        and bool(row.get("測驗式試題答案網址"))
        for row in rows
    )
    return len(rows), eligible, years


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="ExamQandA_Csv.csv")
    args = parser.parse_args()

    request = urllib.request.Request(
        OFFICIAL_CSV_URL,
        headers={"User-Agent": "exam-question-bank/1.0 (official dataset refresh)"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read()

    row_count, eligible_count, years = validate_csv(data)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=output.name + ".", dir=str(output.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_name, output)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)

    print(
        f"已同步考選部官方資料集 170565：{row_count:,} 列，"
        f"含答案網址的測驗題 {eligible_count:,} 組，"
        f"涵蓋民國 {min(map(int, years))}～{max(map(int, years))} 年。"
    )
    print(f"來源：{OFFICIAL_CSV_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
