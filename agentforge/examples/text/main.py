"""Count words, lines and frequent terms from a UTF-8 text file."""

import argparse
import re
from collections import Counter
from pathlib import Path


def analyze(text: str, limit: int = 5) -> dict:
    if limit < 1:
        raise ValueError("Limit must be positive")
    words = re.findall(r"[^\W_]+", text.casefold())
    return {
        "lines": len(text.splitlines()),
        "words": len(words),
        "top": Counter(words).most_common(limit),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        result = analyze(args.file.read_text(encoding="utf-8"), args.limit)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{result['lines']} lines, {result['words']} words")
    for term, count in result["top"]:
        print(f"{term}: {count}")
