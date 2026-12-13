from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Example:
    title: str
    brief: str
    criteria: tuple[str, ...]
    design: str
    progress: str


EXAMPLES = {
    "expenses": Example(
        "Expense tracker CLI",
        "Build a command-line tool to log expenses by category and show monthly totals.",
        ("Log positive amounts", "Group by category", "Filter by month"),
        "Use argparse, an append-only JSON Lines ledger and decimal arithmetic.",
        "Implementing monthly totals",
    ),
    "text": Example(
        "Text insights CLI",
        "Count words and lines in a UTF-8 file and list its most frequent terms.",
        ("Read UTF-8", "Count words and lines", "Limit frequent terms"),
        "Read a file with pathlib, case-fold words and rank them using Counter.",
        "Ranking frequent terms",
    ),
}
ROLES = ("Manager", "Architect", "Developer", "Reviewer", "Tester")
ROOT = Path(__file__).parent / "examples"
FILES = ("main.py", "README.md", "test_main.py")


def sample(key: str, name: str) -> str:
    if key not in EXAMPLES or name not in FILES:
        raise ValueError("Unknown example")
    return (ROOT / key / name).read_text(encoding="utf-8")
