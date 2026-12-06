#!/usr/bin/env python3
"""Validate the Problem B answer JSON against the supplied claim list."""
import argparse, json, sys
from pathlib import Path

VERDICTS = {"supported", "contradicted", "unverifiable"}

def validate(claims, answers):
    errors = []
    if not isinstance(claims, list) or len(claims) != 30:
        errors.append("claims file must be a JSON array of exactly 30 claims")
        claims = claims if isinstance(claims, list) else []
    if not isinstance(answers, list):
        return errors + ["answers file must be a JSON array"]
    expected = [c.get("claim_id") for c in claims if isinstance(c, dict)]
    ids = [a.get("claim_id") for a in answers if isinstance(a, dict)]
    if len(answers) != 30: errors.append(f"expected 30 answers, found {len(answers)}")
    if len(ids) != len(set(ids)): errors.append("duplicate claim_id in answers")
    if set(ids) != set(expected):
        errors.append(f"claim ids differ: missing={sorted(set(expected)-set(ids))}, extra={sorted(set(ids)-set(expected))}")
    for i, a in enumerate(answers):
        if not isinstance(a, dict):
            errors.append(f"answer[{i}] must be an object"); continue
        label = a.get("claim_id", f"answer[{i}]")
        if a.get("verdict") not in VERDICTS: errors.append(f"{label}: invalid verdict")
        c = a.get("confidence")
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0.34 <= c <= 1.0:
            errors.append(f"{label}: confidence must be a number from 0.34 to 1.0")
        for key in ("primary_source", "reasoning"):
            if not isinstance(a.get(key), str) or not a[key].strip(): errors.append(f"{label}: {key} must be non-empty")
    return errors

def main():
    p = argparse.ArgumentParser(); p.add_argument("--claims", default="claims.json"); p.add_argument("--answers", default="answers.json"); args=p.parse_args()
    try:
        claims=json.loads(Path(args.claims).read_text()); answers=json.loads(Path(args.answers).read_text())
    except (OSError, json.JSONDecodeError) as e: print(e, file=sys.stderr); return 2
    errors=validate(claims, answers)
    if errors:
        print("\n".join(errors), file=sys.stderr); return 1
    print("answers valid"); return 0

if __name__ == "__main__": raise SystemExit(main())
