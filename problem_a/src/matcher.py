"""Offline company record linkage; uses the bundled RapidFuzz accelerator when compatible."""
from __future__ import annotations

import csv
import datetime as dt
import math
import os
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "vendor")))
try:
    from rapidfuzz.fuzz import ratio as _fast_ratio
except ImportError:  # Still usable on a clean Python install without optional wheels.
    _fast_ratio = None

LEGAL = {
    "limited": "LTD", "ltd": "LTD", "ltda": "LTD", "llc": "LLC", "llp": "LLP",
    "inc": "INC", "incorporated": "INC", "corp": "CORP",
    "corporation": "CORP", "co": "CO", "company": "CO", "plc": "PLC",
    "gmbh": "GMBH", "ag": "AG", "sa": "SA", "sarl": "SARL", "bv": "BV",
    "nv": "NV", "pte": "PTE", "pvt": "PVT", "private": "PVT",
    "pty": "PTY", "oy": "OY", "ab": "AB", "as": "AS", "kk": "KK", "fze": "FZE",
    "spa": "SPA", "srl": "SRL",
}
LEGAL_TAILS = {
    ("pvt", "ltd"): "PVT LTD", ("private", "limited"): "PVT LTD",
    ("co", "ltd"): "CO LTD", ("company", "limited"): "CO LTD",
    ("g", "m", "b", "h"): "GMBH", ("s", "a", "r", "l"): "SARL",
    ("s", "a"): "SA", ("b", "v"): "BV", ("n", "v"): "NV",
    ("k", "k"): "KK", ("l", "l", "c"): "LLC", ("p", "t", "e"): "PTE",
    ("f", "z", "e"): "FZE", ("s", "r", "l"): "SRL", ("p", "l", "c"): "PLC",
}
EXPAND = {"inds":"industries", "intl":"international", "mfg":"manufacturing",
          "svcs":"services", "tech":"technologies", "grp":"group",
          "hldgs":"holdings", "assoc":"associates", "natl":"national",
          "fin":"financial", "engg":"engineering", "ent":"enterprises",
          "ents":"enterprises", "bros":"brothers", "chem":"chemicals",
          "elec":"electronics", "pharma":"pharmaceuticals", "imp":"imports",
          "expt":"exports", "mtr":"motors"}
STOP = {"the", "and", "of"}
NUM_RE = re.compile(r"^(?:\d+|[ivxlcdm]+)$", re.I)


def clean(value: str) -> str:
    s = unicodedata.normalize("NFKD", value or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ")
    return " ".join(re.sub(r"[^\w]+", " ", s, flags=re.UNICODE).split())


@dataclass
class Name:
    norm: str
    core: str
    tokens: frozenset[str]
    legal: str
    acronym: str
    nums: frozenset[str]


def normalize_name(value: str) -> Name:
    norm = clean(value)
    words = norm.split()
    legal = ""
    while words:
        matched = next(((tail, cls) for tail, cls in sorted(LEGAL_TAILS.items(), key=lambda x: len(x[0]), reverse=True)
                        if tuple(words[-len(tail):]) == tail), None)
        if matched:
            tail, cls = matched; del words[-len(tail):]; legal = (cls + " " + legal).strip(); continue
        if words[-1] in LEGAL:
            cls = LEGAL[words.pop()]
            legal = (cls + " " + legal).strip(); continue
        break
    expanded = [EXPAND.get(w, w) for w in words]
    core_words = [w for w in expanded if w not in STOP or NUM_RE.match(w)]
    tokens = frozenset(core_words)
    return Name(norm, " ".join(core_words), tokens, legal,
                "".join(w[0] for w in core_words), frozenset(w for w in core_words if NUM_RE.match(w)))


def parse_year(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    m = re.search(r"(?:^|\D)((?:18|19|20|21)\d{2})(?:\D|$)", s)
    if m:
        return m.group(1)
    for fmt in ("%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return str(dt.datetime.strptime(s, fmt).year)
        except ValueError:
            pass
    return ""


def read_rows(path: str):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {"record_id", "name"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"{path}: expected columns record_id and name")
        rows = []
        for row in reader:
            n = normalize_name(row.get("name", ""))
            rows.append({"id": str(row["record_id"]), "name": n,
                         "jur": clean(row.get("jurisdiction", "")),
                         "city": clean(row.get("city", "")),
                         "addr": clean(row.get("address_line", "")),
                         "year": parse_year(row.get("incorporated", "")),
                         "ref": clean(row.get("registry_ref", "")),
                         "refdigits": "".join(re.findall(r"\d+", row.get("registry_ref", ""))),
                         "addrkey": clean(row.get("address_line", ""))})
        return rows


def grams(s: str):
    s = "  " + s + "  "
    return {s[i:i+3] for i in range(max(0, len(s)-2))}


def build_index(rows):
    tok, gram, pref, acr, short, sort, ref, addr, addr_tok, jy, jcy = (defaultdict(list) for _ in range(11))
    df = Counter()
    for i, r in enumerate(rows):
        n = r["name"]
        for w in n.tokens:
            tok[w].append(i); df[w] += 1
        for g in grams(n.core):
            gram[g].append(i)
        if n.core:
            pref[n.core[:4]].append(i)
        if 2 <= len(n.acronym) <= 8:
            acr[n.acronym].append(i)
        if 2 <= len(n.core.replace(" ", "")) <= 8:
            short[n.core.replace(" ", "")].append(i)
        if n.tokens:
            sort[" ".join(sorted(n.tokens))].append(i)
        if r["refdigits"]:
            ref[r["refdigits"]].append(i)
        if r["addrkey"]:
            addr[r["addrkey"]].append(i)
            for w in set(r["addrkey"].split()):
                addr_tok[w].append(i)
        if r["jur"] and r["year"]:
            jy[(r["jur"],r["year"])].append(i)
        if r["jur"] and r["city"] and r["year"]:
            jcy[(r["jur"],r["city"],r["year"])].append(i)
    return (tok, gram, pref, acr, short, sort, ref, addr, addr_tok, jy, jcy), df


def candidates(a, b, index, df):
    tok, gram, pref, acr, short, sort, ref, addr, addr_tok, jy, jcy = index
    out = set()
    n = a["name"]
    rare = sorted(n.tokens, key=lambda w: df.get(w, 10**9))[:3]
    for w in rare:
        if len(tok.get(w, ())) <= 500:
            out.update(tok[w])
    # Character n-gram overlap, voting by IDF-weighted shared grams.
    votes = Counter()
    for g in grams(n.core):
        posting = gram.get(g, ())
        if len(posting) <= 500:
            weight = math.log1p(len(b) / (1 + len(posting)))
            for j in posting:
                votes[j] += weight
    out.update(j for j, _ in votes.most_common(50))
    if n.core:
        out.update(pref.get(n.core[:4], ())[:100])
    if n.acronym:
        out.update(acr.get(n.acronym, ())[:100])
    compact = n.core.replace(" ", "")
    if 2 <= len(compact) <= 8:
        out.update(short.get(compact, ())[:100])
    if n.tokens:
        out.update(sort.get(" ".join(sorted(n.tokens)), ())[:100])
    # Registry identifiers and exact/matching address tokens recover records whose
    # name is badly corrupted. Exact digits ignore the per-file A/B prefix.
    if a["refdigits"]:
        out.update(ref.get(a["refdigits"], ())[:20])
    if a["addrkey"]:
        out.update(addr.get(a["addrkey"], ())[:50])
        words=set(a["addrkey"].split())
        for w in sorted(words, key=lambda x: len(addr_tok.get(x, ())))[:3]:
            if len(addr_tok.get(w, ())) <= 500:
                out.update(addr_tok[w])
    # Use exact jurisdiction/year blocks to recover names damaged beyond lexical similarity.
    if a["jur"] and a["year"]:
        out.update(jy.get((a["jur"],a["year"]), ())[:50])
        if a["city"]:
            out.update(jcy.get((a["jur"],a["city"],a["year"]), ())[:50])
    # Bound pathological common-name blocks, preserving the highest-overlap gram candidates.
    if len(out) > 200:
        ranked = sorted(out, key=lambda j: (
            bool(a["name"].core and a["name"].core == b[j]["name"].core),
            bool(a["refdigits"] and a["refdigits"] == b[j]["refdigits"]),
            bool(a["addrkey"] and a["addrkey"] == b[j]["addrkey"]),
            bool(a["jur"] and a["jur"] == b[j]["jur"] and a["city"] and a["city"] == b[j]["city"]),
            bool(a["jur"] and a["jur"] == b[j]["jur"] and a["year"] and a["year"] == b[j]["year"]),
            votes.get(j, 0), len(n.tokens & b[j]["name"].tokens)), reverse=True)
        out = set(ranked[:200])
    return out


def ratio(a, b):
    if not a or not b:
        return 0.0
    if _fast_ratio is not None:
        return _fast_ratio(a, b) / 100.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def similarity(a, b):
    na, nb = a["name"], b["name"]
    if not na.core or not nb.core:
        return 0.0
    vals = [ratio(na.core, nb.core), ratio(" ".join(sorted(na.tokens)), " ".join(sorted(nb.tokens)))]
    inter = na.tokens & nb.tokens
    union = na.tokens | nb.tokens
    token = len(inter) / len(union) if union else 0
    if na.acronym == nb.core.replace(" ", "") or nb.acronym == na.core.replace(" ", ""):
        vals.append(1.0)
    score = 0.52 * max(vals) + 0.30 * token + 0.18 * ratio(na.core, nb.core)
    if na.nums != nb.nums and (na.nums or nb.nums):
        score -= 0.28
    elif na.legal and nb.legal:
        score += 0.015 if na.legal == nb.legal else -0.035
    # Context is neutral when missing.
    if a["jur"] and b["jur"]:
        score += 0.05 if a["jur"] == b["jur"] else -0.12
    if a["city"] and b["city"]:
        score += 0.025 * ratio(a["city"], b["city"])
    if a["year"] and b["year"]:
        score += 0.045 if a["year"] == b["year"] else -0.045
    if a["addr"] and b["addr"]:
        aa, bb = set(a["addr"].split()), set(b["addr"].split())
        score += 0.04 * (len(aa & bb) / len(aa | bb) if aa | bb else 0)
        if a["addr"] == b["addr"]:
            score += 0.38
    if a["refdigits"] and b["refdigits"] and a["refdigits"] == b["refdigits"]:
        score += 0.48
    return min(1.0, max(0.0, score))


def reconcile(path_a, path_b, output, threshold=0.84):
    t0 = time.perf_counter(); a = read_rows(path_a); b = read_rows(path_b)
    t1 = time.perf_counter(); index, df = build_index(b); t2 = time.perf_counter()
    pairs = []
    for i, ar in enumerate(a):
        for j in candidates(ar, b, index, df):
            sc = similarity(ar, b[j])
            if sc >= threshold:
                pairs.append((ar["id"], b[j]["id"], sc))
    t3 = time.perf_counter()
    with open(output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        for ai, bi, _ in sorted(pairs, key=lambda x: (x[0], x[1])):
            w.writerow((ai, bi))
    print(f"rows={len(a)}x{len(b)} matches={len(pairs)} load={t1-t0:.2f}s index={t2-t1:.2f}s match={t3-t2:.2f}s", file=sys.stderr)

