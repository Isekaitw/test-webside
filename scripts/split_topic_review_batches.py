#!/usr/bin/env python3
"""Split the topic review queue into deterministic, subject-specific batches."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path


def split_batches(input_path, output_dir, batch_size=100):
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")
    with Path(input_path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "question_id" not in reader.fieldnames or "subject_id" not in reader.fieldnames:
            raise ValueError("Input CSV must contain question_id and subject_id columns")
        fieldnames = reader.fieldnames
        groups = defaultdict(list)
        seen = set()
        for row in reader:
            qid = (row.get("question_id") or "").strip()
            subject = (row.get("subject_id") or "").strip()
            if not qid or not subject:
                raise ValueError("Every queue row must have question_id and subject_id")
            if qid in seen:
                raise ValueError(f"Duplicate question_id: {qid}")
            seen.add(qid)
            groups[subject].append(row)

    output = Path(output_dir)
    written = []
    for subject in sorted(groups):
        rows = sorted(groups[subject], key=lambda row: row["question_id"])
        subject_dir = output / subject
        for offset in range(0, len(rows), batch_size):
            batch_number = offset // batch_size + 1
            path = subject_dir / f"batch_{batch_number:03d}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows[offset:offset + batch_size])
            written.append((path, len(rows[offset:offset + batch_size])))
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="work/output/topic_review_queue.csv")
    parser.add_argument("--output-dir", default="work/output/topic_review_batches")
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    batches = split_batches(args.input, args.output_dir, args.batch_size)
    print(f"建立 {len(batches)} 個科目分批檔案；每批最多 {args.batch_size} 題。")
    for path, count in batches:
        print(f"{path}: {count} 題")


if __name__ == "__main__":
    main()
