#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge per-year GitHub Actions artifacts into one validated parser workspace."""
import csv
import glob
import os
import shutil
from collections import defaultdict

ARTIFACTS = "artifacts"
WORK = "work"
MANIFEST_FIELDS = ["url", "file", "sha256", "bytes", "downloaded_at", "status"]
REVIEW_FIELDS = [
    "paper", "question", "severity", "flags", "stem_preview", "options_preview",
    "answer", "exam", "level", "year", "question_pdf_url", "answer_pdf_url"
]
SUMMARY_LABELS = [
    "試卷數", "題目數", "有 E 選項（5 個選項）的題數",
    "OK（無旗標）", "CAUTION（僅輕微旗標）", "REVIEW（需人工確認）"
]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    year_dirs = sorted(glob.glob(os.path.join(ARTIFACTS, "year-*")))
    if len(year_dirs) != 15:
        raise SystemExit(f"預期 15 個年度成果，實際收到 {len(year_dirs)} 個：{year_dirs}")

    paper_dir = os.path.join(WORK, "output", "papers")
    os.makedirs(paper_dir, exist_ok=True)
    for old in glob.glob(os.path.join(paper_dir, "*.json")):
        os.remove(old)

    manifests = {}
    review_rows = []
    totals = defaultdict(int)
    copied_papers = set()

    for year_dir in year_dirs:
        year = os.path.basename(year_dir).removeprefix("year-")
        manifest_path = os.path.join(year_dir, "manifest.csv")
        review_path = os.path.join(year_dir, "output", "review_list.csv")
        summary_path = os.path.join(year_dir, "output", "summary.txt")
        source_papers = os.path.join(year_dir, "output", "papers")

        if not all(os.path.isfile(p) for p in (manifest_path, review_path, summary_path)):
            raise SystemExit(f"{year} 年份 artifact 缺少 manifest、review list 或 summary。")
        if not os.path.isdir(source_papers):
            raise SystemExit(f"{year} 年份 artifact 缺少解析結果目錄。")

        for row in read_csv(manifest_path):
            if row.get("status") != "ok" or not row.get("sha256"):
                raise SystemExit(f"{year} 年份有未成功下載的來源：{row.get('url')}")
            old = manifests.get(row["url"])
            if old and old.get("sha256") != row.get("sha256"):
                raise SystemExit(f"同一來源網址出現不同 SHA-256：{row['url']}")
            manifests[row["url"]] = row

        review_rows.extend(read_csv(review_path))
        with open(summary_path, encoding="utf-8") as f:
            for line in f:
                if "：" not in line:
                    continue
                label, value = line.rstrip().split("：", 1)
                if label in SUMMARY_LABELS:
                    totals[label] += int(value.strip())

        for source in glob.glob(os.path.join(source_papers, "*.json")):
            name = os.path.basename(source)
            if name in copied_papers:
                raise SystemExit(f"不同年度出現重複試卷 key：{name}")
            copied_papers.add(name)
            shutil.copy2(source, os.path.join(paper_dir, name))

    os.makedirs(WORK, exist_ok=True)
    with open(os.path.join(WORK, "manifest.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(manifests[url] for url in sorted(manifests))

    out_dir = os.path.join(WORK, "output")
    with open(os.path.join(out_dir, "review_list.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(review_rows)

    with open(os.path.join(out_dir, "summary.txt"), "w", encoding="utf-8") as f:
        for label in SUMMARY_LABELS:
            f.write(f"{label}：{totals[label]}\n")
        f.write("解析程式版本：0.3.1\n")
        f.write(f"合併年度數：{len(year_dirs)}\n")

    from source_exclusions import excluded_url_pairs
    exclusions = excluded_url_pairs()
    eligible_rows = 0
    with open("ExamQandA_Csv.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            pair = (row.get("試題網址", ""), row.get("測驗式試題答案網址", ""))
            if (row.get("試題型態") == "測驗題" and row.get("試題網址")
                    and row.get("測驗式試題答案網址") and pair not in exclusions):
                eligible_rows += 1

    if len(copied_papers) != eligible_rows:
        raise SystemExit(
            f"解析試卷數不完整：來源有答案的測驗題 {eligible_rows} 組，"
            f"實際解析 {len(copied_papers)} 組。"
        )
    if len(manifests) != eligible_rows * 2:
        raise SystemExit(
            f"下載來源數不完整：預期 {eligible_rows * 2} 個 PDF，"
            f"manifest 只有 {len(manifests)} 個網址。"
        )
    if totals["試卷數"] != eligible_rows:
        raise SystemExit(
            f"年度統計試卷數不符：預期 {eligible_rows}，實際 {totals['試卷數']}。"
        )

    print(
        f"合併完成：{len(year_dirs)} 個年度、{len(copied_papers)} 份試卷、"
        f"{len(manifests)} 個 PDF 來源、{totals['題目數']} 題。"
    )


if __name__ == "__main__":
    main()
