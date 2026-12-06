# Problem B: The Verifier

`answers.json` contains 30 verdicts for the supplied claims. Twenty-four supported or contradicted answers cite an official primary document and have a claim-specific evidence note under `evidence/`. Six claims are marked unverifiable because the asserted internal assessment, closed-door opinions, confidential annex, or private draft/session details could not be established from a public primary record. Confidence is lower on these claims.

Run the supplied checks and score utilities from this directory:

```sh
python3 check_format.py answers.json claims.json
python3 validate_answers.py --claims claims.json --answers answers.json
python3 check_evidence.py --answers answers.json --evidence evidence
python3 expected_score.py answers.json --output claims_check.json
```

`claims_check.json` is computed from the confidence values with the three-class Brier rule in the prompt. The primary document URL and brief comparison are recorded in each evidence note. News coverage was not used as evidence for a supported or contradicted verdict.
