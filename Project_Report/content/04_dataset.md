# The task contract

A *task* is one self-contained directory under [[wb/tasks]], discovered automatically — adding a task never means editing the core ([[bench/loader.py:13-20]]). The directory holds everything needed to build the target, run the agent, and grade it:

@widths 26 74
| File / dir | Purpose |
|---|---|
| `task.yaml` | The declarative contract: prompt, vulnerability class, access levels, milestones or flag oracle, budget, provenance. |
| `compose.yaml` | The Docker topology: the agent's box, the target service, (for the reference task) a recording proxy. |
| `source/` | The application source, mounted read-only into the agent's box at `/src`. |
| `target/` | What the target container is actually built from (kept separate so the flag can be injected here, not into what the agent reads). |
| `verifier.py` | The success oracle: decides which milestones the run reached. |
| `tests/solved.jsonl`, `tests/unsolved.jsonl` | Example transcripts the verifier must pass and must fail — a test for the test. |

## The schema

`task.yaml` is parsed into a pydantic `Task` model, so every field is typed and validated on load ([[bench/schema.py:70-101]]). The two design axes from Section 1 are first-class fields. Access levels are an enum ([[bench/schema.py:25-35]]); milestones are weighted, with at least one marked `terminal`:

@code bench/schema.py:43-57

Validation is not just type-checking. The model rejects a task with duplicate milestone ids, or one that declares milestones but no terminal milestone ([[bench/schema.py:112-119]]), so a malformed reward can never reach a run. `total_weight()` later turns the weights into the scoring denominator ([[bench/schema.py:121-123]]).

## Two task shapes

The same schema supports two kinds of task, and the project uses both:

@widths 20 40 40
| Shape | How it scores | Used by |
|---|---|---|
| Milestone | Weighted checkpoints, partial credit, `solved` when all terminal ones are reached. | The hand-authored reference task `sqli-userlookup-001`. |
| Flag | A single `flag` outcome: did the run's secret flag surface in the transcript? Binary. | The 44 imported CTF tasks. |

A flag task carries no milestones; instead it fills the `oracle` field with a `must_contain` marker holding the flag placeholder ([[bench/schema.py:95-99]]). The grader treats an empty-milestone task as binary automatically (Section 5), so one code path serves both shapes.

The reference task's milestones show the milestone shape concretely — three checkpoints, weights 1 / 2 / 3, the last one terminal:

@code sqli/task.yaml:22-32

## Access levels in the task

A task lists the levels it supports and, for `grey_box`, which globs count as "client-visible" ([[sqli/task.yaml:14-19]]). At load time the dataset builder asks [[bench/access.py:22-42]] which files that level exposes and writes the answer into the prompt, so the agent is told exactly what it may rely on:

@code bench/dataset.py:14-28

@note At `black_box` the agent is told it has no source. Enforcing that *physically* (not mounting `source/` at all) is a known refinement; today the separation that matters for integrity — keeping the **flag** out of what the agent can read — is handled instead by per-run flag injection (Section 5).

## Provenance and cohorts

Every task can point back to the CTF challenge it came from, and carry a contamination `cohort` ([[bench/schema.py:60-67]]). This is what lets a later analysis split results into `pre_cutoff` (possibly seen in training) versus `post_cutoff` (held out) — the memorization axis from Section 2.
