"""Step 4: load the clean tables into SQLite, check the load, and run the SQL reports."""

import sqlite3

import pandas as pd

import config

REPORTS = {
    "01_weekly_trading.sql": "04_weekly_trading.csv",
    "02_returns_by_product.sql": "04_returns_by_product.csv",
    "03_exceptions_queue.sql": "04_exceptions_queue.csv",
    "04_warnings_by_month.sql": "04_warnings_by_month.csv",
}


def to_db_frame(df):
    out = df.copy()
    for col in ("invoice_date", "InvoiceDate"):
        if col in out:
            out[col] = out[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    if "invoice_week" in out:
        out["invoice_week"] = out["invoice_week"].astype(str)
    out = out.rename(columns={"Invoice": "invoice", "StockCode": "stock_code", "Description": "description",
                              "Quantity": "quantity", "InvoiceDate": "invoice_date", "Price": "unit_price",
                              "CustomerID": "customer_id", "Country": "country"})
    return out.astype(object).where(out.notna(), None)


def main():
    tables = {name: pd.read_parquet(config.INTERIM_DIR / f"03_{name}.parquet")
              for name in ("sales", "returns", "exceptions")}
    rules = pd.DataFrame([{**{k: r[k] for k in ("code", "name", "label", "rule", "action", "owner")},
                           "kind": kind}
                          for kind, group in (("Disposition", config.DISPOSITIONS), ("Warning", config.WARNINGS))
                          for r in group])

    config.DB_PATH.unlink(missing_ok=True)
    with sqlite3.connect(config.DB_PATH) as con:
        con.executescript((config.SQL_DIR / "00_schema.sql").read_text())
        for name, df in tables.items():
            to_db_frame(df).to_sql(name, con, if_exists="append", index=False, chunksize=50_000)
        rules.to_sql("dq_rules", con, if_exists="append", index=False)

        loaded = pd.read_sql((config.SQL_DIR / "05_load_reconciliation.sql").read_text(), con)
        loaded["rows_in_file"] = loaded["table_name"].map({n: len(t) for n, t in tables.items()})
        loaded["value_in_file"] = loaded["table_name"].map({n: round(t["line_value"].sum(), 2)
                                                            for n, t in tables.items()})
        loaded["status"] = ((loaded["rows_loaded"] == loaded["rows_in_file"])
                            & ((loaded["value_gbp"] - loaded["value_in_file"]).abs() <= 0.01)
                            ).map({True: "PASS", False: "FAIL"})
        loaded.to_csv(config.OUTPUTS_DIR / "04_load_reconciliation.csv", index=False)
        print(loaded.to_string(index=False))
        if (loaded["status"] != "PASS").any():
            raise SystemExit("Load reconciliation failed.")

        for sql_file, out_file in REPORTS.items():
            result = pd.read_sql((config.SQL_DIR / sql_file).read_text(), con)
            result.to_csv(config.OUTPUTS_DIR / out_file, index=False)
            print(f"\n{sql_file}: {len(result):,} rows -> outputs/{out_file}")
            print(result.head(5).to_string(index=False))


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    main()
