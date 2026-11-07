# Summary

This project set out to measure how well LLM agents can penetration-test web applications, and later to improve lightweight open-weight models using reinforcement learning with verifiable rewards (RLVR). So far the work has produced three things: two written proposals, a database of 119 web CTF challenges, and a working draft of a benchmark harness with one example task.

The harness runs end to end, but **no real model has been evaluated yet**, and the scoring has a flaw that must be fixed before any results can be trusted (see [[bench/scorers/classes/sqli.py:30-40]] and Section 7.1).

## Where things stand

@widths 25 13 62
| Area | Status | What exists today |
|---|---|---|
| Proposals | Drafted | Two LaTeX proposals with compiled PDFs: a benchmark proposal and an RLVR proposal. |
| CTF database | Collected | 119 web challenges with metadata, source and solutions. They are not yet connected to the benchmark. |
| Benchmark harness | Working draft | Task schema, access levels, milestone scoring, four tools and an Inspect entry point. All 16 tests pass. |
| Benchmark tasks | One example | `sqli-userlookup-001`, a small hand-written SQL injection target. |
| Live evaluation | Plumbing only | A scripted exploit solved the live container once. All logged runs used a mock model. |
| Task generator | Not started | No procedural generation code exists. |
| RLVR training | Not started | No training code exists. |
| Multi-run evaluation | Not started | No variance or contamination measurements exist. |

## How to read this report

Code references such as [[bench/schema.py:25-35]] are clickable and open those exact lines on GitHub. They point to commit `62ec11e`, so they keep showing the same code as the project changes. The repository is not public, so readers must be signed in to a GitHub account with access to it. Three shorthands keep the references readable:

@widths 15 85
| Shorthand | Stands for |
|---|---|
| `bench/` | `webpentest-bench/src/webpentest_bench/` |
| `sqli/` | `webpentest-bench/tasks/sqli-userlookup-001/` |
| `wb/` | `webpentest-bench/` |

Section 9 explains how to add to this report as the project moves on.
