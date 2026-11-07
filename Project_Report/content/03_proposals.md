# The two proposals

Both proposals share the same LaTeX layout: a template in `template/` and numbered files in `content/`. The compiled versions are [[Dataset_Proposal.pdf]] and [[RLVR_Proposal.pdf]]. The figures below are claims from the proposals and their citations. They were not re-checked for this report.

## Benchmark proposal

[[Dataset_Proposal/content/00_meta.tex:4]] is titled *Bespoke Benchmark for white-box web-based pentesting LLMs*. It argues that existing benchmarks are unreliable in ways a new one could address ([[Dataset_Proposal/content/04_background.tex:3-14]]):

- **Memorization:** CTFusion found 71 memorization events, and scores dropped 29% once they were removed.
- **Variance:** a 400-run study found 25-85% success across identical runs of the same scenario.
- **Coarse scoring:** most benchmarks report only pass or fail.

Its comparison table covers 14 existing benchmarks across six dimensions ([[Dataset_Proposal/content/04_background.tex:16-51]]). Its planned tasks ([[Dataset_Proposal/content/07_tasks.tex:3-13]]) are to build a procedurally generated environment, define a verifiable scoring scheme, establish a multi-run evaluation protocol, train a lightweight model with RLVR, and compare it against other models. Section 8.1 tracks each of these.

## RLVR proposal

[[RLVR_Proposal/content/00_meta.tex:4]] is titled *Augmenting White Box Pentesting with lightweight LLMs using RLVR* (the source spells it "leightweight"). It starts from reported RLVR results on small models, such as a 4B model reaching about 96% on Linux privilege escalation at far lower cost per task ([[RLVR_Proposal/content/04_background.tex:3-13]]). It identifies the combination of RLVR, lightweight models, web pentesting and white-box access as unexplored ([[RLVR_Proposal/content/04_background.tex:18-44]]).

Its plan is to fine-tune lightweight models on a CTF dataset, then evaluate them on state-of-the-art benchmarks ([[RLVR_Proposal/content/06_objectives.tex:3-8]]).

## How they relate to the code

All the code so far follows the benchmark proposal, and the CTF database could also serve as the RLVR proposal's training data. The repository does not record whether one proposal was chosen over the other, though the benchmark proposal does include RLVR training as one of its tasks.

The harness has also moved beyond the proposal in one respect. The proposal is white-box only, while the code treats black-, grey- and white-box access as a measured axis ([[wb/README.md:7-16]]).
