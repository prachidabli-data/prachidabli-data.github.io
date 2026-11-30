"""Step 2: give every line one disposition and any warnings, then summarise."""

import pandas as pd

import config


def assign_disposition(df):
    code = df["StockCode"]
    rules = [
        ("DUPLICATE_ROW", df.drop(columns="source_row").duplicated(keep="first")),
        ("TEST_RECORD", code.isin(config.TEST_CODES)),
        ("FINANCE_ENTRY", code.isin(config.FINANCE_CODES) | df["Invoice"].str.startswith("A")),
        ("GIFT_VOUCHER", code.str.fullmatch(config.VOUCHER_CODE_PATTERN)),
        ("FULFILMENT_CHARGE", code.isin(config.FULFILMENT_CODES)),
        ("ZERO_PRICE_ADJUSTMENT", df["Price"] == 0),
        ("RETURN", df["Invoice"].str.startswith("C")),
    ]
    disposition = pd.Series("VALID_SALE", index=df.index, dtype="string")
    unassigned = pd.Series(True, index=df.index)
    for name, mask in rules:
        hit = mask.fillna(False).astype(bool) & unassigned
        disposition[hit] = name
        unassigned &= ~hit
    return disposition


def unmatched_returns(df):
    sales = df[df["disposition"] == "VALID_SALE"]
    returns = df[(df["disposition"] == "RETURN") & df["CustomerID"].notna()]
    keys = ["CustomerID", "StockCode"]
    sales = (sales.sort_values("InvoiceDate")[keys + ["InvoiceDate", "Quantity"]]
             .assign(max_qty_so_far=lambda s: s.groupby(keys)["Quantity"].cummax()))
    matched = pd.merge_asof(
        returns.sort_values("InvoiceDate")[keys + ["InvoiceDate", "Quantity", "source_row"]],
        sales[keys + ["InvoiceDate", "max_qty_so_far"]],
        on="InvoiceDate", by=keys, direction="backward")
    unmatched_rows = matched.loc[~(matched["max_qty_so_far"] >= -matched["Quantity"]), "source_row"]
    return df["source_row"].isin(unmatched_rows)


def assign_warnings(df):
    product = df["disposition"].isin(["VALID_SALE", "RETURN"])
    descriptions = df[product].dropna(subset=["Description"]).groupby("StockCode")["Description"].nunique()
    multi = descriptions[descriptions > 1].index
    return pd.DataFrame({
        "W1_MISSING_CUSTOMER_ID": product & df["CustomerID"].isna(),
        "W2_UNSPECIFIED_COUNTRY": product & (df["Country"] == "Unspecified"),
        "W3_MULTIPLE_DESCRIPTIONS": product & df["StockCode"].isin(multi),
        "W4_NONSTANDARD_CODE": product & ~df["StockCode"].str.fullmatch(config.STANDARD_CODE_PATTERN),
        "W5_LARGE_QUANTITY": product & (df["Quantity"].abs() >= config.LARGE_QUANTITY_THRESHOLD),
        "W6_SUB_PENNY_PRICE": product & (df["Price"] > 0) & (df["Price"] < config.MIN_SENSIBLE_PRICE),
        "W7_UNMATCHED_RETURN": unmatched_returns(df),
    }).fillna(False).astype(bool)


def check_invariants(df):
    sales = df[df["disposition"] == "VALID_SALE"]
    returns = df[df["disposition"] == "RETURN"]
    problems = {
        "valid sales with quantity <= 0": int((sales["Quantity"] <= 0).sum()),
        "valid sales with price <= 0": int((sales["Price"] <= 0).sum()),
        "returns with quantity >= 0": int((returns["Quantity"] >= 0).sum()),
        "rows with negative price outside finance entries":
            int(((df["Price"] < 0) & (df["disposition"] != "FINANCE_ENTRY")).sum()),
    }
    failed = {k: v for k, v in problems.items() if v}
    if failed:
        raise AssertionError(f"Classification invariants failed: {failed}")


def disposition_summary(df):
    total_rows, total_value = len(df), df["line_value"].sum()
    grouped = df.groupby("disposition").agg(rows=("source_row", "size"), value=("line_value", "sum"))
    rows = []
    for d in config.DISPOSITIONS:
        rows_n = int(grouped.loc[d["name"], "rows"]) if d["name"] in grouped.index else 0
        value = float(grouped.loc[d["name"], "value"]) if d["name"] in grouped.index else 0.0
        rows.append({**d, "rows": rows_n, "pct_rows": rows_n / total_rows * 100, "value_gbp": value})
    out = pd.DataFrame(rows)
    out.loc[len(out)] = {"code": "", "name": "TOTAL", "label": "All raw rows", "rule": "", "action": "",
                         "owner": "", "rows": total_rows, "pct_rows": 100.0, "value_gbp": total_value}
    return out


def warning_summary(df, warnings):
    product = df["disposition"].isin(["VALID_SALE", "RETURN"])
    returns = df["disposition"] == "RETURN"
    rows = []
    for w in config.WARNINGS:
        col = warnings[f"{w['code']}_{w['name']}"]
        base = returns & df["CustomerID"].notna() if w["code"] == "W7" else product
        rows.append({**w, "rows_flagged": int(col.sum()), "rows_checked": int(base.sum()),
                     "pct_flagged": col.sum() / base.sum() * 100,
                     "value_gbp": float(df.loc[col, "line_value"].sum())})
    return pd.DataFrame(rows)


def monthly_quality(df, warnings):
    month = df["InvoiceDate"].dt.to_period("M").astype(str)
    out = pd.crosstab(month, df["disposition"])
    out = out.reindex(columns=[d["name"] for d in config.DISPOSITIONS], fill_value=0)
    out.insert(0, "total_rows", out.sum(axis=1))
    product = df["disposition"].isin(["VALID_SALE", "RETURN"])
    out["product_lines"] = product.groupby(month).sum()
    out["W1_missing_customer_id"] = warnings["W1_MISSING_CUSTOMER_ID"].groupby(month).sum()
    out["pct_rows_excluded"] = (1 - (out["VALID_SALE"] + out["RETURN"]) / out["total_rows"]) * 100
    out["pct_product_lines_missing_customer"] = out["W1_missing_customer_id"] / out["product_lines"] * 100
    return out.reset_index(names="month")


def product_master_fixes(df):
    product = df[df["disposition"].isin(["VALID_SALE", "RETURN"])].dropna(subset=["Description"])
    product = product.assign(normalised=product["Description"].str.upper().str.split().str.join(" "))
    rows = []
    for code, g in product.groupby("StockCode"):
        counts = g["Description"].value_counts()
        if len(counts) < 2:
            continue
        rows.append({
            "StockCode": code,
            "descriptions": len(counts),
            "distinct_after_normalising": g["normalised"].nunique(),
            "proposed_master_description": " ".join(counts.index[0].split()),
            "other_descriptions": " | ".join(counts.index[1:]),
            "lines_affected": int(len(g)),
            "lines_not_using_master": int(len(g) - counts.iloc[0]),
        })
    out = pd.DataFrame(rows)
    out["issue_type"] = out["distinct_after_normalising"].map(
        lambda n: "Formatting only (case or spacing)" if n == 1 else "Different wording")
    return out.sort_values("lines_not_using_master", ascending=False)


def case_duplicate_codes(df):
    product = df[df["disposition"].isin(["VALID_SALE", "RETURN"])]
    codes = product.groupby("StockCode").agg(
        lines=("source_row", "size"),
        description=("Description", lambda s: s.dropna().mode().iat[0] if s.notna().any() else ""))
    codes["upper_code"] = codes.index.str.upper()
    clashes = codes[codes.groupby("upper_code")["lines"].transform("size") > 1].reset_index()
    rows = []
    for upper, g in clashes.groupby("upper_code"):
        rows.append({
            "proposed_code": upper,
            "codes_in_use": " | ".join(sorted(g["StockCode"])),
            "description": g.loc[g["lines"].idxmax(), "description"],
            "lines_on_lowercase_code": int(g.loc[g["StockCode"] != upper, "lines"].sum()),
            "lines_total": int(g["lines"].sum()),
        })
    return pd.DataFrame(rows).sort_values("lines_on_lowercase_code", ascending=False)


def main():
    df = pd.read_parquet(config.RAW_EXTRACT)
    df["line_value"] = df["Quantity"] * df["Price"]
    df["disposition"] = assign_disposition(df)
    check_invariants(df)
    warnings = assign_warnings(df)
    df = pd.concat([df, warnings], axis=1)
    df.to_parquet(config.CLASSIFIED, index=False)

    disp = disposition_summary(df)
    warn = warning_summary(df, warnings)
    monthly = monthly_quality(df, warnings)
    fixes = product_master_fixes(df)
    case_dupes = case_duplicate_codes(df)
    exceptions = df[~df["disposition"].isin(["VALID_SALE", "RETURN"])]
    case_dupes.to_csv(config.OUTPUTS_DIR / "02_case_duplicate_codes.csv", index=False)

    disp.to_csv(config.OUTPUTS_DIR / "02_disposition_summary.csv", index=False)
    warn.to_csv(config.OUTPUTS_DIR / "02_warning_summary.csv", index=False)
    monthly.to_csv(config.OUTPUTS_DIR / "02_monthly_quality.csv", index=False)
    fixes.to_csv(config.OUTPUTS_DIR / "02_product_master_fixes.csv", index=False)

    pd.set_option("display.width", 200)
    print(disp[["code", "label", "rows", "pct_rows", "value_gbp"]].round(2).to_string(index=False))
    print()
    print(warn[["code", "label", "rows_flagged", "rows_checked", "pct_flagged"]].round(2).to_string(index=False))
    print(f"\nProduct master fix list: {len(fixes):,} stock codes, "
          f"{(fixes['issue_type'] == 'Formatting only (case or spacing)').sum():,} formatting only, "
          f"{fixes['lines_not_using_master'].sum():,} lines not using the proposed master description")
    print(f"Products split across upper and lower case codes: {len(case_dupes):,} "
          f"({case_dupes['lines_on_lowercase_code'].sum():,} lines on the lowercase code)")
    print(f"Exception lines routed out of sales and returns: {len(exceptions):,}")


if __name__ == "__main__":
    main()
