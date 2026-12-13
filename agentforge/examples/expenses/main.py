"""Keep a local expense ledger using only the standard library."""

import argparse
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


def add(path: Path, category: str, amount: str, day: str) -> None:
    try:
        value = Decimal(amount)
        if not value.is_finite() or value <= 0 or value != value.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Expected a positive amount with at most two decimal places") from None
    if not category.strip():
        raise ValueError("Category cannot be empty")
    entry = {
        "category": category.strip(),
        "amount": str(value),
        "day": date.fromisoformat(day).isoformat(),
    }
    with path.open("a", encoding="utf-8") as file:
        print(json.dumps(entry), file=file)


def totals(path: Path, month: str) -> dict[str, Decimal]:
    date.fromisoformat(f"{month}-01")
    result = {}
    if path.exists():
        with path.open(encoding="utf-8") as file:
            for line in file:
                record = json.loads(line)
                if record["day"][:7] == month:
                    key = record["category"]
                    result[key] = result.get(key, Decimal(0)) + Decimal(record["amount"])
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--file", type=Path, default=Path("expenses.jsonl"))
    commands = cli.add_subparsers(dest="action", required=True)
    append = commands.add_parser("add")
    append.add_argument("category")
    append.add_argument("amount")
    append.add_argument("--date", default=date.today().isoformat())
    commands.add_parser("report").add_argument("month", help="YYYY-MM")
    args = cli.parse_args()
    try:
        if args.action == "add":
            add(args.file, args.category, args.amount, args.date)
        else:
            report = totals(args.file, args.month)
            for name, amount in sorted(report.items()):
                print(f"{name}: {amount:.2f}")
            print(f"Total: {sum(report.values()):.2f}")
    except (OSError, ValueError) as error:
        cli.error(str(error))
