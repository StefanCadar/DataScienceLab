# The CTF database

[[CTF_database]] holds 119 web challenges, numbered 0001-0119 with no gaps. Each lives in its own folder with the same three parts:

@widths 20 80
| Part | Contents |
|---|---|
| `metadata.yml` | Event, year, languages, difficulty, original source link and contamination cohort. |
| `src/` | The challenge's application source. |
| `solve/` | The solution: a script, a writeup or both. |

@code CTF_database/0001_file_upload/metadata.yml:1-11

## What is in it

These tables are generated from the metadata each time the report is built.

@ctf-table family difficulty cohort

@ctf-table year language

The language table counts a challenge once per language, so its counts add up to more than 119. "None" means no language is recorded for that challenge.

## Contamination cohorts

Every challenge is labelled as `pre_cutoff` or `post_cutoff` against a training-cutoff year of 2024. This sets up the proposal's contamination question: a model may have seen older challenges and their solutions during training, while newer ones act as a held-out group. The result is 90 `pre_cutoff` and 29 `post_cutoff` challenges.

The cutoff is the same fixed value for every challenge, though real models have different cutoffs, so it would need to be set per model when comparing several. The labels exist, but no contamination analysis has been run on them yet.

## How the collection changed

The database reached 142 challenges and then dropped to 119 in `62ec11e`. That commit message gives no reason, but the removed metadata suggests one: 21 of the 23 removed challenges were marked as having no published solution, and the other two had their solution withheld because they were real 0-days. None of the remaining challenges carries either marker.

## Readiness for the benchmark

The database is a source of material rather than a set of runnable benchmark tasks. No benchmark code reads it. The only link is an optional provenance field, which is empty on the example task ([[bench/schema.py:60-67]], [[sqli/task.yaml:34-35]]). Three counts indicate the work needed to convert it:

@widths 13 87
| Count | Meaning |
|---|---|
| 93 of 119 | Include a Dockerfile or compose file somewhere under `src/`. The other 26 would need a container definition first. |
| 84 of 119 | Include a solution script, which could be used to check that a converted task is solvable. The other 35 have only writeups, images or other files. |
| 0 of 119 | Declare milestones or a verifier, which every benchmark task requires. |
