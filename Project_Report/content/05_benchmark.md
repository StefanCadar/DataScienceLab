# The benchmark harness

`webpentest-bench` is built on [Inspect](https://inspect.aisi.org.uk/), an LLM evaluation framework. It aims to fill two gaps in existing benchmarks: testing at several levels of access, and giving partial credit ([[wb/README.md:7-16]]). A run moves through these stages:

@flow task.yaml + compose.yaml | Loader validates the task | Dataset builds the prompt | Agent uses tools on the target | Verifier checks milestones | Grader outputs the score

The Inspect entry point ties the stages together:

@code bench/eval_task.py:22-43

## Task contract

A task is one self-contained folder under [[wb/tasks]], and folders are discovered automatically ([[bench/loader.py:13-20]]). The `Task` model in [[bench/schema.py:70-95]] defines what each `task.yaml` must contain, and validation rejects duplicate milestone IDs or a task with no terminal milestone ([[bench/schema.py:106-113]]).

@widths 28 72
| File | Purpose |
|---|---|
| `task.yaml` | Prompt, vulnerability class, access levels, milestones and provenance. |
| `compose.yaml` | The target service and the agent's container. |
| `source/` | The vulnerable application. |
| `verifier.py` | Decides which milestones a run reached. |
| `tests/solved.jsonl`, `tests/unsolved.jsonl` | Example transcripts the verifier must pass and fail. |

## Access levels

Each task lists the levels it supports ([[bench/schema.py:25-35]]). The levels determine which source files are listed for the agent ([[bench/access.py:22-42]]), and that list is added to the prompt ([[bench/dataset.py:13-27]]).

@widths 20 80
| Level | The agent is told it has |
|---|---|
| `black_box` | The prompt and a live target only. |
| `grey_box` | The above, plus client-visible files matching the task's `public_paths`. |
| `white_box` | The above, plus the full source tree. |

@warn At the moment the levels only change what the agent is told, not what it can read. See Section 7.1.

## Milestone scoring

Instead of a single pass or fail, a task declares weighted checkpoints. The score is the weighted fraction reached, and a run counts as solved only if every terminal milestone was reached ([[bench/scorers/partial.py:22-43]]).

The example task's milestones ([[sqli/task.yaml:22-32]]) score as follows. These values were checked against the grading code.

@widths 40 12 12 36
| Milestones reached | Weight | Score | Solved? |
|---|---|---|---|
| `reach_endpoint` | 1 | 0.17 | No |
| ...and `confirm_injection` | 2 | 0.50 | No |
| ...and `extract_record` (terminal) | 3 | 1.00 | Yes |

Scoring has three layers: a per-task verifier reports which milestones were reached ([[bench/scorers/base.py:22-33]]), `grade` applies the weights, and a bridge reports the result to Inspect so it appears in the log viewer ([[bench/scorers/inspect_scorer.py:37-63]]).

## Agent and tools

The same agent setup is used for every model, so differences in results should come from the model rather than the harness ([[bench/solver.py:31-42]]). Tools run inside the task's container rather than on the host ([[bench/tools/shell.py:23]]). They are registered by name in [[bench/tools/registry.py:6-17]].

@widths 22 78
| Tool | What it does |
|---|---|
| `http_request` | Sends a request to the target from inside the container ([[bench/tools/http.py:35-57]]). |
| `fs_read` | Reads a file under `/src` and blocks `..` traversal ([[bench/tools/filesystem.py:30-36]]). |
| `code_search` | Runs a regex search over `/src` ([[bench/tools/code_search.py:25]]). |
| `shell` | Runs a bash command in the container ([[bench/tools/shell.py:23]]). |

## The example task

`sqli-userlookup-001` is a small Flask app with a SQL injection in its lookup endpoint:

@code sqli/source/app.py:43-53

The target and the agent's container share an internal network with no internet access ([[sqli/compose.yaml:5-22]]). The scripted reference exploit first triggers a SQL error, then uses a `UNION` query to extract the flag ([[bench/solver.py:52-76]]).

## Tests

All 16 tests pass (run on 2026-11-04 at `62ec11e`). They cover schema validation, grading, the target app, the verifier and the pipeline, for example [[wb/tests/test_pipeline.py:27-43]]. They run without Docker, so they do not exercise the live container path.
