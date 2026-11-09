# The CTF database and the importer

The benchmark needs targets. [[db]] is the quarry they are cut from: 119 real web capture-the-flag challenges, each in its own folder with the same three parts.

@widths 20 80
| Part | Contents |
|---|---|
| `metadata.yml` | Event, year, language, difficulty, original source link, and the contamination cohort. |
| `src/` | The challenge's application source (often with its own Dockerfile). |
| `solve/` | The solution: a script, a writeup, or both. |

@code db/0011_circlespace/metadata.yml:1-11

## What is in the collection

These tables are regenerated from the metadata every time the report is built.

@ctf-table family difficulty cohort

@ctf-table year language

The language table counts a challenge once per language, so its total exceeds 119. Every challenge is also labelled `pre_cutoff` or `post_cutoff` against a 2024 training cutoff — the raw material for the memorization analysis in Section 2. (The cutoff is one fixed value today; comparing several models fairly would mean setting it per model.)

## From challenge to task: the importer

A raw challenge is not a runnable benchmark task — it has a real flag, an unknown port, maybe multiple services or a browser bot. [[bench/importer.py]] does the mechanical conversion and, crucially, **triages** what it cannot safely automate. It classifies each challenge into one of three outcomes ([[bench/importer.py:1-18]]):

@widths 18 82
| Class | Meaning |
|---|---|
| `import` | Single Dockerfile, a findable static flag, a detectable port -> a ready task is generated. |
| `scaffold` | Single Dockerfile but the flag and/or port is missing -> a task with `TODO` placeholders to fill in. |
| `review` | Multi-service compose, zero or several Dockerfiles, or a browser/XSS-bot dependency -> no task generated; listed in the report for a human. |

For an importable challenge it writes the task directory, a `compose.yaml`, a flag-based `verifier.py`, and `tests/` fixtures; it sanitizes the readable `source/` (stripping deploy and flag files) and **scrubs any real flag to the placeholder**, so the generated task obeys the integrity rules of Section 5 from the moment it is created. The module does string and path work only — it never builds or runs Docker.

## What that has produced

Running the importer over the database yielded the **44 `ctf-*` tasks** now under [[wb/tasks]], spanning many events and vulnerability classes. Each one is a flag-capture task: a `must_contain` oracle holding the placeholder, a two-service compose, and a verifier that defers to the shared flag check ([[wb/tasks/ctf-0011-circlespace/task.yaml]], [[wb/tasks/ctf-0011-circlespace/verifier.py]]). The import run also leaves a triage report (`_ctf_import_report.md`) naming every challenge that still needs a human — the honest backlog between "119 challenges collected" and "119 runnable tasks."
