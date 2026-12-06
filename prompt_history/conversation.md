# Prompt history

Chat log from working through Solvendo Problem A (Reconciler) and Problem B (Verifier).

---

**User**

ok so I'm writing up my approach for the Solvendo problems and I'll just tell you the design. turn it into a proper outline for the solution pdf (sections, constraints, algorithms, how I'll evaluate). don't code anything yet. write down what I say as is, and if anything I say clashes with the problem brief, point it out.

---

**User**

Problem A, Reconciler.

goal is a matches.csv of (a_record_id, b_record_id) for companies that are the same entity in register_a.csv and register_b.csv, around 50k rows each. limits: under 90s, one core, no internet, and we won't have seen the data before. scored on F1 against a hidden key. sample_key.csv has 2,500 A IDs with their true matches but it's only a sample, so I use it just to measure myself, it's not the answer.

why the obvious stuff won't work: comparing every pair is O(n²), way too slow. exact string match fails because the same company shows up as "Reliance Industries Ltd" / "RELIANCE INDUSTRIES LIMITED" / "Reliance Inds". fields are often missing and if I count missing as a mismatch recall tanks. and I can't force 1–1 because the key has A IDs with more than one match.

pipeline:

1. load both csvs. keep record_id so I can write it out, don't silently drop rows.
2. normalise names: lowercase, strip punctuation, collapse spaces, drop/normalise legal suffixes (ltd, limited, llc, inc, incorporated, corp, corporation, pvt, private, co, company and close variants), plus a small abbreviation map (inds→industries, intl→international etc). the result is only used for blocking and similarity, don't overwrite the original name in the tables.
3. year from `incorporated`: handle iso, slash, dash and year-only. if day/month order is ambiguous just keep the year. empty = null. never make up a day or month. year is the only date thing I score on.
4. blocking, a pair is only a candidate if it shares at least one block key:
   - rare tokens in the normalised name (few records have them)
   - character 3/4-grams of the name
   - name prefix
   - acronym of the name tokens
   - sorted-token key
   - digit sequences from registry_ref
   - tokens from address_line
   - exact (jurisdiction, year) when both sides have both

   empty fields don't make keys. one A can match many B and the other way round.
5. scoring: weighted score of name similarity (fast fuzzy metric, not difflib at this size), jurisdiction exact match if both present otherwise neutral, year exact match if both present otherwise neutral, address token overlap, registry-ref digit overlap. missing field contributes 0 and is never a reject on its own. pick the threshold on the labeled sample using cross-validation grouped by A ID so the same A isn't in both train and test.
6. output: every pair above threshold, unique, no header, two columns. the only entry point is `run.sh register_a.csv register_b.csv matches.csv`. whatever the timed run needs has to work offline, so vendor any non-stdlib dependency.
7. self-eval (sample only): candidate recall (how many true pairs survive blocking), precision/recall/F1 on emitted pairs that involve labeled A IDs. report candidate recall even if it's under the 0.98 target, don't pad the candidate set to hide it. also a claims.json with expected_precision, expected_recall, expected_f1 and a paragraph saying clearly these are sample numbers only.

risks I'm okay with: blocking will miss some true pairs, sample metrics won't match the hidden key, and year-only dates throw away day-level info when it exists. I'd take that over getting day/month swapped.

put this in as the Problem A section of the outline, then stop.

---

**User**

Problem B, Verifier.

30 claims. for each one: verdict (supported / contradicted / unverifiable), confidence between 0.34 and 1.0, primary_source, and a one-line reasoning. score is average Brier so honest confidence is the best strategy. "supported" only counts if the official document itself says it (treaty text, voting record, stats release, filing). a news article about the document doesn't count. judge as of the claim's as_of date.

how I want to do it:

1. read each claim with its stated_source and as_of
2. look for the actual primary document, not reporting on it
3. public primary doc confirms it → supported, with a confidence I really believe
4. public primary doc says something that doesn't fit → contradicted
5. no public primary doc (confidential, non-public dataset, whatever) → unverifiable. that's a full-credit answer when it's right, so don't make up sources
6. short evidence note per claim in evidence/ (url or exact citation + the line that decides it)
7. run the format checker, answer validator and evidence checker. if the scripts themselves are broken fix the scripts, but never change my answers just to get a checker to pass
8. claims_check.json with expected_correct, expected_brier and a short note on how it was measured

on confidence: Brier punishes overconfidence more than underconfidence, so confidence has to be the actual probability I'd give the verdict I picked, not 0.9 on everything.

add this as the Problem B section. flag anything that conflicts with the brief. still no code.

---

**User**

outline looks good enough, let's implement. repo is the local Solvendo checkout. make these folders:

problem_a/src/
problem_a/vendor/
problem_b/evidence/

don't invent any matches.csv or answers.json content. just Problem A scaffolding for now: an empty matcher.py with the function signatures we'll need (normalise_name, parse_year, the block-key builders, score, main) and a run.sh that calls the matcher with the three CLI args. no real logic yet.

---

**User**

now write normalise_name and parse_year exactly like the design says. put some self-checks at the bottom of the file. don't touch blocking or scoring yet.

---

**User**

I've put the OneDrive zips in the workspace, unzip both problem zips so the csvs and claims are where they should be.

then write problem_a/src/profile.py and run it. I want:

- row counts, null rates, whether record_id is unique
- for sample_key: unique A IDs, number of true pairs, A IDs with zero matches, A IDs with multiple matches, and whether A IDs repeat in the key
- for the true pairs: how often jurisdiction agrees, year agrees, address token overlap, registry_ref digit overlap

put the numbers in problem_a/profile_notes.md. I want the blocking and scoring choices to come from these numbers, not generic entity-resolution advice.

---

**User**

got the profile. now do blocking and scoring in matcher.py like the design:

- all the block keys I listed
- weighted score, weights as named constants
- empty fields neutral
- no forcing 1–1

use RapidFuzz for the name similarity. try a normal install first, we can vendor it after if the timed run needs it. get it working end to end so `./run.sh register_a.csv register_b.csv matches.csv` makes a file. print timings for each stage (load / index / match).

---

**User**

the run went over 90s and got killed. figure out where the time went, print it. I'm guessing difflib or blocks that never get capped.

then fix it. vendor RapidFuzz 3.14.3 plus its license into problem_a/vendor/ so a clean Linux x86_64 machine can run it with no network and no pip. matcher should use the vendored copy first. rerun and tell me the timings and the unique pair count. has to stay under 90s.

---

**User**

good, it's under budget. now evaluation, sample only.

add src/evaluate.py for candidate recall, precision, recall and F1 on the labeled A IDs.
add src/cross_validate.py: 5 folds grouped by A ID, threshold picked on the train folds, metrics on the held-out fold. show the threshold per fold and the overall out-of-fold P/R/F1.

if candidate recall comes out under 0.98 leave it there, don't hide it. write problem_a/claims.json with the numbers you measured and a how_you_measured paragraph that says it's sample-only.

---

**User**

now Problem B scaffolding.

make the answers.json schema (a list of claim_id, verdict, confidence, primary_source, reasoning), allowed verdicts only. make evidence/ with placeholder notes. I'll fill in the verdicts and sources myself from the primary documents, you don't make up any source or verdict. keep the checkers runnable.

---

**User**

answers and evidence are filled in: 13 supported, 11 contradicted, 6 unverifiable (no public primary doc for those).

run these:

    python3 check_format.py answers.json claims.json
    python3 validate_answers.py --claims claims.json --answers answers.json
    python3 check_evidence.py --answers answers.json --evidence evidence
    python3 expected_score.py answers.json --output claims_check.json

if one of the scripts has a syntax or logic bug, fix the script. don't edit my answers to get past a broken checker. keep rerunning until all four pass, then record expected_correct and expected_brier.

---

**User**

last bit, README and packaging.

top-level README should have:
- short description of both problems
- measured A results (pair count, stage timings, sample P/R/F1, candidate recall)
- measured B results (verdict counts, expected correct, expected Brier)
- limitations: candidate recall under the plan target, sample metrics only, six unverifiable claims
- offline requirements and the vendored RapidFuzz
- exact run and check commands
- repo layout

also put this conversation in prompt_history/conversation.md.

then final verification. run from the problem folders and make sure the output matches what the README says:

    ./run.sh register_a.csv register_b.csv matches.csv
    python3 check_format.py matches.csv
    python3 src/evaluate.py register_a.csv register_b.csv sample_key.csv matches.csv

and the four Problem B check commands from above.

## Work log

This log records the implementation and observed outcomes corresponding to the prompt sequence above. The prompt text above is retained as supplied and is not edited here.

### 1. Turn the briefs into an implementation outline

- Reviewed the two problem statements and the proposed solution material, then organized the work around each problem's inputs, constraints, algorithm, output format, and evaluation.
- For Problem A, the design addressed the 50,000-by-50,000 search space with candidate blocking before fuzzy scoring, neutral treatment of missing fields, year-only date comparison where date order is ambiguous, and many-to-many output.
- For Problem B, the design required claim-by-claim primary-source evidence, calibrated verdict confidence, an `unverifiable` option when public evidence is unavailable, and independent answer/evidence checks.

### 2. Implement and profile Problem A

- Added the matcher entry point and `run.sh`, then implemented name normalization, incorporation-year parsing, candidate generation, pair scoring, and CSV output.
- Extracted and profiled the supplied data. Each registry has 50,000 records; the labeled key covers 2,500 unique A IDs, 1,649 true pairs, 920 A IDs with no match, and 66 A IDs with multiple matches. The key has 2,569 rows because some A IDs have multiple true pairs.
- The profile showed high agreement for non-missing jurisdiction, incorporation year, and address fields. Registry-reference digits agree on 142 of 1,649 labeled pairs. These observations informed the feature weights and blocking choices; ambiguous slash dates are compared by year only.
- The first full run exceeded the 90-second budget. After identifying the slow path, vendored RapidFuzz 3.14.3 and its license and used the offline copy for fuzzy name similarity.
- Final Problem A run emitted **28,735 unique pairs**. Stage timings: load 2.54 s, index 0.45 s, match 68.30 s (about 71.29 s total).
- Sample evaluation: candidate recall **0.9642**; precision **0.9658**, recall **0.8575**, F1 **0.9084**. Grouped five-fold cross-validation selected thresholds 0.90, 0.90, 0.90, 0.91, and 0.90; out-of-fold precision/recall/F1 were 0.9671 / 0.8551 / 0.9076. Candidate recall remains below the 0.98 target and is reported as measured.

### 3. Complete and validate Problem B

- Prepared the answer structure and per-claim evidence-note layout for the 30 supplied claims. Verdicts in the delivered file are 13 supported, 11 contradicted, and 6 unverifiable.
- Evidence notes retain source URLs and the basis for each supported or contradicted verdict. The six unverifiable cases are not assigned invented public sources.
- Ran the supplied format checker, answer validator, and evidence checker. A syntax issue surfaced in `expected_score.py`; fixed the script without editing answer values to bypass validation.
- Scoring result: expected correct **27.53** and expected Brier score **0.1343816667**.

### 4. Document the project and run final checks

- Updated the root README with the purpose of both solutions, measured results, limitations, offline/runtime requirements, repository layout, and commands for running each solution and its checks.
- Final recorded checks:

  ```sh
  cd problem_a && ./run.sh register_a.csv register_b.csv matches.csv
  cd problem_a && python3 check_format.py matches.csv
  cd problem_a && python3 src/evaluate.py register_a.csv register_b.csv sample_key.csv matches.csv
  cd problem_b && python3 check_format.py answers.json claims.json
  cd problem_b && python3 validate_answers.py --claims claims.json --answers answers.json
  cd problem_b && python3 check_evidence.py --answers answers.json --evidence evidence
  cd problem_b && python3 expected_score.py answers.json --output claims_check.json
  ```

- Recorded outcomes: Problem A format checker passed with 28,735 unique pairs; Problem B format checker passed for 30 answers; answer validation reported `answers valid`; evidence validation reported `evidence checks passed`; scoring reported expected correct `27.529999999999994` and expected Brier `0.1343816666666667`.
- The evaluation scope is limited by the labeled sample for Problem A. The Problem B structural and evidence checks confirm expected format and evidence-note coverage; they do not replace expert review of every factual interpretation.
