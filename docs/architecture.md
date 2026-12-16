# Runtime and API

The FastAPI application owns an in-memory run registry. Each submission receives an opaque ID, an independent asyncio task and a LangGraph state graph. A browser can leave and return without cancelling work. This is a local tool. Anyone who can reach the API can see its runs.

| Endpoint | Behavior |
|---|---|
| GET /api/config | Model name or null, plus available examples |
| POST /api/runs | Start a local example or a custom project |
| GET /api/runs | Newest first, lightweight summaries |
| GET /api/runs/{id} | Current run, elapsed seconds, files, events and checks |
| GET /api/runs/{id}/events | SSE snapshots, ending at a terminal state |
| POST /api/runs/{id}/stop | Stop a run. Repeating the request preserves its final state |
| GET /api/runs/{id}/archive | ZIP of a completed run; otherwise 409 |

Both POST endpoints require the header `X-AgentForge: 1`. It is not authentication.

```sh
curl -X POST http://127.0.0.1:8000/api/runs \
  -H 'Content-Type: application/json' -H 'X-AgentForge: 1' \
  -d '{"example":"text"}'
```

Replace the example body with a title and brief for a configured model:

```json
{"title":"Sensor report","brief":"Read a CSV and print the average by sensor."}
```

Use the returned ID to follow the stream. Each data frame replaces the previous snapshot, so reconnecting does not duplicate activity. A heartbeat keeps quiet streams open. The browser closes the stream on completion, cancellation or failure.

## Boundaries

- The Manager defines up to six criteria. The Architect designs a single module. The Developer writes the implementation and documentation. The Reviewer inspects the source and may request one revision. A second rejection ends the run.
- The Tester supplies a unittest module. Source and tests are compiled without executing the resulting code objects. The static check looks for an import of `main` and a `test_` method on a `unittest.TestCase` subclass. It recognizes common aliases and `IsolatedAsyncioTestCase` for async tests. Dynamic test factories are outside its scope. Only bundled demos can launch unittest, in a fixed example directory. Import checks are diagnostics, not a sandbox.
- Custom requests use a server-configured endpoint and Pydantic response schemas. A successful custom run typically uses five model calls, up to seven with a revision. The overall timeout is seven minutes. Stopping a run cancels local work but may not stop processing at a remote provider.
- ZIP member names are fixed to `main.py`, `test_main.py`, and `README.md`. Responses are rendered as text and never used as paths or shell commands.
- The in-memory registry evicts the oldest finished run at capacity. No database or background queue is required. Do not run multiple workers against this registry.
