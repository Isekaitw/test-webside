#!/usr/bin/env python3
"""Reconcile imported topic annotations against the exported question bank.

Produces candidate and conflict sidecars only. The official question-bank JSON is
never modified. The output directory is created atomically and must not exist.
"""
import argparse
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


STATUSES = {"unclassified", "draft", "verified"}
DIFFICULTIES = {"unknown", "easy", "medium", "hard"}
DEFAULT_STATE = ((), "unclassified", "unknown")


def _read_jsonl(path):
    records = []
    seen = set()
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"第 {line_no} 行不是有效 JSON：{exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"第 {line_no} 行必須是 JSON object")
            qid = row.get("question_id")
            if not isinstance(qid, str) or not qid.strip():
                raise ValueError(f"第 {line_no} 行缺少 question_id")
            qid = qid.strip()
            if qid in seen:
                raise ValueError(f"第 {line_no} 行重複題號 {qid}")
            seen.add(qid)
            row["question_id"] = qid
            records.append(row)
    if not records:
        raise ValueError("標註 sidecar 沒有任何資料列")
    return records


def _state(row, label):
    topic_ids = row.get("topic_ids")
    status = row.get("topic_status", "unclassified")
    difficulty = row.get("difficulty", "unknown")
    if not isinstance(topic_ids, list) or any(not isinstance(x, str) or not x for x in topic_ids):
        raise ValueError(f"{label} 的 topic_ids 必須是字串陣列")
    if len(set(topic_ids)) != len(topic_ids):
        raise ValueError(f"{label} 的 topic_ids 不可重複")
    if not isinstance(status, str) or status not in STATUSES:
        raise ValueError(f"{label} 的 topic_status 無效：{status}")
    if not isinstance(difficulty, str) or difficulty not in DIFFICULTIES:
        raise ValueError(f"{label} 的 difficulty 無效：{difficulty}")
    if status == "unclassified" and topic_ids:
        raise ValueError(f"{label} 為 unclassified 卻帶有 topic_ids")
    if status == "verified" and not topic_ids:
        raise ValueError(f"{label} 為 verified 卻沒有 topic_ids")
    return (tuple(sorted(topic_ids)), status, difficulty)


def _validate_verified_audit(row, label):
    if row.get("topic_status") != "verified":
        return
    reviewer = row.get("reviewer")
    source_version = row.get("source_version")
    stamp_value = row.get("reviewed_at")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError(f"{label} verified 缺少 reviewer")
    if not isinstance(source_version, str) or not source_version.strip():
        raise ValueError(f"{label} verified 缺少 source_version")
    stamp = stamp_value.strip() if isinstance(stamp_value, str) else ""
    try:
        parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone offset required")
    except ValueError as exc:
        raise ValueError(f"{label} verified reviewed_at 必須含時區 offset") from exc


def _load_bank_context(index_path, papers_dir, paper_ids):
    index = json.loads(Path(index_path).read_text(encoding="utf-8"))
    papers = {}
    for item in index:
        paper_id = item.get("k")
        if paper_id in papers:
            raise ValueError(f"網站索引有重複 paper ID：{paper_id}")
        papers[paper_id] = item
    context = {}
    for paper_id in sorted(paper_ids):
        paper_meta = papers.get(paper_id)
        if not paper_meta:
            raise ValueError(f"題號所屬試卷不在網站索引：{paper_id}")
        path = Path(papers_dir) / f"{paper_id}.json"
        if not path.is_file():
            raise FileNotFoundError(f"找不到題庫試卷 JSON：{path}")
        questions = json.loads(path.read_text(encoding="utf-8"))
        by_number = {}
        for question in questions:
            number = str(question.get("n"))
            if number in by_number:
                raise ValueError(f"{paper_id} 題庫 JSON 有重複題號：{number}")
            by_number[number] = question
        context[paper_id] = (paper_meta, by_number)
    return context


def reconcile_annotations(annotations_path, index_path, papers_dir):
    annotations = _read_jsonl(annotations_path)
    paper_ids = set()
    for row in annotations:
        required = ("paper_id", "subject_id", "topic_ids", "topic_status", "difficulty")
        missing = [field for field in required if field not in row]
        if missing:
            raise ValueError(f"{row['question_id']} 缺少欄位：{', '.join(missing)}")
        if not isinstance(row["paper_id"], str) or not row["paper_id"]:
            raise ValueError(f"{row['question_id']} 的 paper_id 無效")
        if not isinstance(row["subject_id"], str) or not row["subject_id"]:
            raise ValueError(f"{row['question_id']} 的 subject_id 無效")
        _state(row, row["question_id"])
        _validate_verified_audit(row, row["question_id"])
        paper_ids.add(row["paper_id"])

    context = _load_bank_context(index_path, papers_dir, paper_ids)
    candidates, conflicts, unchanged = [], [], []
    for row in annotations:
        qid = row["question_id"]
        paper_id = row["paper_id"]
        paper_meta, questions = context[paper_id]
        if row["subject_id"] != paper_meta.get("subject_id"):
            raise ValueError(f"{qid} 的 subject_id 與網站索引不一致")
        prefix = f"{paper_id}#"
        if not qid.startswith(prefix):
            raise ValueError(f"{qid} 與 paper_id {paper_id} 不一致")
        number = qid[len(prefix):]
        question = questions.get(number)
        if question is None:
            raise ValueError(f"{qid} 不存在於正式題庫")
        accepted = question.get("a") or []
        scoring_status = question.get(
            "scoring_status",
            "scored" if isinstance(accepted, list) and len(accepted) == 1 and accepted[0] != "ALL"
            else "special_credit_browse_only",
        )
        if (
            scoring_status != "scored"
            or not isinstance(accepted, list)
            or len(accepted) != 1
            or accepted[0] == "ALL"
        ):
            raise ValueError(f"{qid} 不是一般計分題，禁止匯入知識點標註")

        existing = {
            "topic_ids": question.get("topic_ids") or [],
            "topic_status": question.get("topic_status", "unclassified"),
            "difficulty": question.get("difficulty", "unknown"),
        }
        current_state = _state(existing, f"{qid} 現有題庫資料")
        candidate_state = _state(row, f"{qid} 匯入標註")
        if current_state == candidate_state:
            unchanged.append({
                "question_id": qid,
                "paper_id": paper_id,
                "reason": "already_matches",
                "state": existing,
            })
        elif current_state == DEFAULT_STATE:
            candidates.append(row)
        else:
            conflicts.append({
                "question_id": qid,
                "paper_id": paper_id,
                "reason": "existing_question_metadata_is_non_default",
                "existing": existing,
                "candidate": {
                    "topic_ids": row["topic_ids"],
                    "topic_status": row["topic_status"],
                    "difficulty": row["difficulty"],
                    "reviewer": row.get("reviewer"),
                    "reviewed_at": row.get("reviewed_at"),
                    "source_version": row.get("source_version"),
                },
                "resolution": "preserve_existing_and_require_manual_review",
            })
    return candidates, conflicts, unchanged


def _write_json(path, value):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def _write_jsonl(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def write_report_directory(output_dir, candidates, conflicts, unchanged):
    output = Path(output_dir)
    parent = output.parent
    parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(output):
        raise FileExistsError(f"輸出目錄已存在，為避免覆寫而停止：{output}")
    temp_dir = Path(tempfile.mkdtemp(prefix=".topic-reconciliation-", dir=parent))
    try:
        _write_jsonl(temp_dir / "candidates.jsonl", candidates)
        _write_jsonl(temp_dir / "conflicts.jsonl", conflicts)
        _write_jsonl(temp_dir / "unchanged.jsonl", unchanged)
        _write_json(temp_dir / "summary.json", {
            "schema_version": 1,
            "candidate_count": len(candidates),
            "conflict_count": len(conflicts),
            "unchanged_count": len(unchanged),
            "official_question_bank_modified": False,
        })
        os.replace(temp_dir, output)
        temp_dir = None
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", required=True, help="已通過 importer 驗證的 JSONL sidecar")
    parser.add_argument("--index", default="site/data/index.json")
    parser.add_argument("--papers", default="site/data/papers")
    parser.add_argument("--output-dir", default="work/output/topic_reconciliation")
    args = parser.parse_args()

    candidates, conflicts, unchanged = reconcile_annotations(
        args.annotations, args.index, args.papers
    )
    write_report_directory(args.output_dir, candidates, conflicts, unchanged)
    print(
        f"完成 reconciliation：候選 {len(candidates)}、衝突 {len(conflicts)}、"
        f"已一致 {len(unchanged)}；正式題庫未修改。"
    )


if __name__ == "__main__":
    main()
