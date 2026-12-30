"""Central registry for exact official source-paper exclusions."""
import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("source_exclusions.json")


def load_source_exclusions(path=DEFAULT_PATH):
    path = Path(path)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [item for item in data.get("exclusions", []) if item.get("status") == "temporary"]


def excluded_url_pairs(path=DEFAULT_PATH):
    return {
        (item.get("question_url", ""), item.get("answer_url", ""))
        for item in load_source_exclusions(path)
    }


def is_excluded_source_row(row, pairs=None):
    pairs = excluded_url_pairs() if pairs is None else pairs
    return (row.get("試題網址", ""), row.get("測驗式試題答案網址", "")) in pairs
