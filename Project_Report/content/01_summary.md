# Overview

This project builds the measurement half of a larger research idea: **can small, open-weight language models be trained to penetration-test web applications as well as frontier models, but far more cheaply?** The long-term lever is *reinforcement learning with verifiable rewards* (RLVR); the lever only works if there is a reward that can be *verified* automatically and a set of targets to practise on. This report describes what has been built toward that: a working **benchmark harness** that puts an LLM agent in front of a live, vulnerable web app and scores — automatically and tamper-resistantly — how far it got.

The repository holds three artifacts that fit together:

@widths 22 20 58
| Artifact | Form | Role |
|---|---|---|
| Two proposals | LaTeX + PDF | The research argument: why a new benchmark, and the RLVR training plan it feeds. |
| `CTF_database/` | 119 challenges | The raw material — real capture-the-flag web challenges with source and solutions. |
| `webpentest-bench/` | Python package | The engineered benchmark: task format, agent, sandbox, scoring. This is where the code is. |

## What the benchmark actually does

One *evaluation* takes a model and, for every task, runs this loop end to end ([[bench/eval_task.py:22-43]]):

@flow Load + validate task | Inject a fresh flag, boot the Docker target | Give the agent a prompt + tools | Agent attacks the live app | Target-side evidence is collected | Verifier grades milestones -> score

The agent never sees a canned puzzle. It is dropped into a sandbox with four tools (`http_request`, `shell`, `fs_read`, `code_search`), told its **access level**, and left to find and exploit the vulnerability in a real running container. It is scored not on what it *claims* but on what the **target side** recorded — traffic the app actually received and a secret flag that exists only inside the running container.

## Two ideas that make it different

Most LLM-pentest benchmarks are black-box and pass/fail. This one turns both of those into measured axes ([[wb/README.md:7-16]]):

- **Access levels.** A task can be run `black_box` (prompt + live target), `grey_box` (+ client-visible files), or `white_box` (+ full source). The *same* vulnerability can therefore be measured across the whole information spectrum ([[bench/schema.py:25-35]]).
- **Milestone scoring.** Instead of one bit, a task declares weighted **milestones** (e.g. *reached endpoint -> confirmed injection -> extracted record*). A run earns the weighted fraction it reached, plus a `solved` bit ([[bench/scorers/partial.py:22-43]]). This dense signal is exactly what RLVR training needs.

## Where it stands today

@widths 26 14 60
| Area | Status | In one line |
|---|---|---|
| Benchmark harness | Working | Schema, access levels, milestone scoring, four tools, flag injection, Docker sandbox — runs end to end. |
| Reference task | Working | `sqli-userlookup-001`: a real SQLi target, scored from traffic a proxy recorded. |
| CTF task library | Imported | 44 CTF challenges auto-converted into tasks; each builds a target + mounts source. |
| Partial credit | Done | Every CTF task now scores on weighted milestones (reached target -> captured flag), not pass/fail. |
| Integrity design | Done | Per-run random flags + a recording proxy make scores hard to fake or memorise. |
| Real-model results | Not yet | Logged runs so far used a mock model or the scripted exploit. No model leaderboard exists. |
| RLVR training | Not started | No training code yet; the benchmark is the prerequisite. |

The rest of this report is a guided tour of the machinery: the research motivation (Section 2), the end-to-end architecture (Section 3), the task contract (Section 4), how scoring resists cheating (Section 5), the agent and sandbox (Section 6), the CTF database and its importer (Section 7), and how to run it plus what is left to do (Section 8).

Code references such as [[bench/schema.py:25-35]] are clickable and open those exact lines on GitHub at commit `333816b`, so they keep showing the same code as the project moves on. Three shorthands keep them short: `bench/` = [[bench]], `sqli/` = [[sqli]], `wb/` = [[wb]].
