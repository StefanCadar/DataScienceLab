# Progress and next steps

## Progress against the benchmark proposal

This table follows the mandatory and optional tasks in [[Dataset_Proposal/content/07_tasks.tex:3-20]].

@widths 37 15 48
| Proposal task | Status | Evidence |
|---|---|---|
| Build a procedurally generated environment covering the main OWASP classes | Early | One hand-written SQLi task, no generator, and 119 unconverted CTFs. |
| Define a verifiable reward and scoring scheme | Partial | Milestone grading works, but the verifier can be fooled (Section 7.1). |
| Establish a reliable multi-run evaluation protocol | Not started | Cohort labels exist. No variance or contamination results exist. |
| Train a lightweight open-weight model with RLVR | Not started | No training code. |
| Evaluate and compare against other models | Not started | No real model has been run. |
| Optional: release the artifacts | Not started | CONTRIBUTING and a placeholder LICENSE exist. |

## Suggested order

This order is a recommendation rather than an agreed plan. Each step makes the next one's results more reliable.

1. **Fix scoring and access control** (Section 7.1), and add a test showing that reading the source alone does not score.
2. **Run one real model** at all three access levels on the example task, to find problems that a mock cannot reveal.
3. **Convert a few CTFs into tasks**, ideally from different vulnerability classes, starting with the 84 that have solution scripts. Fix `new-task` and enable CI first, since this is when they start to matter.
4. **Decide the scope questions below**, because they determine how much conversion is needed.
5. **Add multi-run reporting**, then measure variance and compare the two cohorts.
6. **Start RLVR training** once the rewards can be trusted, since the training signal would depend on the same verifier.

## Decisions for the team

- **One proposal or both?** The repository does not record whether the project is the benchmark, the RLVR work or a combination. This determines how much effort goes to steps 5 and 6.
- **Generated tasks or converted CTFs?** The proposal calls for procedural generation to resist contamination, while the work so far has gone into collecting CTFs. Using both is possible, but the split needs deciding.
- **Keep the real-world and multi-host claims?** Either plan work to support them or update the proposal's comparison table (Section 7.3).
- **How should cutoffs work across models?** The single 2024 cutoff needs to become per-model before several models can be compared fairly.
