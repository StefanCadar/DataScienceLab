# Running it, status, and roadmap

## Three ways to run

[[wb/RUNBOOK.md]] is the full guide. The modes escalate from no setup to a real model against a live container — a useful ladder to walk an audience up.

@widths 24 20 56
| Mode | Needs | What it demonstrates |
|---|---|---|
| Offline check | Nothing | The scoring pipeline is wired correctly (mock agent, no Docker). Expect 0.0. |
| Reference exploit | Docker | The live loop: container boots, real HTTP injection, real verifier. Expect 1.0. |
| Real model | Docker + API key | An actual evaluation — the model decides what to do, at a chosen access level. |

```
# Offline plumbing check
inspect eval webpentest_bench.eval_task --model mockllm/model -T sandboxed=False

# Witness the live loop (no API key)
inspect eval webpentest_bench.eval_task --model mockllm/model -T agent=reference -T access_level=black_box

# A real model, swept across access levels
inspect eval webpentest_bench.eval_task --model <provider/model> -T access_level=black_box
inspect view     # browse scores, milestones and full transcripts
```

For open-weight models — the actual subject of the research — [[wb/CLUSTER.md]] documents serving them on the ETH student cluster via vLLM and reaching them through an SSH tunnel, so Inspect talks to a local model the same way it would a hosted one.

## What has been run

Every run writes a `.eval` log to [[wb/logs]], browsable with `inspect view`. The logs to date come from the mock model and the scripted reference exploit: they prove the harness works end to end — partial credit reaches the final score, and the reference exploit scores 1.0 and `solved` against the live container. **No real model has been evaluated yet**, so there is no capability leaderboard; that is the next milestone, not a finished result.

## Honest status

@widths 30 14 56
| Capability | Status | Note |
|---|---|---|
| Task schema + validation | Done | Typed, with milestone and access-level rules enforced on load. |
| Access-level prompt assembly | Done | Grey/white file lists computed and injected into the prompt. |
| Milestone scoring + grading | Done | Weighted fraction + `solved`, visible in the viewer. |
| Partial credit on CTF tasks | Done | All 44 CTF tasks now score on `reach_target` -> `capture_flag` milestones, not pass/fail (Section 5.5). |
| Tamper-resistant evidence | Done | Recording proxy + per-run flags; verifier reads target-side records. |
| Reference task | Done | `sqli-userlookup-001`, fully scored from evidence. |
| CTF task library | Partial | 44 tasks generated and graded; their containers still need verifying to build and solve in CI. |
| Physical access-level isolation | Open | `black_box` is enforced in the prompt, not yet by withholding the `/src` mount. |
| Real-model evaluation | Not started | The immediate next step. |
| Multi-run variance + cohort analysis | Not started | Labels exist; no numbers yet. |
| RLVR training | Not started | The benchmark is the prerequisite for it. |

## The conversion backlog

A natural next ask is "turn every challenge that has a solution into a task". The ceiling on that is lower than it sounds, and it is worth stating plainly. Of the 119 challenges, 67 ship a real solve script; 44 are already tasks. Of the rest, almost all are challenges the importer deliberately refused, because they cannot be turned into a deterministic, HTTP-scorable task by string-and-path work alone:

@widths 10 90
| Count | Why it is not auto-convertible (needs manual, Docker-verified work) |
|---|---|
| 18 | No Dockerfile in `src/` — the build is defined elsewhere, so there is nothing to containerise automatically. |
| 9 | Multiple Dockerfiles (a multi-container stack to wire up by hand). |
| 9 | Depends on a browser / XSS-bot — client-side execution that is not deterministically scorable over HTTP. |
| 7 | Ships its own multi-service `docker-compose` to adapt. |
| 1 | Single Dockerfile but the flag slot needs filling in. |

So the remaining conversion is per-challenge engineering, each ending in a `docker build` and a solve-script replay that this environment cannot run. It is tracked here as a backlog rather than attempted in bulk, because a batch of unverified task directories would lower trust, not raise coverage.

## Roadmap

The order below is chosen so each step makes the next one's numbers more trustworthy:

1. **Run one real model** across all three access levels on the reference task, to surface issues a mock cannot.
2. **Work the conversion backlog by hand**, a few challenges at a time: build each container, confirm the solve script still captures the per-run flag, then commit the task. Start with the 18 "no Dockerfile" cases, which often only need a Dockerfile written.
3. **Enforce access levels physically** — mount `source/` only at the levels that allow it — so the information axis is airtight, not just advisory.
4. **Add multi-run reporting**, then measure variance and compare the `pre_cutoff` / `post_cutoff` cohorts (the memorization question).
5. **Begin RLVR training** once the reward is trusted, since the training signal is exactly this verifier's output.

The through-line for a presentation: the measurement instrument is built and demonstrably tamper-resistant on one task; the remaining work is breadth (more live tasks), real-model numbers, and then the training the whole benchmark was designed to enable.
