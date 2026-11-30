"""Step 1: load the source file and check it against UCI's published figures.

Usage: python code/01_ingest.py path/to/onlineretail2.rda
"""

import sys
from pathlib import Path

import pandas as pd
import pyreadr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config


def load_source(path):
    frames = pyreadr.read_r(str(path))
    if len(frames) != 1:
        raise ValueError(f"Expected one table in {path}, found {list(frames)}")
    df = next(iter(frames.values()))
    df["Invoice"] = df["Invoice"].astype("string")
    df["StockCode"] = df["StockCode"].astype("string")
    df["Description"] = df["Description"].astype("string")
    df["Country"] = df["Country"].astype("string")
    df["CustomerID"] = df["CustomerID"].astype("Int64")
    return df


def ingest_checks(df):
    first, last = df["InvoiceDate"].min(), df["InvoiceDate"].max()
    return pd.DataFrame([
        {"check": "Row count", "expected": f"{config.EXPECTED_ROWS:,}",
         "actual": f"{len(df):,}", "passed": len(df) == config.EXPECTED_ROWS},
        {"check": "Columns", "expected": ", ".join(config.EXPECTED_COLUMNS),
         "actual": ", ".join(df.columns), "passed": list(df.columns) == config.EXPECTED_COLUMNS},
        {"check": "First invoice", "expected": config.EXPECTED_FIRST_INVOICE,
         "actual": str(first), "passed": str(first) == config.EXPECTED_FIRST_INVOICE},
        {"check": "Last invoice", "expected": config.EXPECTED_LAST_INVOICE,
         "actual": str(last), "passed": str(last) == config.EXPECTED_LAST_INVOICE},
        {"check": "No blank invoice, stock code, quantity, date, price or country", "expected": "0",
         "actual": str(int(df[["Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "Country"]]
                           .isna().sum().sum())),
         "passed": not df[["Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "Country"]]
                   .isna().any().any()},
        {"check": "Quantities are whole numbers", "expected": "0 fractional",
         "actual": f"{int((df['Quantity'] % 1 != 0).sum())} fractional",
         "passed": bool((df["Quantity"] % 1 == 0).all())},
    ])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    df = load_source(sys.argv[1])
    checks = ingest_checks(df)
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    checks.to_csv(config.OUTPUTS_DIR / "01_ingest_checks.csv", index=False)
    print(checks.to_string(index=False))
    if not checks["passed"].all():
        sys.exit("Ingestion stopped: the extract does not match the published figures.")

    df["Quantity"] = df["Quantity"].astype("int64")
    df.insert(0, "source_row", range(1, len(df) + 1))
    config.INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(config.RAW_EXTRACT, index=False)
    print(f"\nSaved {len(df):,} rows to {config.RAW_EXTRACT.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
