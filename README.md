# Solvendo internship problems

This repository contains solutions for both problems in the Solvendo 2026 exercise:

- **Problem A — The Reconciler:** match company records across two registries.
- **Problem B — The Verifier:** assess 30 sourced claims and report a calibrated verdict for each.

The input data and the supplied format checkers are included in the corresponding problem folders. All Problem A runtime code works offline.

## Results at a glance

### Problem A

The included run produced **28,735 unique pairs** in **68 seconds** on the development environment. On predictions involving the labeled A records in `sample_key.csv`, the result was:

| Measure | Result |
| --- | ---: |
| Precision | 0.966 |
| Recall | 0.857 |
| F1 | 0.908 |
| Candidate recall | 0.964 |

The precision, recall, and F1 numbers are measured only on sampled A records, because the key labels only those records. Threshold selection used five folds grouped by A record ID. The candidate recall is below the plan’s 0.98 goal, so some true pairs are missed before scoring. Hidden-data performance may differ.

### Problem B

`answers.json` contains 30 verdicts: **13 supported, 11 contradicted, and 6 unverifiable**. The unverifiable verdicts concern private or confidential assertions that could not be confirmed from public primary documents. The confidence-based estimate is **27.53 expected correct** and **0.1344 expected Brier score**; lower Brier is better.

## Repository layout

```text
problem_a/
  register_a.csv, register_b.csv, sample_key.csv  # supplied data
  matches.csv                                     # generated answer
  run.sh                                          # matcher entry point
  src/matcher.py                                  # normalization, blocking, scoring
  src/profile.py                                  # input and key profiling
  src/cross_validate.py                           # grouped threshold selection
  src/evaluate.py                                 # candidate and pair evaluation
  check_format.py                                 # supplied format checker
  claims.json                                     # expected score and method
  profile_notes.md                                # data findings and limitations
  vendor/                                         # offline RapidFuzz accelerator

problem_b/
  claims.json                                     # 30 supplied claims
  answers.json                                    # verdicts and citations
  evidence/                                       # primary-source notes per answer
  claims_check.json                               # expected correct and Brier score
  validate_answers.py, brier.py, expected_score.py, check_evidence.py
  check_format.py                                 # supplied format checker

prompt_history/conversation.md                    # prompt history followed by implementation and test log
```

## Requirements

Problem A’s measured runtime uses **Python 3.10 on Linux x86_64** and the bundled RapidFuzz 3.14.3 accelerator in `problem_a/vendor/`. It needs no network connection or package installation. A pure-Python fallback exists, but its runtime has not been measured against the 90-second limit.

Problem B uses Python 3 and the standard library. Its sources are official public documents linked from the answer entries and evidence notes.

## Run Problem A

From the repository root:

```sh
cd problem_a
./run.sh register_a.csv register_b.csv matches.csv
```

The command writes UTF-8 CSV with no header and two columns: `a_record_id,b_record_id`. The default score threshold is `0.90`. To override it:

```sh
SOLVENDO_MATCH_THRESHOLD=0.92 ./run.sh register_a.csv register_b.csv matches.csv
```

Useful analysis commands, also from `problem_a/`:

```sh
python3 src/profile.py register_a.csv register_b.csv
python3 src/profile.py --key sample_key.csv register_a.csv register_b.csv
python3 src/cross_validate.py register_a.csv register_b.csv sample_key.csv
python3 src/evaluate.py register_a.csv register_b.csv sample_key.csv matches.csv
python3 check_format.py matches.csv
```

`cross_validate.py` selects a threshold on four folds and reports out-of-fold metrics on the held-out fold, grouped by A ID. `evaluate.py` reports candidate recall and metrics for predictions involving labeled A IDs only.

## Run Problem B checks and scoring

From the repository root:

```sh
cd problem_b
python3 check_format.py answers.json claims.json
python3 validate_answers.py --claims claims.json --answers answers.json
python3 check_evidence.py --answers answers.json --evidence evidence
python3 expected_score.py answers.json --output claims_check.json
```

To compute a realized Brier score when gold verdicts are available, provide a JSON object mapping claim IDs to verdicts:

```sh
python3 brier.py answers.json --truth gold_verdicts.json
```

The final answer format checker validates structure, not factual correctness. Evidence notes record the official document URL, a relevant quote or table entry, and how it resolves the claim.

## Important limits

- Problem A’s key covers 2,500 unique A records and includes no-match rows plus some one-to-many matches. The matcher does not force one-to-one assignments. Its reported metrics do not label predictions for the other A records.
- Candidate recall remains 0.964, below the plan’s 0.98 target.
- Six Problem B claims concern information that is private, confidential, or otherwise unsupported by public primary documents. They are marked `unverifiable` rather than assigned fabricated sources.
- A transcript export was not available in this coding environment; this is recorded in `prompt_history/README.md`.
