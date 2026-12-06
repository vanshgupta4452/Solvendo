#!/usr/bin/env python3
"""Compute the three-class Brier score specified in the exercise."""
import argparse, json
from pathlib import Path

LABELS = ("supported", "contradicted", "unverifiable")

def probabilities(answer):
    c=float(answer["confidence"]); q=(1-c)/2
    return {label: (c if label == answer["verdict"] else q) for label in LABELS}

def score(answer, truth):
    p=probabilities(answer)
    return sum((p[k]-(1.0 if k==truth else 0.0))**2 for k in LABELS)

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("answers"); ap.add_argument("--truth", help="JSON object mapping claim_id to gold verdict"); args=ap.parse_args()
    answers=json.loads(Path(args.answers).read_text())
    if not args.truth:
        print(json.dumps({"note":"No gold verdicts supplied; realized Brier score cannot be calculated."}, indent=2)); return
    truth=json.loads(Path(args.truth).read_text()); rows=[]
    for a in answers:
        if a["claim_id"] not in truth: raise SystemExit(f"missing gold verdict: {a['claim_id']}")
        rows.append((a["claim_id"], score(a, truth[a["claim_id"]])))
    print(json.dumps({"per_claim":dict(rows),"mean_brier":sum(v for _,v in rows)/len(rows) if rows else None}, indent=2))

if __name__ == "__main__": main()
