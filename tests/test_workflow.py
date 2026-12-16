import asyncio
import json

import httpx
import pytest

from agentforge.checks import inspect_source
from agentforge.provider import Plan, Provider, RunError
from agentforge.workflow import Run, execute


class Model:
    model = "test"

    def __init__(self, always_fail=False):
        self.calls = []
        self.always_fail = always_fail

    async def ask(self, role, instruction, context, schema):
        self.calls.append(role)
        retry = self.calls.count("Developer") > 1
        if role == "Developer" and retry:
            assert context["issues"] == ["Return a number"]
        response = {
            "Manager": {"criteria": ["Return 42"]},
            "Architect": {"design": "Standalone function"},
            "Developer": {
                "source": "def answer(): return 42" if retry else "def answer(): return None",
                "readme": "Use the answer function.",
            },
            "Reviewer": {"issues": [] if retry and not self.always_fail else ["Return a number"]},
            "Tester": {
                "tests": "import unittest, main\nclass Test(unittest.TestCase):\n"
                "    def test_answer(self): self.assertEqual(main.answer(), 42)\n"
            },
        }
        return schema.model_validate(response[role])


def test_review_changes_program_without_executing_model_output(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Custom code must never run on the host.")

    monkeypatch.setattr("agentforge.workflow.run_example", forbidden)
    model = Model()
    run = Run("Answer", "Return a number", None)
    asyncio.run(execute(run, model))
    assert run.status == "completed", run.events
    assert model.calls == [
        "Manager",
        "Architect",
        "Developer",
        "Reviewer",
        "Developer",
        "Reviewer",
        "Tester",
    ]
    assert run.checks[-1]["passed"] is None
    assert "42" in run.files["main.py"]


def test_repeated_rejection_stops_at_revision_limit():
    model = Model(always_fail=True)
    run = Run("Answer", "Return a number", None)
    asyncio.run(execute(run, model))
    assert run.status == "failed"
    assert model.calls.count("Developer") == 2
    assert "Tester" not in model.calls


@pytest.mark.parametrize("source", ["def x(", "return 2", "from external_lib import entry"])
def test_inspection_rejects_bad_modules(source):
    assert inspect_source(source)


def test_validate_test_layout():
    assert inspect_source("import main", tests=True)


@pytest.mark.parametrize(
    "source",
    [
        "import unittest, main\nclass Example:\n    def test_x(self): pass",
        "import unittest, main\nclass Example(unittest.TestCase):\n    async def test_x(self): pass",
        "import unittest, main\nclass Example(unittest.TestCase):\n    def helper(self): pass",
        "import unittest\nfrom . import main\nclass T(unittest.TestCase):\n    def test_x(self): pass",
    ],
)
def test_rejects_non_runnable_unit_test_layouts(source):
    assert inspect_source(source, tests=True)


@pytest.mark.parametrize(
    "source",
    [
        "import unittest as ut, main\nclass Checks(ut.TestCase):\n    def test_x(self): pass",
        "from unittest import TestCase as Case\nfrom main import x\nclass C(Case):\n    def test_x(self): pass",
        "import unittest, main\nclass C(unittest.IsolatedAsyncioTestCase):\n    async def test_x(self): pass",
        "import unittest, main\nclass Base(unittest.TestCase): pass\nclass C(Base):\n    def test_x(self): pass",
    ],
)
def test_accepts_unittest_aliases_async_and_derived_cases(source):
    assert inspect_source(source, tests=True) == []


@pytest.mark.parametrize("ok", [True, False])
def test_provider_contract(monkeypatch, ok):
    original = httpx.AsyncClient

    def respond(request):
        assert request.url.path == "/v1/chat/completions"
        assert json.loads(request.content)["model"] == "local"
        content = '{"criteria":["example"]}' if ok else "not JSON"
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw)
    )
    provider = Provider()
    provider.model = "local"
    provider.base = "http://localhost:11434/v1"
    result = provider.ask("Manager", "Define tasks", {"brief": "hello"}, Plan)
    if ok:
        assert asyncio.run(result).criteria == ["example"]
    else:
        with pytest.raises(RunError, match="invalid JSON"):
            asyncio.run(result)
