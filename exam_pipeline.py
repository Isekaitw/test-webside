#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
考選部測驗題：下載 -> 轉成題目 -> 檢查 -> 輸出「題庫 JSON」與「待人工確認清單」

用法（先安裝一次：pip install pdfplumber）：
  # 先小量測試：處理 10 組不同的官方試題／答案 PDF 來源
  python exam_pipeline.py run --csv ExamQandA_Csv.csv --subject all --limit 10

  # 確認沒問題後，處理整個範圍（可隨時中斷，再執行同一行會接著做）
  python exam_pipeline.py run --csv ExamQandA_Csv.csv

  # 只重跑解析（不下載），例如你更新了腳本之後
  python exam_pipeline.py parse

預設範圍：科目「法學知識與英文」、題型「測驗題」。可用 --subject / --type 改。
所有結果在 work/ 資料夾：
  work/pdf/            下載的 PDF（不會自動刪除）
  work/manifest.csv    來源網址、下載時間、檔案雜湊值（SHA-256）、狀態
  work/output/papers/  每份試卷一個 JSON（題目、選項、答案、旗標）
  work/output/review_list.csv   待人工確認清單
  work/output/summary.txt       統計
  work/verify_report.csv        不同類科檔案是否相同的抽查結果
"""
import argparse, csv, hashlib, json, os, re, sys, time
import urllib.request, urllib.parse
from datetime import datetime

PARSER_VERSION = "0.4.1"
MK = "\ue18c\ue18d\ue18e\ue18f\ue190"  # 選項前的隱形標記字元；部分 PDF 的 E 選項使用 U+E190
MKALL = MK + "\ue1ff"                      # \ue1ff = 我們替「圖片版選項字母」補上的標記
GAP = 8                                    # 寬間距門檻（點）
FIG_RE = re.compile(r"如圖|下圖|附圖|圖中|右圖|左圖|圖示|上圖|(?:下表|如表|上表|表中)(?![示現明達])")
UA = "exam-bank-personal-project/0.1 (low-rate, resumable)"

# ---------------------------------------------------------------- 下載
def parse_url(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    g = lambda k: (q.get(k) or [""])[0]
    return g("code"), g("c"), g("s"), g("t")

def sha256(b):
    return hashlib.sha256(b).hexdigest()

def fetch(url, dest, retries=3, delay=1.5):
    """下載一個 PDF；成功回傳 bytes，失敗回傳 None 並印出原因。"""
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if not data.startswith(b"%PDF"):
                raise ValueError("回傳內容不是 PDF（可能是錯誤頁面）")
            if len(data) < 2000:
                raise ValueError("檔案過小，疑似異常")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            time.sleep(delay)
            return data
        except Exception as e:
            wait = 5 * (i + 1)
            print(f"  下載失敗（{e}），{wait} 秒後重試 {i+1}/{retries}：{url}")
            time.sleep(wait)
    return None

def load_manifest(path):
    d = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                d[r["url"]] = r
    return d

def save_manifest(path, d):
    cols = ["url", "file", "sha256", "bytes", "downloaded_at", "status"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in d.values():
            w.writerow({k: r.get(k, "") for k in cols})

def get_file(url, work, manifest, tag):
    """Return a verified local PDF; identical downloaded bytes share one content-addressed file."""
    code, category, session, kind = parse_url(url)
    base_fn = f"{code}_{category}_{session}_{kind}.pdf"
    row = manifest.get(url) or {}
    fn = row.get("file") or base_fn
    dest = os.path.join(work, "pdf", fn)
    if row.get("status") == "ok" and os.path.isfile(dest):
        actual = sha256(open(dest, "rb").read())
        if row.get("sha256") and actual == row["sha256"]:
            return dest, actual
        print(f"  本機 PDF 雜湊與 manifest 不符，重新下載：{fn}")

    data = fetch(url, dest)
    if data is None:
        manifest[url] = {"url": url, "file": base_fn, "status": "failed",
                         "downloaded_at": datetime.now().isoformat(timespec="seconds")}
        return None, None

    digest = sha256(data)
    relative = os.path.join("sha256", f"{digest}.pdf").replace(os.sep, "/")
    canonical = os.path.join(work, "pdf", relative)
    os.makedirs(os.path.dirname(canonical), exist_ok=True)
    if os.path.exists(canonical):
        if sha256(open(canonical, "rb").read()) != digest:
            raise RuntimeError(f"Content-addressed PDF collision: {canonical}")
        if os.path.abspath(dest) != os.path.abspath(canonical):
            os.remove(dest)
    else:
        os.replace(dest, canonical)
    manifest[url] = {"url": url, "file": relative, "sha256": digest,
                     "bytes": len(data), "status": "ok",
                     "downloaded_at": datetime.now().isoformat(timespec="seconds")}
    return canonical, digest

# ---------------------------------------------------------------- 解析：試題
def cluster_lines(ws, tol=3.0):
    """把同一視覺列的字合成一行（用垂直中心點分群，避免被四捨五入拆開）。"""
    ws = sorted(ws, key=lambda w: ((w["top"] + w["bottom"]) / 2, w["x0"]))
    lines = []
    for w in ws:
        mid = (w["top"] + w["bottom"]) / 2
        if lines and abs(mid - lines[-1]["mid"]) <= tol:
            lines[-1]["w"].append(w)
            lines[-1]["mid"] = sum((x["top"] + x["bottom"]) / 2 for x in lines[-1]["w"]) / len(lines[-1]["w"])
        else:
            lines.append({"mid": mid, "w": [w]})
    return [sorted(l["w"], key=lambda w: w["x0"]) for l in lines]

def read_lines(path):
    """回傳 [(一行的字, 是否折行到下一行)] 以及第一頁文字。"""
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            page = []
            ws = p.extract_words(x_tolerance=1.5)
            for im in p.images:                              # 選項字母 (A)(B)(C)(D) 有些試卷畫成小圖片
                iw, ih = im["x1"] - im["x0"], im["bottom"] - im["top"]
                if 8 <= iw <= 40 and 6 <= ih <= 20:
                    ws.append({"text": "\ue1ff", "x0": im["x0"], "x1": im["x1"],
                               "top": im["top"], "bottom": im["bottom"]})
            for L in cluster_lines(ws):
                txt = "".join(w["text"] for w in L)
                if "代號：" in txt or "頁次：" in txt:      # 每頁頁首
                    continue
                page.append(L)
            right = max((L[-1]["x1"] for L in page), default=0)   # 該頁右邊界
            for L in page:
                out.append((L, L[-1]["x1"] >= right - 18))
        first_text = (pdf.pages[0].extract_text() or "") if pdf.pages else ""
    return out, first_text

def join_line(L):
    t = ""
    for i, w in enumerate(L):
        if i:
            gap = w["x0"] - L[i - 1]["x1"]
            if gap > GAP and not t.endswith(" "):
                t += "\x00"                                  # 寬間距 = 分隔
            elif re.match(r"[A-Za-z0-9\"“(]", w["text"]) and re.search(r"[A-Za-z0-9.,;:!?’”)]$", t):
                t += " "
        t += w["text"]
    return t

def clean(z):
    return re.sub(r"\s+", " ", z.replace("\x00", " ")).strip()

def norm(z):
    return re.sub(r"\s+", "", z)

def glue(a, b):
    """接回折行：中文結尾直接接，英文加空格。"""
    return a + ("" if re.search(r"[\u4e00-\u9fff，。？：；）」]$", a) else " ") + b

def fill_blank(stem_raw):
    """拉丁字母為主的題幹中，寬間距可能是消失的空格，補回 _____。"""
    plain = stem_raw.replace("\x00", " ")
    alpha = sum(ch.isascii() and ch.isalpha() for ch in plain)
    if alpha / max(1, len(plain)) > 0.5 and "\x00" in stem_raw and "_" not in stem_raw:
        stem_raw = re.sub(r"\s*\x00\s*", " _____ ", stem_raw.strip("\x00"))
    return clean(stem_raw)

def should_flag_latin_blank(stem, subject):
    """Flag possible missing blanks only for language subjects written in Latin script."""
    stem = str(stem or "")
    subject = str(subject or "")
    if not stem or not any(word in subject for word in ("外國語", "外語", "英文", "英語")):
        return False
    ascii_ratio = sum(ch.isascii() and ch.isalpha() for ch in stem) / max(1, len(stem))
    return (
        ascii_ratio > 0.5
        and "_" not in stem
        and not stem.rstrip().endswith(("?", "？"))
        and not re.match(r"^(According|Which|What|Who|Why|How|The passage|It can)", stem)
    )


def parse_exam(path):
    # v0.4 intentionally preserves the v0.2 question/stem extraction core unchanged.
    lines, first_text = read_lines(path)
    m = re.search(r"共\s*(\d+)\s*題", first_text)
    expected = int(m.group(1)) if m else None
    n_total = expected or 50
    blocks, groups = {}, {}
    cur, exp, grp, qx = None, 1, None, None
    # 試卷最上面的標題與注意事項不是題目（例如標題「113年…」被拆成「1 3年…」會被誤認成第 1 題）
    start = 0
    for i, (L, _) in enumerate(lines[:40]):
        tt = join_line(L).replace("\x00", "")
        if "電子計算器" in tt or "不予計分" in tt:
            start = i + 1
    for li, (L, wrapped) in enumerate(lines):
        if li < start:
            continue
        t = join_line(L)
        x = L[0]["x0"]
        plain = t.replace("\x00", " ")
        if re.search(r"回答\s*第\s*\d+\s*題?\s*(至|～|~|-|到)\s*第?\s*\d+\s*題", plain) and exp > 1:
            nums = re.findall(r"\d+", plain)
            grp = (int(nums[0]), int(nums[-1]))
            groups[grp] = []
            cur = None
            continue
        mm = re.match(r"^(\d{1,3})(?!\d)[\x00 ]?(.*)$", t)
        if mm and int(mm.group(1)) == exp and exp <= n_total and \
                ((qx is None and x < 80) or (qx is not None and abs(x - qx) <= 8)):
            if qx is None:
                qx = x                                       # 題號固定的左邊位置
            cur = exp
            blocks[cur] = [{"t": mm.group(2), "wrapped": wrapped, "x": x,
                            "xt": L[1]["x0"] if len(L) > 1 else None}]
            exp += 1
            continue
        if cur:
            blocks[cur].append({"t": t, "wrapped": wrapped, "x": x})
        elif grp:
            groups[grp].append(plain)
    passages = {k: " ".join(v) for k, v in groups.items()}

    qs = {}
    pending = None                                           # 沒有「請依下文回答」標題時，接在選項後面的短文
    for n in range(1, n_total + 1):
        b = blocks.get(n)
        q = {"n": n, "stem": "", "options": [], "flags": [], "method": ""}
        qs[n] = q
        if not b:
            q["flags"].append("HARD:no_block")
            continue
        incoming, new_tail = pending, None                   # incoming = 前面題目留下、尚未用掉的短文
        last_mark = max((i for i, l in enumerate(b) if re.search("[" + MKALL + "]", l["t"])), default=None)
        if last_mark is not None:
            end = last_mark
            while end + 1 < len(b) and b[end]["wrapped"]:    # 最後一個選項折行時，下一行仍屬選項
                end += 1
            tail_lines = b[end + 1:]
            if tail_lines:
                new_tail = clean(" ".join(l["t"] for l in tail_lines))
                b = b[:end + 1]
        pending = new_tail or incoming
        s = ""
        for ln in b:                                        # 接回折行（標記法用）
            if s and not ln["t"].startswith("\x00"):
                s += "" if re.search(r"[\u4e00-\u9fff，。？：；）]$", s) else " "
            s += ln["t"]
        marks = re.findall("[" + MKALL + "]", s)
        opts = stem = None
        if len(marks) in (4, 5):                             # 依序出現的標記 = A、B、C、D（若有第五個 = E）
            nopt = len(marks)
            parts = re.split("[" + MKALL + "]", s)
            cand = [clean(p) for p in parts[1:]]
            if all(cand):
                stem, opts, q["method"] = parts[0].lstrip("\x00"), cand, "marker"
            else:                                           # 標記集中、文字在後面
                tail = [clean(z) for z in parts[-1].split("\x00") if clean(z)]
                if len(tail) == nopt:
                    stem, opts, q["method"] = parts[0].lstrip("\x00"), tail, "marker_cluster"
        elif not marks:
            # 沒有選項標記的版面：題幹行的縮排與選項行不同；選項行逐行切片段
            first = b[0]
            sx = first.get("xt")
            raw_first = [z for z in first["t"].split("\x00") if z.strip()]
            if len(b) == 1 and len(raw_first) == 4:          # 克漏字：整題只有一行，四個選項
                stem_raw, opts, q["method"] = "", [clean(z) for z in raw_first], "lines_single"
            else:
                stem_parts, opt_lines = [first["t"]], []
                for ln in b[1:]:
                    if sx is not None and not opt_lines and abs(ln["x"] - sx) <= 4:
                        stem_parts.append(ln["t"])
                    else:
                        opt_lines.append(ln)
                pieces = []                                   # (文字, 該行是否折行, 是否單一片段)
                for ln in opt_lines:
                    parts = [clean(z) for z in ln["t"].split("\x00") if clean(z)]
                    for i, z in enumerate(parts):
                        pieces.append([z, ln["wrapped"] and len(parts) == 1, len(parts) == 1])
                if len(pieces) == 4:
                    cand = pieces
                elif len(pieces) > 4:
                    need = len(pieces) - 4
                    idx = [i for i, z in enumerate(pieces[:-1]) if z[1]]
                    if len(idx) == need:                      # 折行行數剛好對得上才接回
                        cand = []
                        skip = set()
                        for i in idx:
                            skip.add(i + 1)
                        for i, z in enumerate(pieces):
                            if i in skip:
                                cand[-1][0] = glue(cand[-1][0], z[0])
                            else:
                                cand.append([z[0], z[1], z[2]])
                    else:
                        cand = None
                else:
                    cand = None
                if cand and len(cand) == 4:
                    stem_raw = ""
                    for sp in stem_parts:
                        stem_raw = glue(stem_raw, sp) if stem_raw else sp
                    opts, q["method"] = [z[0] for z in cand], "lines"
                else:
                    q["flags"].append("HARD:option_boundary_ambiguous")
                    q["raw"] = clean(s)[:300]
            if opts is not None:
                stem = stem_raw
        if opts is None:
            q["flags"].append(f"HARD:split_failed(marks={len(marks)})")
            q["raw"] = clean(s)[:300]
            continue
        q["stem"], q["options"] = stem, opts
        q["stem"] = fill_blank(stem)
        stem = q["stem"]
        _orig = re.sub(r"[\ue000-\uf8ff\x00\s_]", "", s)
        _now = re.sub(r"[\s_]", "", stem + "".join(opts))
        if _orig != _now:
            q["flags"].append("HARD:text_not_conserved")
        for g, txt in passages.items():
            if g[0] <= n <= g[1]:
                q["passage"] = txt
        if not stem and "passage" not in q and incoming:
            q["passage"] = incoming                          # 克漏字：短文在前一題的選項後面
            q["flags"].append("SOFT:passage_without_header")
        elif stem:
            pending = new_tail
        if len(opts) not in (4, 5):
            q["flags"].append("HARD:options_not_4_or_5")
        elif len(opts) == 5:
            q["flags"].append("SOFT:five_options")           # 有 E 選項：少見，提醒你看一眼
        q["labels"] = list("ABCDE")[:len(opts)]
        if any(not o for o in opts):
            q["flags"].append("HARD:empty_option")
        if len(set(opts)) != len(opts):
            q["flags"].append("HARD:duplicate_options")
        if not stem and "passage" not in q:
            q["flags"].append("HARD:stem_empty")
        allt = stem + "".join(opts)
        if re.search("[\ue000-\uf8ff]", allt):
            q["flags"].append("HARD:private_use_chars")
        if "代號" in allt or "頁次" in allt:
            q["flags"].append("HARD:header_leak")
        if any(len(o) > 300 for o in opts):
            q["flags"].append("SOFT:very_long_option")
        if FIG_RE.search(allt):
            q["flags"].append("SOFT:figure_keyword")
    return qs, expected, passages

# ---------------------------------------------------------------- 解析：答案
FW = str.maketrans("ＡＢＣＤＥ", "ABCDE")

def parse_accepted_answer_notes(text):
    """Parse official correction notes while preserving complete tokens such as AD and ABC."""
    t = text.translate(FW)
    accepted = {}
    pattern = re.compile(
        r"第(\d+)題[^，。；\n]*?答\s*"
        r"([A-E]{1,5}(?:\s*(?:或|、|及|,|，)\s*[A-E]{1,5})*)"
        r"\s*(?:者)?(?:均)?給分"
    )
    for m in pattern.finditer(t):
        tokens = re.findall(r"[A-E]{1,5}", m.group(2))
        if tokens:
            accepted[int(m.group(1))] = list(dict.fromkeys(tokens))
    for m in re.finditer(r"第(\d+)題[^，。；\n]*?(一律給分|均給分|送分)", t):
        accepted.setdefault(int(m.group(1)), ["ALL"])
    return accepted

def extract_official_correction_reasons(text):
    """Extract the official per-question correction/disposition clause for display."""
    t = text.translate(FW)
    reasons = {}
    pattern = re.compile(r"(第(\d+)題[^，。；\n]*?(?:均給分|一律給分|送分))")
    for m in pattern.finditer(t):
        reasons[int(m.group(2))] = clean(m.group(1))
    return reasons


def parse_official_correction_reasons(path):
    """Read the answer PDF and return the official correction note text by question."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        text = "\n".join((page.extract_text() or "") for page in pdf.pages)
    return extract_official_correction_reasons(text)


def parse_answers(path):
    """兩種獨立讀法：(1) 依座標對回題號；(2) 依閱讀順序（由上到下、由左到右）依序編號。"""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[0]
        words = p.extract_words(x_tolerance=1.5)
        text = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
    nums = [w for w in words if re.match(r"^(第\d+題|\d{2})$", w["text"])]
    al = [w for w in words if re.match(r"^[A-E#]{1,5}$", w["text"])]
    ans = {}
    for a in al:
        ax = (a["x0"] + a["x1"]) / 2
        c = [(abs((n["x0"] + n["x1"]) / 2 - ax) + 0.3 * abs(n["top"] - a["top"]), n)
             for n in nums if abs(n["top"] - a["top"]) < 45 and abs((n["x0"] + n["x1"]) / 2 - ax) < 20]
        if c:
            n = min(c, key=lambda t: t[0])[1]
            ans.setdefault(int(re.search(r"\d+", n["text"]).group()), a["text"])
    seq = {}
    ordered = []
    for L in cluster_lines(al):
        ordered += [w["text"] for w in L]
    for i, t in enumerate(ordered, 1):
        seq[i] = t
    conflicts = sorted(n for n in set(ans) | set(seq) if ans.get(n) != seq.get(n))
    accepted = parse_accepted_answer_notes(text)
    return ans, accepted, conflicts

# ---------------------------------------------------------------- 組合一份試卷
def build_paper(q_path, a_path, meta):
    qs, expected, passages = parse_exam(q_path)
    subject = meta.get("subject", "")
    for q in qs.values():
        if should_flag_latin_blank(q.get("stem", ""), subject):
            q["flags"].append("SOFT:latin_blank_unverified")
    ans, accepted, conflicts = parse_answers(a_path)
    correction_reasons = parse_official_correction_reasons(a_path)
    paper_flags = []
    nfail = sum(1 for q in qs.values() if any(f.startswith("HARD") for f in q["flags"]))
    if qs and nfail / len(qs) > 0.2:
        paper_flags.append(f"HARD:layout_unsupported({nfail}/{len(qs)} questions failed)")
    if expected and len(qs) != expected:
        paper_flags.append("HARD:count_mismatch_exam")
    if expected and len(ans) != expected:
        paper_flags.append(f"HARD:count_mismatch_answers({len(ans)}/{expected})")
    for n, q in qs.items():
        if n in conflicts:
            q["flags"].append("HARD:answer_reading_disagree")
        a = ans.get(n)
        if a is None:
            q["flags"].append("HARD:answer_missing")
            continue
        # Preserve the official correction/disposition note for every affected
        # question, including cases whose answer grid still contains A-E.
        if n in correction_reasons:
            q["official_correction_reason"] = correction_reasons[n]
        if a == "#":
            acc = accepted.get(n)
            q["answer"] = None
            q["accepted_patterns"] = acc or []
            q["accepted_answers"] = acc or []
            if acc and acc != ["ALL"] and len(acc) == 1:      # 更正為單一答案
                q["answer"] = acc[0]
                q["flags"].append("SOFT:corrected_answer")
            else:
                q["flags"].append("SOFT:multi_answer" if acc else "HARD:correction_note_unparsed")
        else:
            q["answer"] = a
            q["accepted_answers"] = [a]
            if len(a) == 1:
                q["accepted_patterns"] = [a]
            if q["options"] and any(ch > chr(64 + len(q["options"])) for ch in a):
                q["flags"].append("HARD:answer_not_in_options")
            if len(a) > 1:                                    # 複選題（我還沒有實際樣本驗證）
                q["answer_set"] = sorted(set(a))
                q["accepted_answers"] = []
                q["flags"].append("SOFT:multi_select_unverified")
    out = {"meta": meta, "expected_count": expected, "parser_version": PARSER_VERSION,
           "paper_flags": paper_flags, "questions": [qs[k] for k in sorted(qs)]}
    return out

def severity(flags):
    if any(f.startswith("HARD") for f in flags):
        return "REVIEW"
    if flags:
        return "CAUTION"
    return "OK"

# ---------------------------------------------------------------- 主流程
def normalize_subject_name(value):
    """Return the official subject's base name, excluding its parenthetical scope note."""
    return re.sub(r"[（(].*", "", value or "").strip()


def read_csv(path, subject, qtype, year=None):
    """Read eligible multiple-choice source rows.

    subject='all' includes every subject while retaining the requested question type.
    The default CLI subject remains 法學知識與英文 for backward compatibility.
    """
    from source_exclusions import excluded_url_pairs
    excluded_pairs = excluded_url_pairs()
    rows = []
    all_subjects = str(subject).strip().lower() in ("all", "*")
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            subj = normalize_subject_name(r.get("科目全名", ""))
            subject_matches = all_subjects or subj == subject
            year_matches = year is None or str(r.get("考試年度", "")).strip() == str(year).strip()
            if (subject_matches and year_matches and r.get("試題型態") == qtype
                    and r.get("測驗式試題答案網址")
                    and (r.get("試題網址", ""), r.get("測驗式試題答案網址", "")) not in excluded_pairs):
                rows.append(r)
    return rows

def paper_key_for_row(row):
    """Stable identity for one exact official question/answer PDF pair."""
    question_url = row.get("試題網址", "")
    answer_url = row.get("測驗式試題答案網址", "")
    code, category, session, _ = parse_url(question_url)
    digest = sha256((question_url + "\\n" + answer_url).encode("utf-8"))[:10]
    parts = [part for part in (code, category, session) if part]
    return "_".join(parts + [digest]) if parts else f"paper_{digest}"


def group_rows(rows):
    """Keep each distinct official question/answer URL pair as its own paper."""
    groups = {}
    for row in rows:
        key = paper_key_for_row(row)
        groups.setdefault(key, []).append(row)
    return groups

def write_outputs(work, results):
    out = os.path.join(work, "output")
    os.makedirs(os.path.join(out, "papers"), exist_ok=True)
    review, tot, ok, caution, rev = [], 0, 0, 0, 0
    for key, paper in results.items():
        with open(os.path.join(out, "papers", f"{key}.json"), "w", encoding="utf-8") as f:
            json.dump(paper, f, ensure_ascii=False, indent=1)
        m = paper["meta"]
        src = [m.get("exam", "")[:30], m.get("level", ""), m.get("year", ""),
               os.path.basename(m.get("question_url", "")) and m.get("question_url", ""), m.get("answer_url", "")]
        for pf in paper["paper_flags"]:
            review.append([key, "(整份試卷)", "REVIEW", pf, "", "", ""] + src)
        for q in paper["questions"]:
            tot += 1
            sv = severity(q["flags"])
            ok += sv == "OK"; caution += sv == "CAUTION"; rev += sv == "REVIEW"
            if sv != "OK":
                prev = (q.get("stem") or q.get("raw") or "")[:60]
                opts = " | ".join(o[:25] for o in q.get("options", []))
                ans = q.get("answer") or ",".join(q.get("accepted_answers", [])) or ""
                review.append([key, q["n"], sv, ";".join(q["flags"]), prev, opts, ans] + src)
    with open(os.path.join(out, "review_list.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["paper", "question", "severity", "flags", "stem_preview", "options_preview", "answer",
                    "exam", "level", "year", "question_pdf_url", "answer_pdf_url"])
        w.writerows(sorted(review, key=lambda r: (r[2] != "REVIEW", r[0], str(r[1]))))
    five = sum(1 for pp in results.values() for q in pp["questions"] if len(q["options"]) == 5)
    summ = (f"試卷數：{len(results)}\n題目數：{tot}\n有 E 選項（5 個選項）的題數：{five}\n"
            f"OK（無旗標）：{ok}\nCAUTION（僅輕微旗標）：{caution}\nREVIEW（需人工確認）：{rev}\n"
            f"解析程式版本：{PARSER_VERSION}\n")
    with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(summ)
    print(summ)

def download_group(key, rows, work, manifest, verify=0, state=None):
    """Download the exact question/answer pair represented by this paper key."""
    r0 = rows[0]
    new = 0

    def g(url):
        nonlocal new
        was_ok = manifest.get(url, {}).get("status") == "ok"
        path, digest = get_file(url, work, manifest, "")
        if path and not was_ok:
            new += 1
        return path, digest

    qp, qh = g(r0["試題網址"])
    if not qp:
        return None, None, None, None, new
    ap, ah = g(r0["測驗式試題答案網址"])
    return qp, ap, qh, ah, new

def source_record(row):
    """Keep every official exam/class row linked to its shared PDF pair."""
    return {
        "source_key": paper_key_for_row(row),
        "exam": row.get("考試名稱", ""), "level": row.get("等級分類", ""),
        "exam_level": row.get("考試及等別", ""), "year": row.get("考試年度", ""),
        "subject": row.get("科目全名", ""), "exam_code": row.get("考試代碼", ""),
        "class_code": row.get("類科代碼", ""), "class_name": row.get("類科組別", ""),
        "session": row.get("節次", ""), "question_url": row.get("試題網址", ""),
        "answer_url": row.get("測驗式試題答案網址", ""), "note": row.get("備註", ""),
    }


def make_meta(key, r0, qh, ah, source_rows=None):
    rows = source_rows or [r0]
    sources, seen = [], set()
    for row in rows:
        record = source_record(row)
        identity = (record["question_url"], record["answer_url"], record["class_code"],
                    record["class_name"], record["exam_level"], record["subject"])
        if identity not in seen:
            seen.add(identity)
            sources.append(record)
    return {"key": key, "exam": r0.get("考試名稱", ""), "level": r0.get("等級分類", ""),
            "year": r0.get("考試年度", ""), "subject": r0.get("科目全名", ""),
            "question_url": r0.get("試題網址", ""),
            "answer_url": r0.get("測驗式試題答案網址", ""),
            "question_sha256": qh, "answer_sha256": ah, "note": r0.get("備註", ""),
            "sources": sources}


def collapse_ready_by_content(ready):
    """Parse each verified question/answer PDF content pair once, retaining all official aliases."""
    grouped = {}
    for item in ready:
        key, paper_key, row, qp, ap, qh, ah = item[:7]
        source_rows = item[7] if len(item) > 7 else [row]
        identity = (qh, ah) if qh and ah else ("unverified", paper_key)
        grouped.setdefault(identity, []).append((item, source_rows))
    collapsed = []
    for entries in grouped.values():
        entries.sort(key=lambda pair: pair[0][1])
        chosen = entries[0][0]
        merged_rows = [row for _, rows in entries for row in rows]
        collapsed.append((chosen[0], chosen[1], chosen[2], chosen[3], chosen[4],
                          chosen[5], chosen[6], merged_rows))
    return sorted(collapsed, key=lambda item: (item[2].get("考試年度", ""), item[1]), reverse=True)

def build_cached(work, key, r0, qp, ap, qh, ah):
    """解析一份試卷；檔案內容與解析程式版本都沒變時，直接用上次的結果（快取）。"""
    cdir = os.path.join(work, "cache")
    os.makedirs(cdir, exist_ok=True)
    cp = os.path.join(cdir, f"{key}_{(qh or 'x')[:8]}_{(ah or 'x')[:8]}_v{PARSER_VERSION}.json")
    if qh and ah and os.path.exists(cp):
        with open(cp, encoding="utf-8") as f:
            return json.load(f), True
    paper = build_paper(qp, ap, make_meta(key, r0, qh, ah))
    if qh and ah:
        with open(cp, "w", encoding="utf-8") as f:
            json.dump(paper, f, ensure_ascii=False)
    return paper, False

def cache_path(work, key, qh, ah):
    return os.path.join(work, "cache", f"{key}_{(qh or 'x')[:8]}_{(ah or 'x')[:8]}_v{PARSER_VERSION}.json")

def parse_phase(work, ready, workers=0):
    """Parse each unique verified content pair once; retain every source alias in paper metadata."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    os.makedirs(os.path.join(work, "cache"), exist_ok=True)
    source_count = len(ready)
    ready = collapse_ready_by_content(ready)
    print(f"  來源 PDF 配對 {source_count} 組；依 SHA-256 合併後需解析 {len(ready)} 組。")
    results, todo, parse_errors, metas = {}, [], [], {}
    for item in ready:
        key, r0, qh, ah = item[1], item[2], item[5], item[6]
        rows = item[7] if len(item) > 7 else [r0]
        meta = make_meta(key, r0, qh, ah, rows)
        metas[key] = meta
        cp = cache_path(work, key, qh, ah)
        if qh and ah and os.path.exists(cp):
            with open(cp, encoding="utf-8") as f:
                paper = json.load(f)
            paper["meta"] = meta
            results[key] = paper
            with open(cp, "w", encoding="utf-8") as f:
                json.dump(paper, f, ensure_ascii=False)
        else:
            todo.append(item)
    print(f"  快取命中 {len(results)} 份；需要解析 {len(todo)} 份。")
    t_all = time.time()
    if todo:
        w = workers if workers > 0 else max(1, min(4, os.cpu_count() or 1))
        print(f"  使用 {w} 個處理程序同時解析。")
        with ProcessPoolExecutor(max_workers=w) as ex:
            futs = {ex.submit(build_paper, it[3], it[4], metas[it[1]]): it for it in todo}
            for fut in as_completed(futs):
                item = futs[fut]
                key, qh, ah = item[1], item[5], item[6]
                try:
                    paper = fut.result()
                    results[key] = paper
                    if qh and ah:
                        with open(cache_path(work, key, qh, ah), "w", encoding="utf-8") as f:
                            json.dump(paper, f, ensure_ascii=False)
                    print(f"  解析完成 {key}", flush=True)
                except Exception as e:
                    parse_errors.append((key, str(e)))
                    print(f"  解析失敗 {key}：{e}", flush=True)
    print(f"解析完成，共 {time.time() - t_all:.0f} 秒。")
    ordered = {it[1]: results[it[1]] for it in ready if it[1] in results}
    write_outputs(work, ordered)
    if parse_errors:
        raise RuntimeError(f"{len(parse_errors)} 份試卷解析失敗：{parse_errors[:10]}")

def cmd_run(a):
    work = a.work
    os.makedirs(os.path.join(work, "pdf"), exist_ok=True)
    rows = read_csv(a.csv, a.subject, a.type, a.year)
    groups = group_rows(rows)
    keys = sorted(groups, key=lambda key: (groups[key][0].get("考試年度", ""), key), reverse=True)
    if a.limit:
        keys = keys[:a.limit]
    print(f"符合條件的來源列：{len(rows)}；不同官方試題／答案 PDF 組合：{len(groups)}；本次處理：{len(keys)}")
    mpath = os.path.join(work, "manifest.csv")
    manifest = load_manifest(mpath)
    ready, failed_keys, consecutive_fails, aborted = [], [], 0, False
    print("=== 第一階段：下載（已下載的檔案會依 manifest 與本機檔案略過）===")
    try:
        for i, key in enumerate(keys, 1):
            try:
                qp, ap, qh, ah, new = download_group(key, groups[key], work, manifest)
            except Exception as e:
                print(f"  下載出錯：{e}")
                qp = ap = None
                new = 0
            save_manifest(mpath, manifest)
            if qp and ap:
                consecutive_fails = 0
                ready.append((key, key, groups[key][0], qp, ap, qh, ah, groups[key]))
                print(f"下載 [{i}/{len(keys)}] {key}  " +
                      (f"新下載 {new} 個檔案" if new else "已有檔案，略過"), flush=True)
            else:
                failed_keys.append(key)
                consecutive_fails += 1
                print(f"下載 [{i}/{len(keys)}] {key}  失敗", flush=True)
                if consecutive_fails >= 3:
                    print("連續 3 組來源下載失敗，停止本年度批次；已完成的下載進度已保存。")
                    aborted = True
                    break
    except KeyboardInterrupt:
        save_manifest(mpath, manifest)
        print("\\n已中斷，下載進度已儲存。重新執行同一指令即可續跑。")
        raise SystemExit(130)

    print("=== 第二階段：解析（使用版本與檔案雜湊相符的快取）===")
    parse_phase(work, ready, a.workers)
    if failed_keys or aborted:
        raise RuntimeError(
            f"下載未完整：失敗 {len(failed_keys)} 組；"
            f"已解析成功 {len(ready)} 組。重新執行相同年度即可續跑。"
        )

def cmd_parse(a):
    """只重跑解析：使用已下載的 PDF，不連網。"""
    work = a.work
    rows = read_csv(a.csv, a.subject, a.type, a.year)
    groups = group_rows(rows)
    manifest = load_manifest(os.path.join(work, "manifest.csv"))
    ready = []
    missing = []
    for key, rs in groups.items():
        r0 = rs[0]
        qc, cq, sq, tq = parse_url(r0["試題網址"])
        ac, ca, sa, ta = parse_url(r0["測驗式試題答案網址"])
        q_file = manifest.get(r0["試題網址"], {}).get("file") or f"{qc}_{cq}_{sq}_{tq}.pdf"
        a_file = manifest.get(r0["測驗式試題答案網址"], {}).get("file") or f"{ac}_{ca}_{sa}_{ta}.pdf"
        qp = os.path.join(work, "pdf", q_file)
        ap = os.path.join(work, "pdf", a_file)
        if os.path.exists(qp) and os.path.exists(ap):
            ready.append((key, key, r0, qp, ap,
                          manifest.get(r0["試題網址"], {}).get("sha256"),
                          manifest.get(r0["測驗式試題答案網址"], {}).get("sha256"), rs))
        else:
            missing.append(key)
    ready.sort(key=lambda t: (t[2].get("考試年度", ""), t[0]), reverse=True)
    print(f"已下載、可解析的官方 PDF 組合：{len(ready)} 份（來源共 {len(groups)} 份；缺檔 {len(missing)} 份）。")
    parse_phase(work, ready, a.workers)
    if missing:
        print(f"略過 {len(missing)} 組尚未下載的 PDF；parse 模式只重新解析本機已存在的來源，不會下載。")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "parse"])
    ap.add_argument("--csv", default="ExamQandA_Csv.csv")
    ap.add_argument("--subject", default="法學知識與英文", help="科目名稱；指定 all 可一次處理所有科目（仍受 --type 限制）")
    ap.add_argument("--type", default="測驗題")
    ap.add_argument("--year", default=None, help="只處理指定民國年度，例如 115；預設不限年度")
    ap.add_argument("--work", default="work")
    ap.add_argument("--limit", type=int, default=0, help="只處理前 N 份不同試卷（測試用）")
    ap.add_argument("--verify", type=int, default=0, help="舊版相容參數；新版會逐一保留所有不同的官方 PDF 來源")
    ap.add_argument("--workers", type=int, default=0, help="同時解析的處理程序數（預設自動，最多 4）")
    a = ap.parse_args()
    (cmd_run if a.cmd == "run" else cmd_parse)(a)

if __name__ == "__main__":
    main()
