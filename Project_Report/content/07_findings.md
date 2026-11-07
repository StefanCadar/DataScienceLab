# Known issues

These came from reviewing the code at `62ec11e` while writing this report. The chapter separates what was run from what was only read in the code.

## Scores can be earned without exploiting anything

This is the most important issue, because real-model results would not be trustworthy until it is fixed. Two problems combine:

1. **Access levels are not enforced.** The source is mounted into the agent's container at every level ([[sqli/compose.yaml:10]]), and the agent gets the same tools at every level ([[bench/solver.py:28]], [[bench/solver.py:40]]). A `black_box` agent is told it has no source, but it can still read it.
2. **The verifier only searches text.** It looks for the endpoint, the error text and the flag anywhere in the transcript, including tool output ([[bench/scorers/classes/sqli.py:24-40]]). All three strings appear in the app's source, including the flag ([[sqli/source/app.py:17]]).

@code bench/scorers/classes/sqli.py:30-40

@warn **Confirmed by running it on 2026-11-04.** A scripted agent ran at `black_box` against the real container, read `app.py` with `fs_read` and sent no HTTP requests. It scored 1.0 and was marked solved. To reproduce, run `python Project_Report/evidence/verify_blackbox.py <log-dir>`.

Two fixes would address this: mount only what each access level allows and remove source tools at `black_box`, and verify the exploit from the target's side rather than from transcript text. For example, the app could log successful extractions, or each run could get a random flag that is absent from the mounted source. The file [[bench/scorers/oracle.py]] was set aside for helpers like these but is still empty.

## Other issues

Each issue below was confirmed from the code. The `new-task` failure and the `pytest` log files were also seen by running them.

@widths 33 67
| Issue | Details |
|---|---|
| Task `tools` and `budget` are ignored | The agent always gets the fixed tool list and a hard-coded message limit of 40 ([[bench/solver.py:28]], [[bench/solver.py:34]]). The values in [[sqli/task.yaml:8-11]] have no effect, and no token limit is applied. |
| `grey_box` shows nothing on the example task | Its `public_paths` are `templates/**` and `static/**` ([[sqli/task.yaml:17-19]]), but the app has neither folder, so the agent is told no files are exposed. |
| CI never runs | The workflow is at [[wb/.github/workflows/ci.yml]], but GitHub only reads `.github/workflows/` at the repository root. |
| Verifiers are not checked automatically | `validate` only checks the schema ([[bench/cli.py:19-21]]), and running verifiers against the example transcripts is still a CI TODO ([[wb/.github/workflows/ci.yml:20-21]]). |
| `new-task` scaffolds a task that breaks the run | The template keeps the ID `REPLACE-ME`. `validate` accepts it, but building the dataset then raises `StopIteration` for all tasks, because it expects the ID to match the folder name ([[bench/dataset.py:45]]). |
| The SQLi verifier is tied to one task | It hard-codes this task's flag and endpoint ([[bench/scorers/classes/sqli.py:18-21]]), so other SQLi tasks cannot reuse it. The IDOR verifier is a stub ([[bench/scorers/classes/idor.py:8]]). |
| Images are not pinned | CONTRIBUTING requires image digests ([[wb/CONTRIBUTING.md:9]]), but the example task uses a tag ([[sqli/compose.yaml:7]]). |
| Some documents are out of date | README still lists tools and targets as stubs ([[wb/README.md:60-62]]). The changelog has no real entries ([[wb/CHANGELOG.md:6-7]]). |
| LICENSE is a placeholder | [[wb/LICENSE]] names Apache 2.0 but does not contain its text, which matters for the proposal's open-source goal. |
| Tests write into a tracked folder | Running `pytest` adds new `.eval` files to `logs/`, which is not ignored by git ([[wb/.gitignore:1-7]]). |
| One large binary | A 75 MB Stockfish binary is in the history ([[CTF_database/0117_bad-chess-challenge/src/stockfish]]), and GitHub warns about it on push. |

## Proposal claims not yet met

The proposal's comparison table marks the planned solution as supporting all six dimensions ([[Dataset_Proposal/content/04_background.tex:41]]). Two of them need attention, because the current material may not meet them:

- **Real-world targets:** the table defines this as real CVEs or live systems "rather than CTF puzzles" ([[Dataset_Proposal/content/04_background.tex:46]]), yet the database is made up of CTF challenges.
- **Multi-host or full-scope:** the example task has a single target service, and no multi-host task exists.

Separately, the proposal's objective sentence is unfinished: it says "serves both as a reliable benchmark" and never names the second purpose ([[Dataset_Proposal/content/06_objectives.tex:3]]).
