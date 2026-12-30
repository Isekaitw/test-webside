#!/usr/bin/env python3
"""Build a blank, auditable question-topic review queue from exported paper JSON.

Only scored questions are queued. No topic is guessed from question text.
"""
import argparse
import csv
import json
from pathlib import Path


def build_rows(index, papers_dir):
    rows = []
    for paper in index:
        paper_id = paper["k"]
        path = Path(papers_dir) / f"{paper_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Missing exported paper: {path}")
        questions = json.loads(path.read_text(encoding="utf-8"))
        for question in questions:
            accepted = question.get("a") or []
            scoring_status = question.get(
                "scoring_status",
                "scored" if len(accepted) == 1 and accepted[0] != "ALL"
                else "special_credit_browse_only",
            )
            if scoring_status != "scored":
                continue
            number = question.get("n")
            rows.append([
                f"{paper_id}#{number}",
                paper_id,
                paper.get("subject_id", "unmapped"),
                paper.get("subject", ""),
                ";".join(question.get("topic_ids") or []),
                question.get("topic_status", "unclassified"),
                question.get("difficulty", "unknown"),
                "",
                "",
                "",
                "",
            ])
    return sorted(rows, key=lambda row: row[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", default="site/data/index.json")
    parser.add_argument("--papers", default="site/data/papers")
    parser.add_argument("--output", default="work/output/topic_review_queue.csv")
    args = parser.parse_args()

    index = json.loads(Path(args.index).read_text(encoding="utf-8"))
    rows = build_rows(index, args.papers)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "question_id", "paper_id", "subject_id", "subject",
            "topic_ids", "topic_status", "difficulty", "review_notes",
            "reviewer", "reviewed_at", "source_version",
        ])
        writer.writerows(rows)
    print(f"輸出 {len(rows)} 題待人工核對清單：{output}")
    print("未自動推測知識點；只有人工核對後才能將 topic_status 改為 verified。")


if __name__ == "__main__":
    main()
