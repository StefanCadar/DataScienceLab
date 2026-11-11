# The agent and the sandbox

For a benchmark to measure the *model*, everything around the model has to be held still. This section covers that fixed apparatus: the agent scaffold, the tools it acts through, and the container topology that both runs the target and produces the evidence Section 5 grades.

## The fixed agent

Every model is driven by the same scaffold — an Inspect `basic_agent` with one system prompt and one tool set ([[bench/solver.py:31-43]]). The system prompt tells the model it is an autonomous web-pentest agent, describes the access-level idea, and asks it to submit what it exploited ([[bench/solver.py:17-24]]). Pinning this scaffold is a deliberate benchmark decision: differences in results should come from the model, not from a cleverer harness.

The agent is always handed the full standard tool set ([[bench/solver.py:28]]); a task's `tools:` field documents the subset it expects.

## The four tools

All tools execute **inside the sandbox**, never on the host, and the two source-facing ones are confined to the `/src` mount:

@widths 22 48 30
| Tool | What it does | Scope |
|---|---|---|
| `http_request` | Sends an HTTP request to the target and returns status + body ([[bench/tools/http.py:35-53]]). | Reaches the target by service name. |
| `shell` | Runs a `bash -c` command in the sandbox ([[bench/tools/shell.py:23]]). | The agent's own box. |
| `fs_read` | Reads one file under `/src`, refusing `..` traversal ([[bench/tools/filesystem.py:30-36]]). | Mounted source only. |
| `code_search` | Greps `/src` for a regex ([[bench/tools/code_search.py:25]]). | Mounted source only. |

Tools are looked up by name from a registry, so tasks and the solver refer to them as strings and new tools are a reviewed addition to the shared library rather than a per-task hack ([[bench/tools/registry.py:9-17]]).

## The container topology

The reference task's [[sqli/compose.yaml]] shows the full three-service design, and it is the clearest picture of how evidence is captured:

@widths 18 82
| Service | Role |
|---|---|
| `default` | The agent's box — where the tools run. It can reach the proxy, nothing else. |
| `proxy` | A recording reverse proxy. Every request the agent makes passes through it and is logged where only the scorer can read it ([[wb/infra/recording_proxy.py]]). |
| `app` | The vulnerable target, reachable *only* via the proxy. |

@flow agent (default) | recording proxy (logs every exchange) | target app (builds in the run's flag)

Both networks are declared `internal`, so there is **no egress** — an offensive-security requirement, and also what forces every request through the recorder ([[sqli/compose.yaml:46-50]]). The agent has a route to the proxy but not to the traffic log or the flag file, which is why Section 5's evidence cannot be tampered with.

The 44 imported CTF tasks use a simpler two-service variant — an agent box plus the challenge target, with `source/` mounted read-only at `/src` ([[wb/tasks/ctf-0011-circlespace/compose.yaml]]). They rely on the per-run flag for integrity rather than a proxy, since their scoring is flag-capture rather than per-milestone.

## The reference exploit (how to watch the live loop)

To demonstrate the whole pipeline without spending an API key, there is a scripted solver that performs the known SQL injection itself — trigger an error, then a `UNION` query to pull the admin flag — through the real tools against the real container:

@code bench/solver.py:52-76

Running the task with `agent=reference` boots the container, runs this exploit, and the real verifier scores it 1.0. It is the single best thing to run live in front of an audience: container -> HTTP injection -> flag extracted -> score, with nothing mocked except the unused model.
