#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refresh the exam inventory from MOEX's official open-data CSV endpoint.

Dataset 170565 is published by the Ministry of Examination and updated daily:
https://data.gov.tw/dataset/170565

If the runner cannot reach MOEX, a previously committed and fully validated
CSV snapshot may be retained. A failed refresh never overwrites that snapshot.
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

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


def download_with_retries(
    opener: Callable,
    *,
    retries: int = 2,
    timeout: int = 30,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    request = urllib.request.Request(
        OFFICIAL_CSV_URL,
        headers={"User-Agent": "exam-question-bank/1.0 (official dataset refresh)"},
    )
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with opener(request, timeout=timeout) as response:
                data = response.read()
            validate_csv(data)
            return data
        except (OSError, TimeoutError, urllib.error.URLError, ValueError) as exc:
            last_error = exc
            if attempt < retries:
                delay = min(5 * attempt, 10)
                print(f"官方 CSV 更新失敗（{attempt}/{retries}）：{exc}；{delay} 秒後重試。")
                sleep(delay)
    assert last_error is not None
    raise last_error


def write_atomically(output: Path, data: bytes) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=output.name + ".", dir=str(output.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_name, output)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="ExamQandA_Csv.csv")
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--snapshot-only", action="store_true", help="只驗證並使用已提交的官方 CSV 快照，不連線更新。")
    args = parser.parse_args()
    if args.retries < 1:
        parser.error("--retries 必須至少為 1")
    output = Path(args.output)

    if args.snapshot_only:
        if not output.is_file():
            raise RuntimeError(f"找不到可用的官方 CSV 快照：{output}")
        data = output.read_bytes()
        validate_csv(data)
        source = "已提交且通過驗證的官方 CSV 快照（本次明確指定）"
    else:
        try:
            data = download_with_retries(
                urllib.request.urlopen, retries=args.retries, timeout=args.timeout
            )
            source = "考選部即時官方來源"
            write_atomically(output, data)
        except (OSError, TimeoutError, urllib.error.URLError, ValueError) as refresh_error:
            # The checked-in CSV is the recovery source. Validate it again at runtime;
            # never silently accept an empty, stale-schema, or incomplete snapshot.
            if not output.is_file():
                raise RuntimeError(
                    f"官方 CSV 更新失敗，且找不到可用的已提交快照：{refresh_error}"
                ) from refresh_error
            data = output.read_bytes()
            try:
                validate_csv(data)
            except (UnicodeDecodeError, ValueError) as snapshot_error:
                raise RuntimeError(
                    "官方 CSV 更新失敗，且已提交快照未通過驗證；停止重建，避免使用不完整來源。"
                ) from snapshot_error
            source = f"已提交的官方 CSV 快照（即時更新失敗：{refresh_error}）"
            print("警告：" + source)

    row_count, eligible_count, years = validate_csv(data)
    print(
        f"來源清單：{source}；{row_count:,} 列，"
        f"含答案網址的測驗題 {eligible_count:,} 組，"
        f"涵蓋民國 {min(map(int, years))}～{max(map(int, years))} 年。"
    )
    print(f"官方來源網址：{OFFICIAL_CSV_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
