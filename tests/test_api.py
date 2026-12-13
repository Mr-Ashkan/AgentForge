import io
import json
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from agentforge.api import create_app
from agentforge.catalog import EXAMPLES, FILES, ROLES, sample
from agentforge.provider import Provider

HEADERS = {"X-AgentForge": "1"}


@pytest.fixture
def client():
    provider = Provider()
    provider.model = ""
    with TestClient(create_app(provider, pace=0), headers=HEADERS) as test:
        yield test


@pytest.mark.parametrize("key", EXAMPLES)
def test_full_run_and_archive(client, key):
    start = client.post("/api/runs", json={"example": key})
    assert start.status_code == 201
    url = "/api/runs/" + start.json()["id"]
    stream = client.get(url + "/events")
    assert stream.headers["content-type"].startswith("text/event-stream")
    messages = [json.loads(row[6:]) for row in stream.text.splitlines() if row.startswith("data: ")]
    last = messages[-1]
    assert last["status"] == "completed", last["events"]
    assert last["checks"][-1]["passed"]
    assert {e["role"] for e in last["events"]} == set(ROLES)
    assert client.get(url).json() == last
    with ZipFile(io.BytesIO(client.get(url + "/archive").content)) as archive:
        assert set(archive.namelist()) == set(FILES)
        for file in FILES:
            assert archive.read(file).decode() == sample(key, file) == last["files"][file]


def test_input_limits_and_unknown_run(client):
    assert client.get("/api/runs/missing").status_code == 404
    assert client.post("/api/runs", json={"example": "not-a-demo"}).status_code == 422
    assert client.post("/api/runs", json={"brief": "a" * 3001}).status_code == 422
    assert (
        client.post("/api/runs", json={"title": "CLI", "brief": "Hello world"}).status_code == 409
    )
    assert client.get("/api/runs").json() == []


def test_cancellation_and_capacity():
    with TestClient(create_app(), headers=HEADERS) as test:
        ids = [test.post("/api/runs", json={"example": "text"}).json()["id"] for _ in range(3)]
        assert test.post("/api/runs", json={"example": "text"}).status_code == 429
        url = "/api/runs/" + ids[0]
        assert test.get(url + "/archive").status_code == 409
        for _ in range(2):
            assert test.post(url + "/stop").json()["status"] == "stopped"
        assert test.get(url + "/archive").status_code == 409
        assert test.get("/api/runs").json()[0]["id"] == ids[-1]


def test_requires_client_header():
    with TestClient(create_app()) as test:
        assert test.post("/api/runs", json={"example": "text"}).status_code == 422
