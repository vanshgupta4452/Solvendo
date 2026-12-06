#!/usr/bin/env python3
"""Require a primary URL and auditable quotation for researched verdicts."""
import argparse, json, re, sys
from pathlib import Path

URL=re.compile(r"https?://\S+")
QUOTE=re.compile(r"(?:Exact quote|Exact quote or table cell)\s*:\s*\S", re.I)

def main():
    p=argparse.ArgumentParser(); p.add_argument("--answers",default="answers.json"); p.add_argument("--evidence",default="evidence"); args=p.parse_args()
    answers=json.loads(Path(args.answers).read_text()); root=Path(args.evidence); errors=[]
    for a in answers:
        if a.get("verdict")=="unverifiable": continue
        cid=a.get("claim_id", "unknown")
        if not URL.search(a.get("primary_source", "")): errors.append(f"{cid}: primary_source is not a URL")
        path=root/f"{cid}.md"
        if not path.is_file(): errors.append(f"{cid}: missing {path}"); continue
        body=path.read_text(encoding="utf-8")
        if not URL.search(body): errors.append(f"{cid}: evidence note has no URL")
        if not QUOTE.search(body): errors.append(f"{cid}: evidence note has no exact quote/table cell")
    if errors: print("\n".join(errors),file=sys.stderr); return 1
    print("evidence checks passed"); return 0

if __name__ == "__main__": raise SystemExit(main())
