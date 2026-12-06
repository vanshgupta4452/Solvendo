# Problem A setup

Requires Python 3.10 on Linux x86_64 for the bundled RapidFuzz 3.14.3 accelerator. It is vendored under `vendor/`; no network access or package installation is needed. A pure Python fallback is available, but the 90-second target is only measured with the bundled accelerator.

```sh
./run.sh register_a.csv register_b.csv matches.csv
```

The output is UTF-8 CSV with no header and columns `a_record_id,b_record_id`. The matcher uses multiple capped blocking passes and a conservative pair score. It does not assume one-to-one cardinality. Set `SOLVENDO_MATCH_THRESHOLD` (default `0.90`) to adjust the score cutoff.

`src/profile.py` profiles CSVs and the key. `src/cross_validate.py` selects a threshold using five folds grouped by A id; `src/evaluate.py` reports candidate recall and pair metrics on sampled A ids. The 0.90 default was selected by cross-validation. The final run completed in 68 seconds on this environment. Sample-key candidate recall is 0.964, below the plan’s 0.98 target; see `profile_notes.md` for evaluation limits and measured scores.
