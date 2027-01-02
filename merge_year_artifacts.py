#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge yearly artifacts, collapsing only identical verified question/answer PDF content pairs."""
import csv
import glob
import json
import os
import shutil
from collections import defaultdict

from exam_pipeline import PARSER_VERSION

ARTIFACTS = "artifacts"
WORK = "work"
MANIFEST_FIELDS = ["url", "file", "sha256", "bytes", "downloaded_at", "status"]
REVIEW_FIELDS = [
    "paper", "question", "severity", "flags", "stem_preview", "options_preview",
    "answer", "exam", "level", "year", "question_pdf_url", "answer_pdf_url"
]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def source_record(meta):
    return {
        "source_key": meta.get("key", ""),
        "exam": meta.get("exam", ""), "level": meta.get("level", ""),
        "year": meta.get("year", ""), "subject": meta.get("subject", ""),
        "question_url": meta.get("question_url", ""), "answer_url": meta.get("answer_url", ""),
        "note": meta.get("note", ""),
    }


def merge_sources(papers):
    sources, seen = [], set()
    for paper in papers:
        meta = paper.get("meta", {})
        rows = meta.get("sources") or [source_record(meta)]
        for row in rows:
            identity = (
                row.get("question_url", ""), row.get("answer_url", ""),
                row.get("class_code", ""), row.get("class_name", ""),
                row.get("exam_level", ""), row.get("subject", ""),
            )
            if identity not in seen:
                seen.add(identity)
                sources.append(row)
    return sorted(sources, key=lambda row: (
        row.get("year", ""), row.get("source_key", ""),
        row.get("class_code", ""), row.get("subject", "")
    ))


def paper_content_identity(paper, fallback):
    meta = paper.get("meta", {})
    qh, ah = meta.get("question_sha256"), meta.get("answer_sha256")
    return (qh, ah) if qh and ah else ("unverified", fallback)


def question_severity(question):
    flags = question.get("flags", [])
    if any(str(flag).startswith("HARD") for flag in flags):
        return "REVIEW"
    return "CAUTION" if flags else "OK"


def validated_parser_version(papers):
    versions = {paper.get("parser_version") for paper in papers}
    if versions != {PARSER_VERSION}:
        raise ValueError(
            f"年度解析結果版本不一致或不是目前版本 {PARSER_VERSION}：{sorted(str(v) for v in versions)}"
        )
    return PARSER_VERSION


def main():
    year_dirs = sorted(glob.glob(os.path.join(ARTIFACTS, "year-*")))
    if len(year_dirs) != 15:
        raise SystemExit(f"預期 15 個年度成果，實際收到 {len(year_dirs)} 個：{year_dirs}")

    paper_dir = os.path.join(WORK, "output", "papers")
    os.makedirs(paper_dir, exist_ok=True)
    for old in glob.glob(os.path.join(paper_dir, "*.json")):
        os.remove(old)

    manifests, source_papers, review_rows = {}, [], []
    for year_dir in year_dirs:
        year = os.path.basename(year_dir).removeprefix("year-")
        manifest_path = os.path.join(year_dir, "manifest.csv")
        review_path = os.path.join(year_dir, "output", "review_list.csv")
        summary_path = os.path.join(year_dir, "output", "summary.txt")
        source_dir = os.path.join(year_dir, "output", "papers")
        if not all(os.path.isfile(path) for path in (manifest_path, review_path, summary_path)):
            raise SystemExit(f"{year} 年份 artifact 缺少 manifest、review list 或 summary。")
        if not os.path.isdir(source_dir):
            raise SystemExit(f"{year} 年份 artifact 缺少解析結果目錄。")

        for row in read_csv(manifest_path):
            if row.get("status") != "ok" or not row.get("sha256"):
                raise SystemExit(f"{year} 年份有未成功下載的來源：{row.get('url')}")
            old = manifests.get(row["url"])
            if old and old.get("sha256") != row.get("sha256"):
                raise SystemExit(f"同一來源網址出現不同 SHA-256：{row['url']}")
            manifests[row["url"]] = row
        review_rows.extend(read_csv(review_path))
        for source in glob.glob(os.path.join(source_dir, "*.json")):
            with open(source, encoding="utf-8") as handle:
                source_papers.append((os.path.basename(source)[:-5], json.load(handle)))

    # Require every year artifact to use the exact parser version that produced this merge.
    parser_version = validated_parser_version([paper for _, paper in source_papers])

    # Content identity is the pair of SHA-256 hashes, not URL/category identifiers.
    by_content = defaultdict(list)
    for key, paper in source_papers:
        by_content[paper_content_identity(paper, key)].append((key, paper))

    canonical_by_alias = {}
    unique_papers = {}
    duplicate_groups = []
    for identity, entries in by_content.items():
        entries.sort(key=lambda item: item[0])
        canonical_key, canonical_paper = entries[0]
        if len(entries) > 1:
            baseline = canonical_paper
            for alias_key, alias_paper in entries[1:]:
                for field in ("expected_count", "paper_flags", "questions", "parser_version"):
                    if alias_paper.get(field) != baseline.get(field):
                        raise SystemExit(
                            f"相同 PDF SHA-256 卻有不同解析結果：{canonical_key} / {alias_key}（{field}）"
                        )
                canonical_by_alias[alias_key] = canonical_key
            duplicate_groups.append((identity, [key for key, _ in entries]))
        canonical_by_alias[canonical_key] = canonical_key
        merged = dict(canonical_paper)
        merged_meta = dict(canonical_paper.get("meta", {}))
        merged_meta["key"] = canonical_key
        merged_meta["sources"] = merge_sources([paper for _, paper in entries])
        merged["meta"] = merged_meta
        unique_papers[canonical_key] = merged

    for key, paper in unique_papers.items():
        with open(os.path.join(paper_dir, f"{key}.json"), "w", encoding="utf-8") as handle:
            json.dump(paper, handle, ensure_ascii=False, indent=1)

    # Keep source-specific audit rows, but point every alias at the one canonical parsed paper.
    remapped_reviews, seen_reviews = [], set()
    for row in review_rows:
        row = dict(row)
        row["paper"] = canonical_by_alias.get(row.get("paper", ""), row.get("paper", ""))
        identity = (row.get("paper"), row.get("question"), row.get("severity"), row.get("flags"))
        if identity not in seen_reviews:
            seen_reviews.add(identity)
            remapped_reviews.append(row)

    os.makedirs(WORK, exist_ok=True)
    with open(os.path.join(WORK, "manifest.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(manifests[url] for url in sorted(manifests))

    out_dir = os.path.join(WORK, "output")
    with open(os.path.join(out_dir, "review_list.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(remapped_reviews)

    questions = [q for paper in unique_papers.values() for q in paper.get("questions", [])]
    ok = sum(question_severity(q) == "OK" for q in questions)
    caution = sum(question_severity(q) == "CAUTION" for q in questions)
    review = sum(question_severity(q) == "REVIEW" for q in questions)
    five = sum(len(q.get("options", [])) == 5 for q in questions)

    from source_exclusions import excluded_url_pairs
    exclusions = excluded_url_pairs()
    source_pairs = set()
    for row in read_csv("ExamQandA_Csv.csv"):
        pair = (row.get("試題網址", ""), row.get("測驗式試題答案網址", ""))
        if row.get("試題型態") == "測驗題" and pair[0] and pair[1] and pair not in exclusions:
            source_pairs.add(pair)

    missing_manifest = sorted(
        url for pair in source_pairs for url in pair if url not in manifests
    )
    if missing_manifest:
        raise SystemExit(f"來源 PDF manifest 不完整：{missing_manifest[:10]}")
    source_content_pairs = {
        (manifests[q_url]["sha256"], manifests[a_url]["sha256"])
        for q_url, a_url in source_pairs
    }
    if len(unique_papers) != len(source_content_pairs):
        raise SystemExit(
            f"唯一內容配對數不符：解析結果 {len(unique_papers)}，"
            f"manifest SHA-256 組合 {len(source_content_pairs)}。"
        )

    with open(os.path.join(out_dir, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(f"試卷數：{len(unique_papers)}\n")
        f.write(f"來源試卷配對數：{len(source_pairs)}\n")
        f.write(f"重複來源配對數：{len(source_pairs) - len(unique_papers)}\n")
        f.write(f"唯一 PDF 檔案數：{len({row['sha256'] for row in manifests.values()})}\n")
        f.write(f"PDF 來源網址數：{len(manifests)}\n")
        f.write(f"題目數：{len(questions)}\n")
        f.write(f"有 E 選項（5 個選項）的題數：{five}\n")
        f.write(f"OK（無旗標）：{ok}\n")
        f.write(f"CAUTION（僅輕微旗標）：{caution}\n")
        f.write(f"REVIEW（需人工確認）：{review}\n")
        f.write(f"解析程式版本：{parser_version}\\n")
        f.write(f"合併年度數：{len(year_dirs)}\n")

    print(
        f"合併完成：{len(year_dirs)} 個年度、{len(source_pairs)} 組官方來源配對、"
        f"{len(unique_papers)} 組唯一 PDF 內容配對、"
        f"{len(manifests)} 個來源網址、{len(questions)} 題。"
    )
    print(f"已合併重複來源組：{len(duplicate_groups)}")


if __name__ == "__main__":
    main()
