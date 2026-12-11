#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
考選部測驗題：下載 -> 轉成題目 -> 檢查 -> 輸出「題庫 JSON」與「待人工確認清單」

用法（先安裝一次：pip install pdfplumber）：
  # 先小量測試：只處理 10 份不同試卷，並抽查「不同類科的檔案是否相同」
  python exam_pipeline.py run --csv ExamQandA_Csv.csv --limit 10 --verify 3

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

PARSER_VERSION = "0.3"
MK = "\ue18c\ue18d\ue18e\ue18f"          # 選項前的隱形標記字元（有些試卷用）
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
    """回傳 (本機路徑, sha256)；已下載過就直接用。"""
    code, c, s, t = parse_url(url)
    fn = f"{code}_{c}_{s}_{t}.pdf"
    dest = os.path.join(work, "pdf", fn)
    row = manifest.get(url)
    if row and row.get("status") == "ok" and os.path.exists(dest):
        return dest, row["sha256"]
    data = fetch(url, dest)
    if data is None:
        manifest[url] = {"url": url, "file": fn, "status": "failed",
                         "downloaded_at": datetime.now().isoformat(timespec="seconds")}
        return None, None
    h = sha256(data)
    manifest[url] = {"url": url, "file": fn, "sha256": h, "bytes": len(data), "status": "ok",
                     "downloaded_at": datetime.now().isoformat(timespec="seconds")}
    return dest, h

# 有些試卷把「括號數字」放在私用字元區
PUA_FIX = {0xE129: "㈠", 0xE12A: "㈡", 0xE12B: "㈢"}
IMG_TEXT = "\ue1fe"                        # 補上的記號：這裡有一段文字是圖片，抽不出來

def image_ink_width(im):
    """回傳圖片實際有墨水的寬度（點）。只有選項字母的圖約 10 點；超過代表圖裡還有文字。"""
    try:
        from pdfminer.pdftypes import resolve1
        sm = resolve1(im["stream"].attrs.get("SMask"))
        if sm is None or sm["BitsPerComponent"] != 1:
            return None
        w, h, data = sm["Width"], sm["Height"], sm.get_data()
        row = (w + 7) // 8
        bits = 0
        for i in range(h):                    # 把每一列疊在一起，找最右邊有墨水的位置
            bits |= int.from_bytes(data[i * row:(i + 1) * row], "big")
        bits >>= row * 8 - w                  # 去掉每列結尾的補位位元（不是圖的內容）
        if not bits:
            return 0
        last = w - (bits & -bits).bit_length() + 1
        return last / w * (im["x1"] - im["x0"])
    except Exception:
        return None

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
                if not 6 <= ih <= 20:
                    continue
                ink = image_ink_width(im)
                if ink is not None and ink > 16:             # 圖裡有文字：做記號，之後一定要人工處理
                    ws.append({"text": "\ue1ff" + IMG_TEXT, "x0": im["x0"], "x1": im["x1"],
                               "top": im["top"], "bottom": im["bottom"]})
                elif 8 <= iw <= 40:
                    ws.append({"text": "\ue1ff", "x0": im["x0"], "x1": im["x1"],
                               "top": im["top"], "bottom": im["bottom"]})
            for w in ws:
                w["text"] = w["text"].translate(PUA_FIX)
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
    """英文題幹裡的寬間距通常是空格（底線在文字層消失），補回 _____。中文題幹不動。"""
    plain = stem_raw.replace("\x00", " ")
    alpha = sum(ch.isascii() and ch.isalpha() for ch in plain)
    if alpha / max(1, len(plain)) > 0.5 and "\x00" in stem_raw and "_" not in stem_raw:
        stem_raw = re.sub(r"\s*\x00\s*", " _____ ", stem_raw.strip("\x00"))
    return clean(stem_raw)

def is_blank_in_passage(lines, li, n, x, rest):
    """篇章結構的短文裡，空格編號可能剛好在行首。若後面更靠左處有「同號且緊接選項」的行，這行就不是題目。"""
    starts_mark = re.compile("^\x00?[" + MKALL + "]")
    if starts_mark.match(rest):
        return False
    for L, _ in lines[li + 1:]:
        m = re.match(r"^(\d{1,3})(?!\d)[\x00 ]?(.*)$", join_line(L))
        if m and int(m.group(1)) == n and L[0]["x0"] < x - 4 and starts_mark.match(m.group(2)):
            return True
    return False

def parse_exam(path):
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
        if re.search(r"(回答\s*第\s*\d+\s*題?\s*(至|～|~|-|到)\s*第?\s*\d+\s*題"
                     r"|^\s*第\s*\d+\s*題?\s*(至|～|~|-|到)\s*第?\s*\d+\s*題\s*為\s*(題組|篇章結構))", plain) and exp > 1:
            nums = re.findall(r"\d+", plain)
            grp = (int(nums[0]), int(nums[-1]))
            groups[grp] = []
            cur = None
            continue
        mm = re.match(r"^(\d{1,3})(?!\d)[\x00 ]?(.*)$", t)
        if mm and int(mm.group(1)) == exp and exp <= n_total and \
                ((qx is None and x < 80) or (qx is not None and abs(x - qx) <= 8)) and \
                not is_blank_in_passage(lines, li, exp, x, mm.group(2)):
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
    passages = {k: " ".join(v).replace(IMG_TEXT, "[圖片文字]") for k, v in groups.items()}

    qs = {}
    pending = None                                           # 沒有「請依下文回答」標題時，接在選項後面的短文
    for n in range(1, n_total + 1):
        b = blocks.get(n)
        q = {"n": n, "stem": "", "options": [], "flags": [], "method": ""}
        qs[n] = q
        if not b:
            q["flags"].append("HARD:no_block")
            continue
        has_img = any(IMG_TEXT in l["t"] for l in b)
        if has_img:
            q["flags"].append("HARD:image_text")
            b = [dict(l, t=l["t"].replace(IMG_TEXT, "")) for l in b]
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
        if has_img:
            bits = re.split("[" + MKALL + "]", s)
            q["_stem"] = fill_blank(bits[0].lstrip("\x00"))
            q["_frags"] = [clean(p) for p in bits[1:]]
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
        if len(stem) > 600:
            q["flags"].append("SOFT:very_long_stem")          # 可能把短文黏進題幹
        if any(len(o) > 300 for o in opts):
            q["flags"].append("SOFT:very_long_option")
        if FIG_RE.search(allt):
            q["flags"].append("SOFT:figure_keyword")
        ascii_ratio = sum(ch.isascii() and ch.isalpha() for ch in stem) / max(1, len(stem))
        if stem and ascii_ratio > 0.5 and "_" not in stem and not stem.rstrip().endswith(("?", "？")) \
                and not re.match(r"^(According|Which|What|Who|Why|How|The passage|It can)", stem):
            q["flags"].append("SOFT:english_blank_unverified")
    return qs, expected, passages

# ---------------------------------------------------------------- 解析：答案
FW = str.maketrans("ＡＢＣＤ", "ABCD")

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
    accepted = {}
    t2 = text.translate(FW)
    for m in re.finditer(r"第(\d+)題[^，。；\n]*?答([A-E、或及,\s]+?)(?:者)?(?:均)?給分", t2):
        accepted[int(m.group(1))] = sorted(set(re.findall("[A-E]", m.group(2))))
    for m in re.finditer(r"第(\d+)題[^，。；\n]*?(一律給分|均給分|送分)", t2):
        accepted.setdefault(int(m.group(1)), ["ALL"])
    return ans, accepted, conflicts

# ---------------------------------------------------------------- 圖片文字的人工抄錄
# 這些選項在 PDF 裡是圖片，由 AI 看原卷抄錄。只套用在內容完全相同（雜湊值相符）的試題檔。
IMAGE_FIXES = {
    "5d3cbc1f347964902c19469940172d9f790ed3e39f8d4ed677dfca9eee93ba54": {   # 103080_201_0111_Q.pdf
        25: ["1 年", "2 年", "5 年", "15 年"],
        29: ["5 萬股", "20 萬股", "25 萬股", "30 萬股"],
        31: ["adjacent", "rampant", "stormy", "succinct"],
        32: ["critical", "flexible", "potential", "striking"],
        33: ["contemplated", "dedicated", "fabricated", "stipulated"],
        34: ["advocated", "enchanted", "patronized", "retrieved"],
        35: ["assemblies", "liabilities", "overheads", "premises"],
        36: ["perceptibility", "reticence", "senility", "unanimity"],
        37: ["facades", "interiors", "peasants", "securities"],
        39: ["Being addicted to something makes you weak.", "The power of any addiction excels your will to control it.", "Addiction is something strong, but you can always control it.", "You always know whether you get addicted to something or not."],
        40: ["The species that respond are not only the most intelligent but also the strongest.", "The species that survive are not the strongest, nor the cleverest, but the most adaptable.", "The strongest are the species that are the most intelligent and most responsive to survival.", "The most intelligent are the species that are the most responsive to strong change and survive."],
        41: ["The original corn ears were three or four centimeters long.", "We have corn with large ears because of selective breeding.", "Biological advances help produce varieties of corn.", "Corn can hardly adapt itself."],
        42: ["Farmers have nothing to do with raising our standard of living.", "Thanks to selective breeding, animal breeders raise more fatty chickens.", "Biological advances in food production give us a higher standard of living.", "Sweet corn and popcorn add variety to our lifestyle."],
        43: ["To raise pigs for a high yield of meat and a high yield of fat.", "To raise pigs for a low yield of meat and a high yield of fat.", "To raise pigs for a high yield of meat and a low yield of fat.", "To raise pigs for producing more piglets."],
        44: ["The history of horror movies", "The production of a good horror movie", "The experience of watching horror movies", "The distinction between good and bad horror movies"],
        45: ["The audience will be thrilled all the time.", "The audience will sympathize with the victims.", "The audience will follow the murderer’s point of view.", "The audience will have a prejudice against female victims."],
        46: ["Men", "Women", "Both men and women", "Monsters and maniacs"],
        47: ["However, the most productive use of one’s time depends on the skills that others can provide.", "What is even more valuable is the time taken away from managing the company.", "The existence of prices and wages makes it possible to answer these questions.", "The same lesson applies to a country."],
        48: ["Evidently, she loves to cook.", "However, the most productive use of one’s time depends on the skills that others can provide.", "The same lesson applies to a country.", "But of course, just the opposite is true."],
        49: ["What is even more valuable is the time taken away from managing the company.", "However, the most productive use of one’s time depends on the skills that others can provide.", "The existence of prices and wages makes it possible to answer these questions.", "But of course, just the opposite is true."],
        50: ["The same lesson applies to a country.", "But of course, just the opposite is true.", "What is even more valuable is the time taken away from managing the company.", "The existence of prices and wages makes it possible to answer these questions."],
    },
    "ab842b4bf5a7f4c24cc13788344b85833eda99edd47979307cb6c35c6df2be2f": {   # 103080_401_0112_Q.pdf
        1: ["英國", "美國", "日本", "德國"],
        2: ["公民自決", "全民投票", "自治條款", "民族意願"],
        3: ["租稅國原則", "社會福利國", "民主原則", "聯邦國原則"],
        4: ["除現行犯外，非經司法或警察機關依法定程序，不得逮捕拘禁人民", "依層級化法律保留之原理，人身自由只能以憲法限制之，不得以法律限制之", "除刑法上之犯罪外，法院一律不得拘束人身自由", "人民遭受任何機關非法逮捕拘禁時，其本人或他人得向監察院聲請追究，監察院不得拒絕"],
        5: ["生存權", "參政權", "平等權", "訴訟權"],
        6: ["司法院解釋之態度歷來皆認為死刑違憲", "對於罹患醫學上不治之症之患者，醫師即便得其承諾，亦不得用藥物合法幫助患者自殺", "懷孕婦女經診斷患有礙優生之傳染性疾病者，得自願施行人工流產", "國家為改良農民之生活，增進其生產技能，應制定保護農民之法律，實施保護農民之政策"],
        7: ["不分宗教在法律上一律平等", "不分黨派在法律上一律平等", "不分男女在法律上一律平等", "不分學歷在法律上一律平等"],
    },
    "e2a8ef1e43fd367aeb0def9a001d4f9ea3afe8895c9b30366f4aabfb0da814b6": {   # 104120_141_0309_Q.pdf
        2: ["依現行法律規定，經褫奪公權者，喪失行使選舉、罷免、創制、複決之資格", "政黨比例代表席次及政黨門檻規定，因扼殺小黨參政，大法官解釋認為已違反選舉平等原則", "預算、租稅、投資、薪俸及人事事項，得作為公民投票之提案", "公民投票，係屬直接民主，僅能在憲法所決定之間接民主下，補充代議民主的漏洞"],
        30: ["我國憲法明文規定條約之生效要件", "地方自治法規不得牴觸憲法", "行政規則與法規命令不同", "緊急命令之效力通常等同於法律，甚至得變更或停止法律適用"],
    },
}

def apply_fixes(qs, passages, q_path):
    with open(q_path, "rb") as f:
        fixes = IMAGE_FIXES.get(sha256(f.read()), {})
    for n, q in qs.items():
        stem, frags = q.pop("_stem", None), q.pop("_frags", None)
        opts = fixes.get(n)
        if opts is None or frags is None or len(frags) != len(opts):
            continue
        if not all(norm(a) in norm(b) for a, b in zip(frags, opts)):   # 抽得到的殘字必須對得上
            continue
        q["stem"], q["options"], q["labels"] = stem, list(opts), list("ABCD")
        q["method"] = "manual_image"
        q["flags"] = ["SOFT:manual_transcription"]
        q.pop("raw", None)
        for g, txt in passages.items():
            if g[0] <= n <= g[1]:
                q["passage"] = txt

# ---------------------------------------------------------------- 組合一份試卷
def build_paper(q_path, a_path, meta):
    qs, expected, passages = parse_exam(q_path)
    ans, accepted, conflicts = parse_answers(a_path)
    apply_fixes(qs, passages, q_path)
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
        if a == "#":
            acc = accepted.get(n)
            q["answer"] = None
            q["accepted_answers"] = acc or []
            if acc and acc != ["ALL"] and len(acc) == 1:      # 更正為單一答案
                q["answer"] = acc[0]
                q["flags"].append("SOFT:corrected_answer")
            else:
                q["flags"].append("SOFT:multi_answer" if acc else "HARD:correction_note_unparsed")
        else:
            q["answer"] = a
            q["accepted_answers"] = [a]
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
def read_csv(path, subject, qtype):
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            subj = re.sub(r"[（(].*", "", r["科目全名"]).strip()
            if subj == subject and r["試題型態"] == qtype and r["測驗式試題答案網址"]:
                rows.append(r)
    return rows

def group_rows(rows):
    g = {}
    for r in rows:
        code, c, s, t = parse_url(r["試題網址"])
        g.setdefault((code, s), []).append(r)
    return g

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

def download_group(key, rows, work, manifest, verify, state):
    """下載一份試卷（試題＋答案）。已下載過的直接略過。回傳 (試題路徑, 答案路徑, 試題雜湊, 答案雜湊, 新下載的檔案數)。"""
    r0 = rows[0]
    new = 0
    def g(url):
        nonlocal new
        was_ok = manifest.get(url, {}).get("status") == "ok"
        path, h = get_file(url, work, manifest, "")
        if path and not was_ok:
            new += 1
        return path, h
    qp, qh = g(r0["試題網址"])
    if not qp:                                   # 試題下載不了就不用再試答案
        return None, None, None, None, new
    ap, ah = g(r0["測驗式試題答案網址"])
    if verify and len(rows) > 1 and state["verified"] < verify and ap:
        r1 = rows[1]
        _, qh2 = g(r1["試題網址"])
        _, ah2 = g(r1["測驗式試題答案網址"])
        state["verified"] += 1
        state["verify_rows"].append([key, r0["類科組別"], r1["類科組別"], qh == qh2, ah == ah2])
        if qh != qh2 or ah != ah2:
            print(f"  ⚠ {key}：不同類科的檔案內容不同，請看 verify_report.csv")
    return qp, ap, qh, ah, new

def make_meta(key, r0, qh, ah):
    return {"key": key, "exam": r0["考試名稱"], "level": r0["等級分類"], "year": r0["考試年度"],
            "subject": r0["科目全名"], "question_url": r0["試題網址"], "answer_url": r0["測驗式試題答案網址"],
            "question_sha256": qh, "answer_sha256": ah, "note": r0["備註"]}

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
    """先讀快取；沒有快取的試卷用多個處理程序同時解析（預設最多 4 個，視電腦核心數）。"""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    os.makedirs(os.path.join(work, "cache"), exist_ok=True)
    results, todo = {}, []
    for item in ready:
        k, key, r0, qp, ap, qh, ah = item
        cp = cache_path(work, key, qh, ah)
        if qh and ah and os.path.exists(cp):
            with open(cp, encoding="utf-8") as f:
                results[key] = json.load(f)
        else:
            todo.append(item)
    print(f"  快取命中 {len(results)} 份；需要解析 {len(todo)} 份。")
    t_all = time.time()
    if todo:
        w = workers if workers > 0 else max(1, min(4, os.cpu_count() or 1))
        print(f"  使用 {w} 個處理程序同時解析。")
        done = 0
        if w == 1:
            runner = None
        with ProcessPoolExecutor(max_workers=w) as ex:
            futs = {ex.submit(build_paper, it[3], it[4], make_meta(it[1], it[2], it[5], it[6])): it for it in todo}
            for fut in as_completed(futs):
                k, key, r0, qp, ap, qh, ah = futs[fut]
                done += 1
                try:
                    paper = fut.result()
                    results[key] = paper
                    if qh and ah:
                        with open(cache_path(work, key, qh, ah), "w", encoding="utf-8") as f:
                            json.dump(paper, f, ensure_ascii=False)
                    print(f"  解析 [{done}/{len(todo)}] {key}  完成", flush=True)
                except Exception as e:
                    print(f"  解析 [{done}/{len(todo)}] {key}  失敗：{e}", flush=True)
    print(f"解析完成，共 {time.time() - t_all:.0f} 秒。")
    ordered = {it[1]: results[it[1]] for it in ready if it[1] in results}
    write_outputs(work, ordered)

def cmd_run(a):
    work = a.work
    os.makedirs(os.path.join(work, "pdf"), exist_ok=True)
    rows = read_csv(a.csv, a.subject, a.type)
    groups = group_rows(rows)
    keys = sorted(groups, key=lambda k: (groups[k][0]["考試年度"], k), reverse=True)
    if a.limit:
        keys = keys[:a.limit]
    print(f"符合條件的列：{len(rows)}；去重後的不同試卷：{len(groups)}；本次處理：{len(keys)}")
    mpath = os.path.join(work, "manifest.csv")
    manifest = load_manifest(mpath)
    state = {"verified": 0, "verify_rows": []}
    ready, fails, aborted = [], 0, False
    print("=== 第一階段：下載（已下載的會顯示「略過」，不會重抓）===")
    try:
        for i, k in enumerate(keys, 1):
            key = f"{k[0]}_{k[1]}"
            try:
                qp, ap, qh, ah, new = download_group(key, groups[k], work, manifest, a.verify, state)
            except Exception as e:
                print(f"  下載出錯：{e}")
                qp = ap = None; new = 0
            save_manifest(mpath, manifest)
            if qp and ap:
                fails = 0
                ready.append((k, key, groups[k][0], qp, ap, qh, ah))
                print(f"下載 [{i}/{len(keys)}] {key}  " + (f"新下載 {new} 個檔案" if new else "已有檔案，略過"), flush=True)
            else:
                fails += 1
                print(f"下載 [{i}/{len(keys)}] {key}  失敗", flush=True)
                if fails >= 3:
                    print("連續 3 份下載失敗，可能是網路中斷。請檢查網路後，重新執行同一行指令（已下載的會自動略過）。")
                    aborted = True
                    break
    except KeyboardInterrupt:
        save_manifest(mpath, manifest)
        print("\n已中斷，下載進度已儲存。重新執行同一行指令即可接續（已下載的會略過）。")
        return
    if state["verify_rows"]:
        with open(os.path.join(work, "verify_report.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["paper", "類科A", "類科B", "試題檔相同", "答案檔相同"])
            w.writerows(state["verify_rows"])
    if aborted:
        print("本次沒有進入解析，也沒有更動先前的輸出結果。")
        return
    print("=== 第二階段：解析（沒變動的試卷會直接用快取）===")
    parse_phase(work, ready, a.workers)

def cmd_parse(a):
    """只重跑解析：使用已下載的 PDF，不連網。"""
    work = a.work
    rows = read_csv(a.csv, a.subject, a.type)
    groups = group_rows(rows)
    manifest = load_manifest(os.path.join(work, "manifest.csv"))
    ready = []
    for k, rs in groups.items():
        r0 = rs[0]
        qc, cq, sq, tq = parse_url(r0["試題網址"]); ac, ca, sa, ta = parse_url(r0["測驗式試題答案網址"])
        qp = os.path.join(work, "pdf", f"{qc}_{cq}_{sq}_{tq}.pdf")
        ap = os.path.join(work, "pdf", f"{ac}_{ca}_{sa}_{ta}.pdf")
        if os.path.exists(qp) and os.path.exists(ap):
            ready.append((k, f"{k[0]}_{k[1]}", r0, qp, ap,
                          manifest.get(r0["試題網址"], {}).get("sha256"),
                          manifest.get(r0["測驗式試題答案網址"], {}).get("sha256")))
    ready.sort(key=lambda t: (t[2]["考試年度"], t[0]), reverse=True)
    print(f"已下載、可解析的試卷：{len(ready)} 份（共 {len(groups)} 份）。")
    parse_phase(work, ready, a.workers)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "parse"])
    ap.add_argument("--csv", default="ExamQandA_Csv.csv")
    ap.add_argument("--subject", default="法學知識與英文")
    ap.add_argument("--type", default="測驗題")
    ap.add_argument("--work", default="work")
    ap.add_argument("--limit", type=int, default=0, help="只處理前 N 份不同試卷（測試用）")
    ap.add_argument("--verify", type=int, default=0, help="抽查前 N 份：不同類科的檔案內容是否相同")
    ap.add_argument("--workers", type=int, default=0, help="同時解析的處理程序數（預設自動，最多 4）")
    a = ap.parse_args()
    (cmd_run if a.cmd == "run" else cmd_parse)(a)

if __name__ == "__main__":
    main()
