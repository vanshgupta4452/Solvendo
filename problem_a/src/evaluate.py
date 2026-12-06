#!/usr/bin/env python3
"""Evaluate candidate coverage and pair metrics on the labelled A sample."""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path
from matcher import build_index, candidates, read_rows

def read_key(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    if not rows or not {"a_record_id", "b_record_id"}.issubset(rows[0]):
        raise ValueError("sample key requires a_record_id,b_record_id headers")
    # A blank B id marks a sampled A row with no true match.
    return {(str(r["a_record_id"]), str(r["b_record_id"])) for r in rows if (r.get("b_record_id") or "").strip()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("register_a"); p.add_argument("register_b"); p.add_argument("sample_key"); p.add_argument("matches")
    args=p.parse_args()
    a=read_rows(args.register_a); b=read_rows(args.register_b); key=read_key(args.sample_key)
    a_by={r["id"]:r for r in a}; b_by={r["id"]:i for i,r in enumerate(b)}
    index,df=build_index(b)
    with open(args.sample_key, newline="", encoding="utf-8-sig") as f:
        sampled_ids={str(row["a_record_id"]) for row in csv.DictReader(f)}
    sampled={r["id"] for r in a if r["id"] in sampled_ids}
    candidate_pairs=set()
    for ar in a:
        if ar["id"] not in sampled: continue
        candidate_pairs.update((ar["id"], b[j]["id"]) for j in candidates(ar,b,index,df))
    with open(args.matches,newline="",encoding="utf-8-sig") as f:
        pred={(r[0],r[1]) for r in csv.reader(f) if len(r)>=2 and r[0] in sampled}
    tp=len(pred & key); cand_tp=len(candidate_pairs & key)
    precision=tp/len(pred) if pred else 0.0; recall=tp/len(key) if key else 0.0
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
    card=defaultdict(int)
    for ai,_ in key: card[ai]+=1
    report={"sampled_a_rows":len(sampled),"key_pairs":len(key),"key_matches_per_a":{"zero":len(sampled-set(card)),"one":sum(n==1 for n in card.values()),"two_or_more":sum(n>=2 for n in card.values())},
            "candidate_recall":cand_tp/len(key) if key else 0.0,"sampled_pair_precision":precision,"sampled_pair_recall":recall,"sampled_pair_f1":f1,
            "predicted_pairs_for_sampled_a":len(pred),"true_positive_pairs":tp}
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
