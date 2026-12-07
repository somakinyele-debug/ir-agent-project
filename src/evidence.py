"""Load the evidence workbook once, read-only."""
from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "evidence.xlsx"
SKIP_SHEETS = {"Start here", "Evidence notes"}  # instructions and blank template, not evidence

_cache = None


def load_evidence(path=DATA_FILE):
    """Return {sheet name: table}. Loads the file only the first time."""
    global _cache
    if _cache is None:
        sheets = pd.read_excel(path, sheet_name=None, engine="openpyxl")
        _cache = {name: df for name, df in sheets.items() if name not in SKIP_SHEETS}
    return _cache


def summary():
    """List each evidence sheet with its row count and column names."""
    return [
        {"sheet": name, "rows": len(df), "columns": list(df.columns)}
        for name, df in load_evidence().items()
    ]
