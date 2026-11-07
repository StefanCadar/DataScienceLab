# Running it and results so far

## How to run

[[wb/RUNBOOK.md]] is the full guide. There are three modes, from no setup to a real evaluation. Run these from `webpentest-bench/` after `pip install -e .`:

@widths 25 19 56
| Mode | Needs | What it shows |
|---|---|---|
| Offline check | Nothing extra | The scoring pipeline is wired correctly. Expect a score of 0.0. |
| Reference exploit | Docker | The live loop works: container, HTTP, exploit and verifier. Expect 1.0. |
| Real model | Docker and an API key | An actual evaluation, which has not been run yet. |

```
# Offline check
inspect eval webpentest_bench.eval_task --model mockllm/model -T sandboxed=False

# Reference exploit
python -m inspect_ai eval src/webpentest_bench/eval_task.py --model mockllm/model -T agent=reference -T access_level=black_box

# Real model
inspect eval webpentest_bench.eval_task --model <provider/model> -T access_level=black_box

# Browse results
inspect view
```

## Logged runs

[[wb/logs]] holds 15 runs from 2026-11-03. **All of them used `mockllm/model`, so none of the scores says anything about how capable a model is.** They only show that the harness works.

@widths 37 9 54
| Run type | Runs | Outcome |
|---|---|---|
| Mock model with scripted answers or no action | 12 | Scores of 0.0, 0.5 and 1.0, as scripted. This confirms partial credit reaches the final score. |
| Reference exploit against the live container | 1 | Scored 1.0 and solved, reaching all three milestones (run `15-09-44`). |
| Failed runs | 2 | One mock ran out of scripted outputs. One reference run was started with no sandbox (`15-04-06`). |

The reference exploit run is the most meaningful one. It shows the container, tools and verifier working together on a real injection, although the exploit itself was scripted.
