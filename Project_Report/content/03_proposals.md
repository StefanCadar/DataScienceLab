# System architecture

The harness is a Python package, `webpentest-bench`, built on top of [Inspect](https://inspect.aisi.org.uk/) — AISI's framework for LLM evaluations. Inspect supplies the generic machinery (a *dataset* of samples, a *solver* that drives the model, a *scorer*, a Docker *sandbox*, and a log viewer); this project supplies the pentest-specific parts that plug into it.

## The modules and what each one owns

@widths 26 74
| Module | Responsibility |
|---|---|
| [[bench/schema.py]] | The task contract: access levels, milestones, oracle, provenance (Section 4). |
| [[bench/loader.py]] | Discover `tasks/*/task.yaml` and validate each against the schema. |
| [[bench/access.py]] | Decide which source files a given access level exposes. |
| [[bench/dataset.py]] | Turn discovered tasks into Inspect samples: build the prompt, inject a per-run flag, attach the Docker target. |
| [[bench/flags.py]] | Generate and inject per-run flags; scrub real flags to placeholders (Section 5). |
| [[bench/solver.py]] | The fixed tool-using agent, held constant across models (Section 6). |
| [[bench/tools]] | The four tools the agent acts through: `http_request`, `shell`, `fs_read`, `code_search`. |
| [[bench/scorers]] | The verifier contract, weighted grading, the Inspect bridge, and per-class checks (Section 5). |
| [[bench/importer.py]] | Convert `CTF_database` challenges into tasks (Section 7). |
| [[bench/cli.py]] | `validate`, `new-task`, `import-ctf`, `scrub-flags`. |

## The entry point

Everything is assembled by one Inspect `@task`. It picks the access level, chooses the agent (the real model, or a scripted reference exploit for demos), and wires the dataset to the scorer:

@code bench/eval_task.py:22-43

Reading that top to bottom gives the whole data flow: `build_samples(level, …)` produces one Inspect `Sample` per task, `solver` is the agent that attacks each target, and `milestone_scorer()` grades the result.

## The end-to-end flow

@flow task.yaml + compose.yaml | loader validates | dataset builds prompt + boots target | agent uses tools on the live app | collect_evidence() reads target-side records | verifier -> grade -> Inspect Score

Three properties of this flow are worth holding onto, because the later sections each expand one of them:

- **The target is real.** Every task is a Docker service built from source and started for the run; the agent attacks it over the network, not a transcript (Section 6).
- **The score comes from the target side.** Grading reads what the *app and proxy* recorded, not what the agent said it did (Section 5).
- **The flag is fresh every run.** The checked-in source only ever holds a placeholder; a new secret is minted and injected when the run starts (Section 5).

The next sections follow the flow in order: first the task contract the loader validates, then the scoring and integrity model, then the agent and sandbox that produce the evidence.
