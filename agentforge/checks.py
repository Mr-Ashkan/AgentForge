"""Check model output as text. Only shipped, read-only examples run on the host."""

import ast
import asyncio
import subprocess
import sys

from .catalog import EXAMPLES, ROOT
from .provider import RunError


def _has_test_case(tree: ast.Module) -> bool:
    """Recognize common unittest imports and base classes without loading the file."""
    namespaces: set[str] = set()
    bases: dict[str, bool] = {}  # Class name -> runs coroutine methods
    classes = {"TestCase": False, "IsolatedAsyncioTestCase": True}
    for node in tree.body:
        if isinstance(node, ast.Import):
            namespaces.update(
                alias.asname or alias.name for alias in node.names if alias.name == "unittest"
            )
        elif isinstance(node, ast.ImportFrom) and node.module == "unittest" and not node.level:
            for alias in node.names:
                if alias.name in classes:
                    bases[alias.asname or alias.name] = classes[alias.name]
        elif isinstance(node, ast.ClassDef):
            kinds = []
            for base in node.bases:
                if isinstance(base, ast.Name) and base.id in bases:
                    kinds.append(bases[base.id])
                elif (
                    isinstance(base, ast.Attribute)
                    and isinstance(base.value, ast.Name)
                    and base.value.id in namespaces
                    and base.attr in classes
                ):
                    kinds.append(classes[base.attr])
            if not kinds:
                continue
            bases[node.name] = any(kinds)
            for method in node.body:
                supported = isinstance(method, ast.FunctionDef) or (
                    bases[node.name] and isinstance(method, ast.AsyncFunctionDef)
                )
                if supported and method.name.startswith("test_"):
                    return True
    return False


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
            if node.level:
                issues.append("Use absolute imports for this standalone project.")
                continue
            imports.add((node.module or "").split(".")[0])
    other = imports - sys.stdlib_module_names - ({"main"} if tests else set())
    if other:
        issues.append("Use standard library imports only: " + ", ".join(sorted(other))[:240])
    if tests and ("main" not in imports or not _has_test_case(tree)):
        issues.append("Import main and define a test_ method in a unittest.TestCase subclass.")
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
