"""Step 3: build the clean sales, returns and exceptions tables and reconcile them to the raw extract."""

import pandas as pd

import config

WARNING_COLUMNS = [f"{w['code']}_{w['name']}" for w in config.WARNINGS]
LABELS = {d["name"]: d["label"] for d in config.DISPOSITIONS}
OWNERS = {d["name"]: d["owner"] for d in config.DISPOSITIONS}
ACTIONS = {d["name"]: d["action"] for d in config.DISPOSITIONS}


def standardise(lines, master):
    out = lines.copy()
    out["stock_code"] = out["StockCode"].str.upper()
    out["description"] = out["StockCode"].map(master).fillna(out["Description"]).str.split().str.join(" ")
    out["invoice_week"] = out["InvoiceDate"].dt.to_period("W-SUN").dt.start_time.dt.date
    out["warning_codes"] = (out[WARNING_COLUMNS]
                            .apply(lambda r: ";".join(c.split("_")[0] for c in WARNING_COLUMNS if r[c]), axis=1))
    return out.rename(columns={"Invoice": "invoice", "Quantity": "quantity", "InvoiceDate": "invoice_date",
                               "Price": "unit_price", "CustomerID": "customer_id", "Country": "country"})[
        ["source_row", "invoice", "invoice_date", "invoice_week", "stock_code", "description", "quantity",
         "unit_price", "line_value", "customer_id", "country", "warning_codes"]]


def invoice_integrity(sales):
    per_invoice = sales.groupby("invoice").agg(
        customers=("customer_id", lambda s: s.nunique(dropna=False)),
        countries=("country", "nunique"), timestamps=("invoice_date", "nunique"),
        first=("invoice_date", "min"), last=("invoice_date", "max"))
    span = (per_invoice["last"] - per_invoice["first"]).dt.total_seconds() / 60
    checks = [
        ("Sales invoices with more than one customer", int((per_invoice["customers"] > 1).sum()), ""),
        ("Sales invoices with more than one country", int((per_invoice["countries"] > 1).sum()), ""),
        ("Sales invoices whose lines carry more than one timestamp", int((per_invoice["timestamps"] > 1).sum()),
         f"{int((span == 1).sum())} span exactly one minute (lines keyed across a minute boundary); "
         f"{int((span > 1).sum())} span longer, the longest {span.max():.0f} minutes"),
    ]
    out = pd.DataFrame([{"check": name, "invoices_checked": len(per_invoice), "invoices_failing": n,
                         "status": "PASS" if n == 0 else "WARN", "note": note} for name, n, note in checks])
    return out


def check(name, expected, actual, tolerance=0.0):
    diff = actual - expected
    return {"check": name, "expected": expected, "actual": actual, "difference": diff,
            "status": "PASS" if abs(diff) <= tolerance else "FAIL"}


def main():
    df = pd.read_parquet(config.CLASSIFIED)
    fixes = pd.read_csv(config.OUTPUTS_DIR / "02_product_master_fixes.csv", dtype={"StockCode": str})
    master = fixes.set_index("StockCode")["proposed_master_description"]

    sales = standardise(df[df["disposition"] == "VALID_SALE"], master)
    returns = standardise(df[df["disposition"] == "RETURN"], master)
    exceptions = df[~df["disposition"].isin(["VALID_SALE", "RETURN"])].assign(
        reason_code=lambda x: x["disposition"].map({d["name"]: d["code"] for d in config.DISPOSITIONS}),
        reason=lambda x: x["disposition"].map(LABELS),
        route_to=lambda x: x["disposition"].map(OWNERS),
        action=lambda x: x["disposition"].map(ACTIONS),
    )[["source_row", "reason_code", "reason", "route_to", "action", "Invoice", "StockCode", "Description",
       "Quantity", "InvoiceDate", "Price", "line_value", "CustomerID", "Country"]]

    raw_rows, raw_value = len(df), round(df["line_value"].sum(), 2)
    integrity = invoice_integrity(sales)
    checks = [
        check("Rows: raw = sales + returns + exceptions", raw_rows, len(sales) + len(returns) + len(exceptions)),
        check("Value (GBP): raw = sales + returns + exceptions", raw_value,
              round(sales["line_value"].sum() + returns["line_value"].sum() + exceptions["line_value"].sum(), 2),
              tolerance=0.01),
        check("Every raw source_row appears exactly once", raw_rows,
              pd.concat([sales["source_row"], returns["source_row"], exceptions["source_row"]]).nunique()),
        check("Sales lines with quantity or price <= 0", 0,
              int(((sales["quantity"] <= 0) | (sales["unit_price"] <= 0)).sum())),
        check("Returns lines with quantity >= 0", 0, int((returns["quantity"] >= 0).sum())),
    ]
    recon = pd.DataFrame(checks)

    standardisation = pd.DataFrame([
        {"measure": "Distinct product codes in sales", "before": df.loc[df["disposition"] == "VALID_SALE", "StockCode"].nunique(),
         "after": sales["stock_code"].nunique()},
        {"measure": "Distinct product descriptions in sales",
         "before": df.loc[df["disposition"] == "VALID_SALE", "Description"].nunique(),
         "after": sales["description"].nunique()},
    ])

    sales.to_parquet(config.INTERIM_DIR / "03_sales.parquet", index=False)
    returns.to_parquet(config.INTERIM_DIR / "03_returns.parquet", index=False)
    exceptions.to_parquet(config.INTERIM_DIR / "03_exceptions.parquet", index=False)
    exceptions.to_csv(config.OUTPUTS_DIR / "03_exceptions_log.csv", index=False)
    recon.to_csv(config.OUTPUTS_DIR / "03_reconciliation.csv", index=False)
    integrity.to_csv(config.OUTPUTS_DIR / "03_invoice_integrity.csv", index=False)
    standardisation.to_csv(config.OUTPUTS_DIR / "03_standardisation.csv", index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_colwidth", 120)
    print(recon.to_string(index=False))
    print()
    print(integrity.to_string(index=False))
    print()
    print(standardisation.to_string(index=False))
    print(f"\nSales {len(sales):,} | returns {len(returns):,} | exceptions {len(exceptions):,}")
    if (recon["status"] != "PASS").any():
        raise SystemExit("Reconciliation failed: see outputs/03_reconciliation.csv")


if __name__ == "__main__":
    main()
