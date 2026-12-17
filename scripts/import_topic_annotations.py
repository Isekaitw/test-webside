#!/usr/bin/env python3
"""Validate human topic annotations and export an auditable JSONL sidecar.

This tool never edits question JSON or marks guessed labels as verified.
"""
import argparse
import csv
import json
from datetime import datetime
from pathlib import Path


STATUSES = {"unclassified", "draft", "verified"}
DIFFICULTIES = {"unknown", "easy", "medium", "hard"}


def _walk_topic(topic, subject_id, mapping):
    mapping.setdefault(topic["id"], set()).add(subject_id)
    for child in topic.get("children", []):
        _walk_topic(child, subject_id, mapping)


def topic_subject_map(taxonomy):
    mapping, components = {}, {}
    for subject in taxonomy.get("subjects", []):
        for component in subject.get("components", []):
            key = (subject["id"], component["id"])
            if component.get("reuse_subject_component"):
                source_subject, source_component = component["reuse_subject_component"].split("/", 1)
                for topic_id in components.get((source_subject, source_component), []):
                    mapping.setdefault(topic_id, set()).add(subject["id"])
                continue
            ids = set()
            for topic in component.get("topics", []):
                _walk_topic(topic, subject["id"], mapping)
                def collect(node):
                    ids.add(node["id"])
                    for child in node.get("children", []):
                        collect(child)
                collect(topic)
            components[key] = ids
    return mapping

def validate_annotations(queue_path, annotation_path, taxonomy_path):
    with Path(queue_path).open(encoding="utf-8-sig", newline="") as handle:
        queue = {row["question_id"]: row for row in csv.DictReader(handle)}
    taxonomy = json.loads(Path(taxonomy_path).read_text(encoding="utf-8"))
    allowed_topics = topic_subject_map(taxonomy)
    records, errors, seen = [], [], set()

    with Path(annotation_path).open(encoding="utf-8-sig", newline="") as handle:
        for line_no, row in enumerate(csv.DictReader(handle), start=2):
            qid = (row.get("question_id") or "").strip()
            if not qid:
                errors.append(f"第 {line_no} 列：question_id 不可空白")
                continue
            if qid in seen:
                errors.append(f"第 {line_no} 列：重複題號 {qid}")
                continue
            seen.add(qid)
            queued = queue.get(qid)
            if not queued:
                errors.append(f"第 {line_no} 列：題號不在待審清單 {qid}")
                continue

            status = (row.get("topic_status") or "unclassified").strip()
            difficulty = (row.get("difficulty") or "unknown").strip()
            topic_ids = sorted({x.strip() for x in (row.get("topic_ids") or "").split(";") if x.strip()})
            if status not in STATUSES:
                errors.append(f"第 {line_no} 列：無效 topic_status {status}")
            if difficulty not in DIFFICULTIES:
                errors.append(f"第 {line_no} 列：無效 difficulty {difficulty}")
            subject_id = queued.get("subject_id", "unmapped")
            for topic_id in topic_ids:
                if topic_id not in allowed_topics:
                    errors.append(f"第 {line_no} 列：未知 topic_id {topic_id}")
                elif subject_id not in allowed_topics[topic_id]:
                    errors.append(f"第 {line_no} 列：topic_id {topic_id} 不適用科目 {subject_id}")
            if status == "unclassified" and topic_ids:
                errors.append(f"第 {line_no} 列：unclassified 不可帶 topic_ids")
            if status == "verified":
                if not topic_ids:
                    errors.append(f"第 {line_no} 列：verified 至少需要一個 topic_id")
                if not (row.get("reviewer") or "").strip():
                    errors.append(f"第 {line_no} 列：verified 必須填 reviewer")
                if not (row.get("source_version") or "").strip():
                    errors.append(f"第 {line_no} 列：verified 必須填 source_version")
                reviewed_at = (row.get("reviewed_at") or "").strip()
                try:
                    datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
                except ValueError:
                    errors.append(f"第 {line_no} 列：verified 的 reviewed_at 必須是 ISO 8601 日期時間")
            records.append({
                "question_id": qid,
                "paper_id": queued["paper_id"],
                "subject_id": subject_id,
                "topic_ids": topic_ids,
                "topic_status": status,
                "difficulty": difficulty,
                "reviewer": (row.get("reviewer") or "").strip() or None,
                "reviewed_at": (row.get("reviewed_at") or "").strip() or None,
                "source_version": (row.get("source_version") or "").strip() or None,
                "review_notes": (row.get("review_notes") or "").strip() or None,
            })
    if errors:
        raise ValueError("\n".join(errors))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", default="work/output/topic_review_queue.csv")
    parser.add_argument("--annotations", required=True, help="人工填寫的 CSV")
    parser.add_argument("--taxonomy", default="site/data/taxonomy.json")
    parser.add_argument("--output", default="work/output/topic_annotations.jsonl")
    args = parser.parse_args()

    records = validate_annotations(args.queue, args.annotations, args.taxonomy)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records),
        encoding="utf-8",
    )
    print(f"驗證通過：{len(records)} 筆標註，輸出 {output}")
    print("輸出為獨立 sidecar；不會直接改寫正式題庫 JSON。")


if __name__ == "__main__":
    main()
