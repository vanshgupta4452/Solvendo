#!/usr/bin/env python3
"""Compute expected accuracy and Brier score for calibrated confidences."""
import argparse, json
from pathlib import Path

def expected_brier(c):
    q=(1-c)/2
    right=(1-c)**2+2*q*q
    wrong=c*c+(1-q)**2+q*q
    return c*right+(1-c)*wrong

def main():
    p=argparse.ArgumentParser(); p.add_argument("answers", nargs="?", default="answers.json"); p.add_argument("--output", default="claims_check.json"); args=p.parse_args()
    answers=json.loads(Path(args.answers).read_text())
    cs=[float(a["confidence"]) for a in answers]
    result={"expected_correct":sum(cs),"expected_brier":sum(expected_brier(c) for c in cs)/len(cs) if cs else None,
            "how_you_measured":"Expected correct is the sum of chosen-verdict confidences. Expected multiclass Brier score averages the specified 3-class score over the stated probability assigned to the chosen verdict and equal probabilities assigned to the other two."}
    Path(args.output).write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))

if __name__ == "__main__": main()
