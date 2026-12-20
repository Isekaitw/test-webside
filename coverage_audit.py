#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit official source coverage by subject, year, download, parse, and site export.

Default scope is every subject whose source row is a multiple-choice test. This is
an inventory of the supplied MOEX CSV, not proof that the CSV itself lists every
exam ever administered.
"""
import argparse
import csv
import glob
import json
import os
import urllib.parse
from collections import defaultdict\nfrom exam_pipeline import paper_key_for_row

DEFAULT_CSV = "ExamQandA_Csv.csv"
DEFAULT_WORK = "work"
DEFAULT_SITE_DATA = os.path.join("site", "data")


def normalize_subject(value):
    return (value or "").strip()


def select_source_rows(rows, subject_filter="all", type_filter="測驗題"):
    """Filter CSV rows; keep rows without an answer URL so missing sources are visible."""
    all_subjects = str(subject_filter).strip().lower() in ("all", "*")
    selected = []
    for row in rows:
        subject = normalize_subject(row.get("科目全名", ""))
        base_subject = subject.split("（", 1)[0].split("(", 1)[0].strip()
        matches_subject = all_subjects or base_subject == subject_filter
        matches_type = row.get("試題型態", "") == type_filter
        if matches_subject and matches_type and row.get("試題網址"):
            selected.append(row)
    return selected


def read_source_rows(path, subject_filter="all", type_filter="測驗題"):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return select_source_rows(csv.DictReader(f), subject_filter, type_filter)


def source_paper_key(row):
    return paper_key_for_row(row)


