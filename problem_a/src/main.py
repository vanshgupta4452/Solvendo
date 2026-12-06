#!/usr/bin/env python3
import os
import sys
from matcher import reconcile

if len(sys.argv) != 4:
    raise SystemExit("usage: run.sh register_a.csv register_b.csv matches.csv")
cutoff = float(os.environ.get("SOLVENDO_MATCH_THRESHOLD", "0.90"))
if not 0 <= cutoff <= 1:
    raise SystemExit("SOLVENDO_MATCH_THRESHOLD must be between 0 and 1")
reconcile(*sys.argv[1:], threshold=cutoff)
