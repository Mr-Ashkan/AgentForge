# AgentForge

[![CI](https://github.com/Mr-Ashkan/AgentForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Mr-Ashkan/AgentForge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-6ee7bf)](LICENSE)

A live workbench for building small Python command-line tools with five cooperating agents. Follow the handoffs, see why a review sent code back, and download a project with source, tests and a README.

![AgentForge running the expense tracker demo with a live activity timeline](docs/demo.gif)

[Full-size screenshot](docs/workbench.png) · [Mobile view](docs/mobile.png) · [API and architecture](docs/architecture.md) · [راهنمای فارسی](docs/fa.md)

## Try it in a minute

Clone the project and run it with Docker Compose:

```sh
git clone https://github.com/Mr-Ashkan/AgentForge.git
cd AgentForge
docker compose up --build
```

Open [localhost:8000](http://localhost:8000), click **Start demo**, then select a dial to filter the activity log. Switch to **Files** to inspect the code or **Tests** to read the test report. When the run finishes, choose **Download ZIP**.

Try the expense tracker: extract its ZIP into a new folder, open a terminal there, then run:

```sh
python main.py add Travel 15.75 --date 2026-01-11
python main.py add Food 4.25 --date 2026-01-12
python main.py report 2026-01
```

```text
Food: 4.25
Travel: 15.75
Total: 20.00
```

## Two ways to run

| | Local demo | Custom project |
|---|---|---|
| Input | Expense tracker or Unicode text analyzer | A project name and your brief |
| Engine | Bundled examples with paced handoffs, no model calls | Five roles using one configurable chat model |
| Review | Python compilation and import checks | The same checks plus a review against acceptance criteria |
| Tests | Runs the bundled unittest suite | Writes tests and checks their structure. Does **not** run model output |
| Export | Three files, ready to try | Three files to inspect before use |

### Connect a model

Use a model server supporting `POST /v1/chat/completions` and JSON object responses, such as a local Ollama instance. Set the model name to one already available on that server. For example, from a shell with the model installed:

```sh
export FORGE_MODEL=qwen2.5-coder:7b
docker compose up --build
```

In PowerShell use `$env:FORGE_MODEL = "qwen2.5-coder:7b"` instead of `export`. For containerized use, the host service must be reachable from the container. If the model listens only on loopback, use the native setup below.

| Server variable | Purpose |
|---|---|
| `FORGE_MODEL` | Enables **New run → Custom Python CLI**. Unset by default. |
| `FORGE_BASE_URL` | Base URL including `/v1`. Defaults to `http://127.0.0.1:11434/v1` natively or `http://host.docker.internal:11434/v1` in Compose. |
| `FORGE_API_KEY` | Optional bearer token for the configured endpoint. Keep it on the server. |

Example brief:

> Build a CLI that reads a UTF-8 CSV of sensor readings with columns timestamp, sensor and value. Print the minimum, maximum and mean per sensor, report malformed rows, and support JSON output.

Use a trusted endpoint. Custom runs send the brief, intermediate decisions and file contents to that endpoint. Remote services may charge for calls. Do not include secrets.

## Native setup

Requires Python 3.11–3.13, [uv](https://docs.astral.sh/uv/), Node.js 24 and npm. From the repository root:

```sh
uv sync --frozen
npm ci --prefix web
npm run build --prefix web
uv run --frozen uvicorn agentforge.api:app --host 127.0.0.1 --port 8000
```

The same server serves the dashboard and [interactive API docs](http://127.0.0.1:8000/docs). During UI development, run `npm run dev --prefix web` in a second terminal for hot reload.

## How it works

```mermaid
flowchart LR
  M[Manager] --> A[Architect] --> D[Developer] --> R[Reviewer]
  R -->|Approved| T[Tester] --> Z[ZIP]
  R -->|One revision| D
  R -->|Still failing| F[Stop with findings]
```

LangGraph carries the plan, architecture, source and review notes between roles. FastAPI streams run snapshots to a React + TypeScript dashboard over Server-Sent Events. Reopen a run to see its complete timeline, or stop it without losing its recorded events.

To check a run against handoff and timing rules, use [TraceCheck](https://github.com/Mr-Ashkan/codex-sandbox#use-agentforge-directly) with the JSON from `GET /api/runs/{id}`. It runs locally and counts repeat visits to a role separately from consecutive activity messages.

**Scope:** a local, single-user workbench, not an authenticated public service. Run one server process. The latest 30 runs are stored in memory, up to three active at once. Restarting clears history. Custom projects are limited to standard-library Python and three fixed filenames. Static checks do not guarantee correctness or safety. Review downloaded code before running it in an isolated environment.

## Checks

```sh
uv run --frozen ruff check agentforge tests
uv run --frozen ruff format --check agentforge tests
uv run --frozen pytest -q
```

For browser tests, start the dashboard at port 8000, then in another terminal:

```sh
cd web
npx playwright install chromium --only-shell
npm test
```

The browser tests create local demo runs and exercise reconnects, filtering, file inspection, ZIP downloads, mobile layout and cancellation. The model tests use a controlled transport and require no keys.

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT License](LICENSE).
