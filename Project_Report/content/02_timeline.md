# Research motivation

The code exists to serve a research argument laid out in two short proposals. You do not need the proposals to understand the harness, but they explain *why* it is shaped the way it is — and they are the natural first slide of a presentation.

## The gap being targeted

Frontier models (Claude, GPT-class) are already capable at offensive-security reasoning, but they are large and expensive to run. A line of recent work shows that a **small** open-weight model (4–8B parameters) fine-tuned with **RLVR** can match or beat those giants on a *narrow* security task, at a fraction of the cost. The RLVR proposal cites results such as a 4B model reaching about 96% on Linux privilege escalation — close to a frontier model — while cutting cost per solved task by more than 100× ([[RLVR_Proposal/content/04_background.tex]]).

RLVR means: let the model attempt a task, check the outcome with an automatic **verifier**, and reward it only when the outcome is genuinely correct. "Verifiable" is the crucial word — the reward cannot be a model's opinion; it must be a fact about the world (the flag was captured, the record was extracted). That requirement is exactly why a benchmark with a trustworthy automatic verifier has to exist *before* any training can start.

The proposals position the work against existing systems on four axes and find one empty cell: **RLVR + a lightweight model + web pentesting + white-box access**, together, has not been done ([[RLVR_Proposal/content/04_background.tex]]). Filling it is the thesis.

## The two proposals

@widths 26 74
| Proposal | What it argues |
|---|---|
| Benchmark (dataset) | Build a bespoke white-box web-pentest benchmark for lightweight open-weight LLMs, because existing benchmarks are unreliable. See [[Dataset_Proposal.pdf]] and [[Dataset_Proposal/content]]. |
| RLVR | Fine-tune lightweight models with RLVR on CTF data, then evaluate on that benchmark. See [[RLVR_Proposal.pdf]] and [[RLVR_Proposal/content/06_objectives.tex]]. |

The benchmark proposal is the one the current code follows; the RLVR proposal is the next phase it unlocks. The CTF database can serve both — as benchmark targets and, later, as training tasks.

## Why existing benchmarks are judged unreliable

The benchmark proposal's case for building something new rests on three recurring problems in LLM-pentest evaluation, and the harness is a direct response to each:

@widths 26 44 30
| Problem | What goes wrong | The design answer |
|---|---|---|
| Memorization | Models may have seen a public challenge *and its published solution* during training, inflating scores. | Per-run random flags that live only in the target container; `pre_cutoff` / `post_cutoff` cohort labels (Section 5, Section 7). |
| Variance | The same scenario can swing widely in success rate across identical runs, so a single number means little. | A fixed agent scaffold and a deterministic verifier, built to support many repeated runs (Section 6). |
| Coarse scoring | Pass/fail hides *how far* an agent got, which is a weak training signal. | Weighted milestones giving partial credit (Section 4, Section 5). |

These three problems — memorization, variance, coarse scoring — are the cleanest way to motivate the whole design in a talk: each one maps to a concrete mechanism in the code.
