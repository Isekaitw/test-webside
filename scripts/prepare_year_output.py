#!/usr/bin/env python3
"""Remove previously committed paper JSON outputs before an isolated yearly build."""
import argparse
from pathlib import Path
import shutil


def prepare_year_output(work="work"):
    papers = Path(work) / "output" / "papers"
    if papers.exists():
        shutil.rmtree(papers)
    papers.mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", default="work")
    args = parser.parse_args()
    prepare_year_output(args.work)
    print(f"Prepared clean year-scoped output directory: {Path(args.work) / 'output' / 'papers'}")


if __name__ == "__main__":
    main()
