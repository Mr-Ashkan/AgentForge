"""Local, single-process API and dashboard."""

import asyncio
import io
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .catalog import EXAMPLES, FILES
from .provider import Provider
from .workflow import Run, execute

WEB = Path(__file__).parent.parent / "web" / "dist"


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    example: str | None = None
    title: str = Field(default="", max_length=70)
    brief: str = Field(default="", max_length=3000)


def create_app(provider: Provider | None = None, pace: float = 1.0):
    engine = provider or Provider()
    runs: dict[str, Run] = {}
    tasks: dict[str, asyncio.Task] = {}

    @asynccontextmanager
    async def lifespan(app):
        yield
        pending = list(tasks.values())
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

    app = FastAPI(title="AgentForge", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    def find(run_id: str) -> Run:
        if run_id not in runs:
            raise HTTPException(404, "Run not found. History is kept in memory.")
        return runs[run_id]

    @app.get("/api/config")
    async def config():
        return {
            "model": engine.model or None,
            "examples": [
                {"id": key, "title": value.title, "brief": value.brief}
                for key, value in EXAMPLES.items()
            ],
        }

    @app.get("/api/runs")
    async def history():
        return [r.summary() for r in reversed(runs.values())]

    @app.post("/api/runs", status_code=201)
    async def start(req: Request, x_agentforge: Annotated[str, Header()]):
        if x_agentforge != "1":
            raise HTTPException(403, "Missing client header")
        if req.example is not None:
            if req.example not in EXAMPLES:
                raise HTTPException(422, "Unknown demo")
            example = EXAMPLES[req.example]
            run = Run(example.title, example.brief, req.example)
        else:
            if not engine.model:
                raise HTTPException(409, "Set FORGE_MODEL on the server for custom projects.")
            if not req.title or len(req.brief) < 10:
                raise HTTPException(
                    422, "Enter a project name and a brief of at least 10 characters."
                )
            run = Run(req.title, req.brief, None)
        if sum(r.status == "running" for r in runs.values()) >= 3:
            raise HTTPException(429, "Three runs are active. Stop one or wait for completion.")
        if len(runs) >= 30:
            oldest = next(key for key, item in runs.items() if item.status != "running")
            del runs[oldest]
        runs[run.id] = run
        task = asyncio.create_task(execute(run, engine, pace))
        tasks[run.id] = task
        task.add_done_callback(lambda _: tasks.pop(run.id, None))
        return run.summary()

    @app.get("/api/runs/{run_id}")
    async def detail(run_id: str):
        return find(run_id).snapshot()

    @app.get("/api/runs/{run_id}/events")
    async def events(run_id: str):
        run = find(run_id)

        async def stream():
            while True:
                changed = run.changed
                if changed.is_set():
                    run.changed = changed = asyncio.Event()
                done = run.status != "running"
                yield "data: " + json.dumps(run.snapshot(), ensure_ascii=False) + "\n\n"
                if done:
                    return
                while not changed.is_set():
                    try:
                        await asyncio.wait_for(changed.wait(), timeout=12)
                    except TimeoutError:
                        yield ": keepalive\n\n"

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/runs/{run_id}/stop")
    async def stop(run_id: str, x_agentforge: Annotated[str, Header()]):
        if x_agentforge != "1":
            raise HTTPException(403, "Missing client header")
        run = find(run_id)
        if run.status == "running":
            run.finish("stopped", "Run stopped")
            tasks[run.id].cancel()
        return run.summary()

    @app.get("/api/runs/{run_id}/archive")
    async def archive(run_id: str):
        run = find(run_id)
        if run.status != "completed":
            raise HTTPException(409, "Complete the run before exporting.")
        buffer = io.BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED) as bundle:
            for name in FILES:
                bundle.writestr(name, run.files[name])
        return Response(
            buffer.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="agentforge-{run.id[:8]}.zip"'},
        )

    if WEB.is_dir():
        app.mount("/", StaticFiles(directory=WEB, html=True), name="dashboard")
    return app


app = create_app()
