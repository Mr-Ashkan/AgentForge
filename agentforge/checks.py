"""Check model output as text. Only shipped, read-only examples run on the host."""

import ast
import asyncio
import subprocess
import sys

from .catalog import EXAMPLES, ROOT
from .provider import RunError


def inspect_source(source: str, *, tests: bool = False) -> list[str]:
    try:
        tree = ast.parse(source)
        compile(tree, "<project>", "exec")
    except (ValueError, SyntaxError, RecursionError, OverflowError) as error:
        return [f"Invalid Python at line {getattr(error, 'lineno', '?')}"]
    issues = []
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add((node.module or "").split(".")[0])
    other = imports - sys.stdlib_module_names - ({"main"} if tests else set())
    if other:
        issues.append("Use standard library imports only: " + ", ".join(sorted(other))[:240])
    if tests:
        has_cases = any(
            isinstance(child, ast.FunctionDef) and child.name.startswith("test_")
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            for child in node.body
        )
        if not has_cases or not {"unittest", "main"} <= imports:
            issues.append("Expected unittest methods and imports for main and unittest.")
    return issues


async def run_example(key: str) -> tuple[bool, str]:
    if key not in EXAMPLES:
        raise RunError("Unknown demo.")
    result = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-I", "-B", "-m", "unittest", "discover", "-v"],
        cwd=ROOT / key,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
    )
    log = (result.stdout + result.stderr).strip()
    return result.returncode == 0 and "Ran 0 tests" not in log, log
