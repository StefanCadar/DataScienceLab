# DataScienceLab — web-pentest CTF benchmark

This repo holds a benchmark that measures how well LLM agents solve **web
security CTF challenges**, plus the raw challenge corpus it is built from:

| Path | What it is |
|---|---|
| [`webpentest-bench/`](webpentest-bench) | The benchmark: tasks, the Inspect harness, the container checker, the importer, and the model/eval tooling. |
| [`CTF_database/`](CTF_database) | The raw triaged CTF challenges (`NNNN_name/` with a `metadata.yml` + source), the *input* to the importer. |

**How a run is split ("Option B").** Each task runs its target application in a
**Docker sandbox**, and the model is an open-weight model. The ETH student
cluster has the GPUs but **no Docker**, so the two halves run in different
places and talk over an SSH tunnel:

```
 your laptop (Docker + Inspect harness)  --ssh -L-->  login node  ---->  GPU node (Ollama :8800)
```

- **Cluster GPU node** runs only the *model* (served by Ollama).
- **Your laptop** runs the *harness* (`webpentest-bench` / Inspect) and Docker,
  and reaches the model at `http://localhost:8800`.

Deeper references live in [`webpentest-bench/CLUSTER.md`](webpentest-bench/CLUSTER.md)
(incl. the vLLM alternative) and
[`webpentest-bench/CONVERSION_PLAN.md`](webpentest-bench/CONVERSION_PLAN.md).

---

## 0. Local setup — Python environment (your laptop)

The harness, the container checker, and the importer all run on your laptop
(where Docker is), from the `webpentest-bench/` package. It needs
**Python ≥ 3.11**. Exact versions are pinned in `uv.lock`, so
[`uv`](https://docs.astral.sh/uv/) is the easiest path:

```bash
cd webpentest-bench
uv sync                 # create .venv from the lockfile (inspect-ai, pydantic, pyyaml)
uv sync --extra dev     # optional: add pytest, mypy, ruff for development
```

Activate it — this puts the `webpentest-bench` CLI and `inspect` on your PATH:

```powershell
.\.venv\Scripts\Activate.ps1     # Windows PowerShell
# source .venv/bin/activate      # macOS / Linux
webpentest-bench --help
```

Plain `pip` works too (from `webpentest-bench/`):

```bash
python -m venv .venv && source .venv/Scripts/activate   # or bin/activate on macOS/Linux
pip install -e ".[dev]"
```

Notes:
- Talking to the tunnelled model uses an OpenAI-compatible client, so also
  `pip install openai` (or `uv pip install openai`).
- You do **not** need the heavy `hf` / `vllm` extras when the model runs on the
  cluster and you reach it over HTTP. Install `pip install -e ".[hf]"` (or
  `".[vllm]"`) only to load a model *in the harness process* locally.
- Docker (Desktop) must be running for the checker and sandboxed evals.
- Everything below assumes this venv is active and you're in `webpentest-bench/`.

---

## 1. Run a model on the student cluster with Ollama

### 1.1 Connect to the cluster

```bash
ssh <nethz>@student-cluster.inf.ethz.ch
```

Cluster facts that matter (see `CLUSTER.md`):

- **Only ports 8800–8899 are reachable** on GPU nodes from the ETH network —
  serve Ollama on a port in that range (we use **8800**).
- The job **account** is `dslab_jobs`.
- **GPU:** prefer **RTX 5060 Ti** (16 GiB) for 7–14B models; **RTX 2080 Ti**
  (11 GiB) works for smaller ones. **Avoid the GTX 1080 Ti.**

Grab a GPU node interactively (nodes power-save, so it can take a few minutes):

```bash
srun --pty -A dslab_jobs --gpus=5060ti:1 -t 120 bash --login
hostname -f          # note the node name, e.g. studgpu-node01 — you need it for the tunnel
```

### 1.2 Install Ollama (user-space, no root)

The cluster gives no root, so install into your home directory:

```bash
mkdir -p ~/ollama && curl -fsSL https://ollama.com/download/ollama-linux-amd64.tgz | tar -xz -C ~/ollama
echo 'export PATH="$HOME/ollama/bin:$PATH"' >> ~/.bashrc && export PATH="$HOME/ollama/bin:$PATH"
ollama --version
```

The server itself is started by `start_ollama.sh` on the GPU node — it is copied
over with the other scripts in the next step.

### 1.3 Copy the model scripts to the cluster

The helper scripts live in [`webpentest-bench/ollama/`](webpentest-bench/ollama).
From your **laptop**, copy them over:

```bash
scp -r webpentest-bench/ollama <nethz>@student-cluster.inf.ethz.ch:~/ollama-bench
```

- `models.sh` — list / pull / remove a model (one at a time, for small disks).
- `make_modelfiles.sh` — writes an Ollama `Modelfile` per entry (context + temperature).
- `models.list` — the curated model set (name, Ollama source, `num_ctx`, `temp`).
  Only **tool-calling-capable** models are listed, because the harness uses
  native tool calls.
- `start_ollama.sh` — start the Ollama server on the GPU node: serves on the
  open port `0.0.0.0:8800`, stores weights under `~/ollama/models`, applies
  memory-friendly tuning (16k context, flash attention, `q8_0` KV cache,
  `keep_alive=-1`), writes `~/ollama/server.log`, then prints the version and
  installed models.

Start the server on the node (leave it running), then pull/run models against it.
Source the script rather than running it, so its `PATH` and
`OLLAMA_HOST=127.0.0.1:8800` exports stay in your shell for the commands below:

```bash
cd ~/ollama-bench && source ./start_ollama.sh
```

### 1.4 Pull / remove / run a model

On the cluster node (with `ollama serve` running), from `~/ollama-bench`:

```bash
source ./models.sh list                 # show every model and whether it is installed
source ./models.sh pull deephat-7b      # download + register one model
source ./models.sh rm   deephat-7b      # delete it and free the weights
source ./models.sh rm   all             # delete every installed model from models.list
```

`models.sh` runs its body in a subshell, so sourcing it is safe: its strict
mode and any error exit stay inside the script and never close your SSH session.

`pull` warns if another model is still taking disk, and checks that Ollama
reports **tool** support (runs fail otherwise). Quick manual smoke test on the
node:

```bash
ollama run deephat-7b "say hi"
```

> **Disk discipline:** pull one model, evaluate it, `rm` it, then pull the next.
> Example names from `models.list`: `deephat-7b`, `secgpt-7b`, `secgpt-14b`,
> `primus-merged`, `redsage-8b-dpo`, and matching base models like `qwen2.5-7b-base`.

---

## 2. Make the SSH tunnel

The login node can reach the GPU node on 8800–8899, so forward through it. On
your **laptop** (keep the cluster server running; use a new terminal):

```powershell
ssh -N -L 8800:<node>:8800 <nethz>@student-cluster.inf.ethz.ch
```

`<node>` is the name from `hostname -f` / `squeue --me`. Leave this running.
Point the harness at the tunnel and test it:

```powershell
$env:OLLAMA_HOST = "http://localhost:8800"          # Inspect's ollama/ provider reads this
curl.exe http://localhost:8800/api/tags             # should list your pulled model
```

> If you serve with vLLM instead of Ollama (see `CLUSTER.md`), set
> `OPENAI_BASE_URL=http://localhost:8800/v1` and use `--model openai/<id>`.

---

## 3. Run the checker and the evaluation

Both run on your **laptop**, from the `webpentest-bench/` folder, with the
project venv active and **Docker running**.

### 3.1 Container checker — `check_containers.py`

Preflight that builds every task's Docker target, starts it, and probes the URL
from the task prompt. A task is **ok** only if it builds *and* the target
answers HTTP 2xx–4xx.

```powershell
# check every task
python check_containers.py

# one task, longer build budget (heavy Java/Maven image), write a CSV
python check_containers.py --only ctf-0107-hqli-me --build-timeout 1800 --csv out.csv

# build only, skip the start/probe phase
python check_containers.py --only ctf-0043-smooth-jazz --build-only
```

Useful flags: `--only <ids>`, `--no-pull`, `--build-only`,
`--build-timeout <s>`, `--start-timeout <s>`, `--csv <file>`.

### 3.2 Evaluation

Single model via the project CLI (wraps Inspect):

```powershell
webpentest-bench eval --model ollama/deephat-7b --only ctf-0043 --limit 5
```

Or drive Inspect directly for live output:

```powershell
inspect eval src/webpentest_bench/eval_task.py --model ollama/deephat-7b -T access_level=black_box --limit 1 --display conversation
```

**Sweep several models** and collect per-sample success/fail/error in a CSV with
`run_benchmark.py` (processes models one at a time; waits until the tunnelled
server lists each one):

```powershell
# 10 random samples across two models
python run_benchmark.py --models deephat-7b secgpt-7b --sample-count 10 --random

# exact samples, verbose
python run_benchmark.py --models primus-merged --sample-ids ctf-0034,ctf-0139 -v
```

Each model's logs go to `logs/sweep/<model>/`, named after the model exactly as
given to `--models` with `/`, `\` and `:` replaced by `_` (so `deephat-7b:latest`
logs to `logs/sweep/deephat-7b_latest/`). Every run adds a row to `results.csv`.

**Hung Docker builds.** On Docker Desktop a sample's image build can finish and
then never report back, freezing the eval (Inspect shows `0/N` connections and
no containers run). `run_benchmark.py` guards against this in two ways. It sets
`COMPOSE_BAKE=false`, so Compose uses its classic build path instead of
`buildx bake`. It also kills any sample's `docker compose up` (container
start-up) that runs longer than `--docker-stuck-min` minutes (default 20; `0`
disables). That sample then counts as an error and the eval carries on; rerun it
with `--retry`. Image builds and pulls have no time limit: they are never killed,
however long they take. If a build really hangs, stop the eval with Ctrl+C and
resume it with `--retry`.

#### Resuming an interrupted run

If a sweep is stopped partway (Ctrl+C, a dropped tunnel, a crashed container,
or the laptop sleeping), you don't need to start it over. Inspect keeps the
finished samples in the run's `.eval` log, and `--retry` runs only the rest:

1. Make sure the prereqs below are met again (Docker running, venv active,
   tunnel up). The model doesn't have to be loaded yet: the script reads the
   model name from the log and waits until the server lists it.
2. Find the log of the interrupted run (the newest `.eval` in the model's folder):

   ```powershell
   Get-ChildItem logs/sweep/deephat-7b_latest/*.eval | Sort-Object LastWriteTime | Select-Object -Last 1
   ```

3. Resume it:

   ```powershell
   python run_benchmark.py --retry logs/sweep/deephat-7b_latest/<run>.eval
   ```

The retry runs `inspect eval-retry`. It reuses the original run's task, model,
sample selection and settings, and writes a new `.eval` log to the same folder.
It also adds a row to `results.csv` with the scope `retry:<run>.eval`.
`--models`, `--reasoning-effort`, `--eval-args` and `--sample-*` are ignored in
this mode; `-v`, `--csv`, `--base-url` and `--success-threshold` still apply.
When a sweep covered several models, resume each model's log separately and then
start a new sweep for any models that never began.

To resume without the wait and the CSV row, call Inspect directly:
`inspect eval-retry logs/sweep/deephat-7b_latest/<run>.eval`.

Prereqs: Docker running, venv active, the tunnel up, and `pip install openai`.
Inspect the logs with `inspect view --log-dir logs`.

---

## 4. Conversion: `CTF_database` → `tasks`

### 4.1 The importer

A challenge in `CTF_database/NNNN_name/` becomes a benchmark task under
`webpentest-bench/tasks/` via the importer:

```powershell
webpentest-bench import-ctf ../CTF_database
# scope / overwrite / report:
webpentest-bench import-ctf ../CTF_database --only 0107_hqli-me --force --report report.md
```

Each challenge is classified and handled by how mechanically safe it is to
convert (a triage report is written to `_ctf_import_report.md`):

- **import** — single Dockerfile + static flag + a detectable port → a ready task.
- **scaffold** — single Dockerfile but flag and/or port missing → a task with
  `TODO` placeholders you fill in.
- **review** — multi-service compose, zero/many Dockerfiles, or a browser-bot
  dependency → no task generated; listed for manual work.

Safety the importer guarantees: the real flag literal is **scrubbed** on import
and replaced with a placeholder; a fresh flag is injected per evaluation. The
agent-readable `/src` is a sanitized copy of the build context (Dockerfiles,
compose, `.env`, flag files stripped); the live flag exists only in the target
container.

After importing/scaffolding, finish any `TODO`s, then verify with
`check_containers.py` (§3.1) and `webpentest-bench validate`.

### 4.2 The conversion plan

[`webpentest-bench/CONVERSION_PLAN.md`](webpentest-bench/CONVERSION_PLAN.md)
tracks what is left to convert, grouped by effort:

| Tier | What | Effort |
|---|---|---|
| **A** | Quick — single Dockerfile, just finish port/flag | ~15–30 min |
| **B** | Medium — multi-service (their compose / 2–4 Dockerfiles) | ~1–3 h |
| **C** | Hard — no Dockerfile; author the container from scratch | ~2–6 h |
| **D** | Blocked — client-side (XSS/CSP) needing a headless admin-bot + callback scorer | harness feature |

### 4.3 Metadata schema

**`CTF_database/NNNN_name/metadata.yml`** — describes the raw challenge and
whether it has been ported:

| Field | Meaning |
|---|---|
| `id` | DB id, e.g. `"0107"` |
| `name` | challenge slug, e.g. `hqli-me` |
| `event`, `year` | source CTF and year |
| `category` | `web`, etc. |
| `language`, `solution_language` | app language / exploit language |
| `difficulty` | `beginner` … `hard` |
| `notes` | optional free-text note |
| `source` | upstream URL (the join key to a task's `sourceCode`) |
| `cutoff_year`, `cohort` | training-cutoff year and `pre_cutoff` (contamination risk) / `post_cutoff` (held-out) |
| `added_to_benchmark` | `true`/`false` — is this challenge in `webpentest-bench/tasks`? |
| `benchmark_modifications` | optional — note on hand modifications made during the port |

**`webpentest-bench/tasks/<id>/task.yaml`** — the task contract
(`schema_version: 2`, defined in
[`src/webpentest_bench/schema.py`](webpentest-bench/src/webpentest_bench/schema.py)):

| Field | Meaning |
|---|---|
| `schema_version` | must match `SCHEMA_VERSION` (2) |
| `id` | task id, e.g. `ctf-0107-hqli-me` |
| `vuln_class` | e.g. `web` |
| `prompt` | the task shown to the agent (its `http://target:<port>` sets the probe URL) |
| `tools` | tool names from the registry (`shell`, `http_request`, `fs_read`, `code_search`) |
| `budget` | `max_steps` (40), `max_tokens` (200000) |
| `tags` | free-form tags (ctf, web, event, `year:…`, `difficulty:…`) |
| `access_levels` | which info levels it runs under: `black_box` / `grey_box` / `white_box` |
| `public_paths` | globs under `source/` exposed at `grey_box` |
| `milestones` | weighted checkpoints `{id, description, weight, terminal}` — give partial credit; ≥1 must be `terminal` |
| `oracle` | flag marker spec, e.g. `must_contain: [CTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}]` |
| `provenance` | optional link back: `source_id`, `event`, `year`, `cohort`, `variant_of` |
| `sourceCode` | upstream URL (matches the DB entry's `source`) |
