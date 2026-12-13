# Expense tracker CLI

Requires Python 3.11+. From the extracted folder:

```sh
python main.py add Travel 15.75 --date 2026-01-11
python main.py add Food 4.25 --date 2026-01-12
python main.py report 2026-01
python -m unittest -v
```

Data is appended to expenses.jsonl in your current folder. Pass --file PATH before a command to use another ledger.
