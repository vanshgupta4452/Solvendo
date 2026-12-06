#!/usr/bin/env python3
"""Print simple distribution and missingness statistics for registry CSVs."""
import csv, re, sys, random
from collections import Counter, defaultdict
from matcher import parse_year
from pathlib import Path

def profile(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    print(f"\n{path}: {len(rows)} rows")
    if not rows: return
    for c in rows[0]:
        print(f"null {c}: {sum(not (r.get(c) or '').strip() for r in rows)/len(rows):.3%}")
    print("jurisdictions:", Counter((r.get("jurisdiction") or "").strip() or "<empty>" for r in rows).most_common())
    names = [r.get("name") or "" for r in rows]
    print("name lengths:", Counter(min(len(x)//10*10, 100) for x in names))
    print("all-caps:", sum(x.isupper() for x in names)/len(names))
    print("punctuation:", sum(bool(re.search(r"[^\w\s]", x)) for x in names)/len(names))
    print("non-ascii:", sum(any(ord(c)>127 for c in x) for x in names)/len(names))
    print("name tokens:", Counter(t.lower() for x in names for t in re.findall(r"\w+", x)).most_common(30))
    freq = Counter(x.strip().casefold() for x in names if x.strip())
    print("duplicate normalized names:", sum(n-1 for n in freq.values() if n>1))
    date_values = [r.get("incorporated", "").strip() for r in rows if (r.get("incorporated") or "").strip()]
    def date_class(s):
        if re.fullmatch(r"\d{4}", s): return "year only"
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): return "YYYY-MM-DD"
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", s): return "slash date (ambiguous order)"
        if re.fullmatch(r"\d{1,2} [A-Za-z]{3,9} \d{4}", s): return "DD Mon YYYY"
        return "other"
    print("incorporated formats:", Counter(date_class(s) for s in date_values))

def profile_key(key_path, path_a, path_b):
    def load(p):
        with open(p, newline="", encoding="utf-8-sig") as f:
            return {r["record_id"]:r for r in csv.DictReader(f)}
    a, b = load(path_a), load(path_b)
    with open(key_path, newline="", encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    matched=[r for r in rows if (r.get("b_record_id") or "").strip()]
    counts=Counter(r["a_record_id"] for r in matched)
    sampled_ids={r["a_record_id"] for r in rows}
    print(f"\nsample_key: {len(sampled_ids)} sampled A ids, {len(matched)} labelled pairs; match-count buckets:",
          {"zero":len(sampled_ids)-len(counts),"one":sum(v==1 for v in counts.values()),"2+":sum(v>=2 for v in counts.values())})
    for col in ("jurisdiction","city","incorporated","address_line"):
        result=Counter()
        for r in matched:
            av=(a[r["a_record_id"]].get(col) or "").strip()
            bv=(b[r["b_record_id"]].get(col) or "").strip()
            if not av or not bv: result["missing"]+=1
            elif col=="incorporated":
                ya,yb=parse_year(av),parse_year(bv)
                result["agree" if ya and ya==yb else "disagree" if ya and yb else "missing"]+=1
            elif av.casefold()==bv.casefold(): result["agree"]+=1
            else: result["disagree"]+=1
        print(f"matched {col}:",dict(result))
    shared_refs=0
    for r in matched:
        da="".join(re.findall(r"\d+",a[r["a_record_id"]].get("registry_ref", "")))
        db="".join(re.findall(r"\d+",b[r["b_record_id"]].get("registry_ref", "")))
        if da and db and da==db: shared_refs+=1
    print(f"matched pairs with identical registry_ref digits: {shared_refs}/{len(matched)}")
    print("random matched pairs for visual review:")
    for r in random.Random(2026).sample(matched, min(100, len(matched))):
        print(r["a_record_id"], a[r["a_record_id"]].get("name", ""), " || ", r["b_record_id"], b[r["b_record_id"]].get("name", ""))

if len(sys.argv)==5 and sys.argv[1]=="--key":
    profile(sys.argv[3]); profile(sys.argv[4]); profile_key(sys.argv[2],sys.argv[3],sys.argv[4])
elif len(sys.argv)<2: raise SystemExit("usage: profile.py registry.csv [registry.csv ...] | --key sample_key.csv register_a.csv register_b.csv")
else:
    for p in sys.argv[1:]: profile(p)
