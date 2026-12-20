"""把 work/output/papers/*.json 轉成網站用資料。
用法：python export_site.py            （預設讀 work/output/papers，輸出到 site/data）
規則：有 HARD 旗標的題目一律不輸出，另列在 site/excluded.csv；accepted_answers=["ALL"] 標記為 all_answers_accepted；CAUTION 題照常輸出並帶 c=1。
"""
import csv, json, os, sys, glob
from site_answer_contract import build_site_answer_fields, special_credit_category
from taxonomy_metadata import subject_id_for, question_taxonomy_defaults
from exam_pipeline import read_csv, paper_key_for_row, parse_url

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join("work", "output", "papers")
OUT = os.path.join("site", "data")
os.makedirs(os.path.join(OUT, "papers"), exist_ok=True)

# 人工修正檔：PDF 裡選項是圖片、程式讀不到的題目，由人看原檔後補上（stem / options / passage）
FIXES = {}
for cand in ("manual_fixes.json", os.path.join(os.path.dirname(os.path.abspath(__file__)), "manual_fixes.json")):
    if os.path.exists(cand):
        FIXES = json.load(open(cand, encoding="utf-8")); break
ANSWER_HARD = ("HARD:answer_missing", "HARD:answer_reading_disagree", "HARD:correction_note_unparsed")
used = set()
written_keys = set()
legacy_key_by_paper = {}
legacy_keys_seen = set()
source_csv = "ExamQandA_Csv.csv"
if os.path.isfile(source_csv):
    for source_row in read_csv(source_csv, "all", "測驗題"):
        code, _category, session, _kind = parse_url(source_row["試題網址"])
        legacy_key = f"{code}_{session}"
        if legacy_key not in legacy_keys_seen:
            legacy_key_by_paper[paper_key_for_row(source_row)] = legacy_key
            legacy_keys_seen.add(legacy_key)

# Search index contains only ordinary practice questions; special-credit browse-only items stay separate.
index, excluded, longstem, special, search_index, total = [], [], [], [], [], 0
for path in sorted(glob.glob(os.path.join(SRC, "*.json"))):
    key = os.path.basename(path)[:-5]
    p = json.load(open(path, encoding="utf-8"))
    m = p.get("meta", {})
    # layout_unsupported 只代表部分題目讀失敗，那些題已各自帶 HARD 旗標，其餘通過檢查的題照常輸出
    paper_bad = [f for f in p.get("paper_flags", []) if f.startswith("HARD") and "layout_unsupported" not in f]
    qs = []
    for q in p["questions"]:
        flags = q.get("flags", [])
        new_fix_key = f"{key}#{q['n']}"
        legacy_fix_key = f"{legacy_key_by_paper.get(key, '')}#{q['n']}"
        fix_key = new_fix_key if new_fix_key in FIXES else legacy_fix_key if legacy_fix_key in FIXES else None
        fx = FIXES.get(fix_key) if fix_key else None
        if fx:                                   # 套用人工修正：只保留跟答案有關的 HARD 旗標
            used.add(fix_key)
            q = {**q, **fx}
            flags = [f for f in flags if not f.startswith("HARD") or f.startswith(ANSWER_HARD)]
        acc, patterns, answer_issue = build_site_answer_fields(q)
        why = [f for f in flags if f.startswith("HARD")]
        if paper_bad:
            why += paper_bad
        if answer_issue and answer_issue != "all_answers_accepted":
            why.append(answer_issue)
        if not q.get("options") and not answer_issue:
            why.append("no_usable_answer_or_options")
        if why:
            excluded.append([key, q["n"], ";".join(dict.fromkeys(why))])
            continue
        category = special_credit_category(patterns)
        if category:
            special.append({
                "k": key, "n": q["n"], "category": category,
                "exam": m.get("exam", ""), "level": m.get("level", ""),
                "year": m.get("year", ""), "s": q.get("stem", ""),
                "o": q["options"], "accepted_patterns": patterns,
                "official_correction_reason": q.get("official_correction_reason", ""),
                "explanation": q.get("explanation", q.get("analysis", ""))

            })
            if q.get("passage"):
                special[-1]["p"] = q["passage"]
            continue
        if len(q.get("stem", "")) > 350 and f"{key}#{q['n']}" not in FIXES:
            longstem.append([key, q["n"], len(q["stem"]), q["stem"][:80]])   # 題幹異常地長：可能混進了短文
        item = {"n": q["n"], "s": q.get("stem", ""), "o": q["options"], "a": acc,
                "accepted_patterns": patterns, **question_taxonomy_defaults(acc)}
        if q.get("passage"):
            item["p"] = q["passage"]
        if any(f.startswith("SOFT") for f in flags):
            item["c"] = 1
        qs.append(item)
        search_index.append({
            "k": key, "n": q["n"], "exam": m.get("exam", ""),
            "level": m.get("level", ""), "year": m.get("year", ""),
            "subject": m.get("subject", ""), "s": q.get("stem", ""),
            "p": q.get("passage", "")
        })
    if not qs:
        continue
    total += len(qs)
    written_keys.add(key)
    json.dump(qs, open(os.path.join(OUT, "papers", key + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    subject = m.get("subject", "")
    index.append({"k": key, "exam": m.get("exam", ""), "level": m.get("level", ""),
                  "year": m.get("year", ""), "subject": subject,
                  "subject_id": subject_id_for(subject), "n": len(qs)})

json.dump(index, open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
json.dump(special, open(os.path.join(OUT, "special_questions.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
# Keep the search index in year-based shards so no single generated file
# approaches GitHub's 100 MB per-file limit.
search_by_year = {}
for item in search_index:
    search_by_year.setdefault(str(item.get("year", "unknown")), []).append(item)
search_dir = os.path.join(OUT, "search_index")
os.makedirs(search_dir, exist_ok=True)
search_years = sorted(search_by_year)
for year in search_years:
    json.dump(search_by_year[year],
              open(os.path.join(search_dir, year + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
for stale_path in glob.glob(os.path.join(search_dir, "*.json")):
    if os.path.basename(stale_path)[:-5] not in search_by_year:
        os.remove(stale_path)
json.dump({"years": search_years, "count": len(search_index)},
          open(os.path.join(OUT, "search_index_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
# Retain the legacy single file for small fixtures and older consumers only.
legacy_search_path = os.path.join(OUT, "search_index.json")
if len(search_index) <= 100000:
    json.dump(search_index, open(legacy_search_path, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
elif os.path.exists(legacy_search_path):
    os.remove(legacy_search_path)
with open(os.path.join("site", "excluded.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["paper", "question", "reason"]); w.writerows(excluded)
with open(os.path.join("site", "check_long_stems.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["paper", "question", "stem_length", "stem_start"]); w.writerows(longstem)
for stale_path in glob.glob(os.path.join(OUT, "papers", "*.json")):
    if os.path.basename(stale_path)[:-5] not in written_keys:
        os.remove(stale_path)
if longstem:
    print(f"提醒：{len(longstem)} 題題幹超過 350 字，請看 site/check_long_stems.csv（可能把短文誤當成題幹）")
unused = sorted(set(FIXES) - used)
if unused:
    print("注意：這些修正沒有套用（找不到對應題目）：", ", ".join(unused))
print(f"套用人工修正 {len(used)} 題")
print(f"輸出一般試卷 {len(index)} 份、一般題目 {total} 題；特殊給分題 {len(special)} 題；搜尋索引 {len(search_index)} 題；排除 {len(excluded)} 題（見 site/excluded.csv）")
