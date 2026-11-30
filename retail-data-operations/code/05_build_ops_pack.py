"""Step 5: build the Excel operations pack and the case study charts."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import config

BLUE, AMBER, GREY = "#2F5D9E", "#BD831C", "#8A93A6"
INK, INK_SOFT, GRID = "#16294A", "#43506B", "#E7DFD0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "axes.labelcolor": INK_SOFT,
    "xtick.color": INK_SOFT, "ytick.color": INK_SOFT, "axes.spines.top": False, "axes.spines.right": False,
})


def read(name):
    return pd.read_csv(config.OUTPUTS_DIR / name)


def gbp(value):
    return f"{'−' if value < 0 else ''}£{abs(value):,.0f}"


def title(ax, text, sub=None):
    ax.set_title(text, loc="left", fontsize=13, fontweight="bold", color=INK, pad=24 if sub else 12)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10, color=INK_SOFT)


def chart_where_rows_went(disp):
    d = disp[~disp["name"].isin(["VALID_SALE", "TOTAL"])].sort_values("rows")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    bars = ax.barh(d["label"], d["rows"], color=BLUE, height=0.62, zorder=3)
    for bar, rows, value in zip(bars, d["rows"], d["value_gbp"]):
        ax.text(bar.get_width() + 400, bar.get_y() + bar.get_height() / 2,
                f"{rows:,} lines  ·  {gbp(value)}", va="center", fontsize=9.5, color=INK_SOFT)
    total = d["rows"].sum()
    raw = int(disp.loc[disp["name"] == "TOTAL", "rows"].iat[0])
    title(ax, f"{total / raw:.1%} of raw lines are not product sales",
          f"{total:,} of {raw:,} lines routed out of the sales table, with their net value")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.set_xlim(0, d["rows"].max() * 1.45)
    ax.grid(axis="x", color=GRID, zorder=0)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(config.IMAGES_DIR / "01_where_rows_went.png", dpi=150, facecolor="white")
    plt.close(fig)


def chart_value_bridge(disp):
    v = disp.set_index("name")["value_gbp"]
    steps = [
        ("Duplicate\nrows", -v["DUPLICATE_ROW"]),
        ("Finance and\nmanual entries", -v["FINANCE_ENTRY"]),
        ("Postage and\ndiscounts", -v["FULFILMENT_CHARGE"]),
        ("Test lines\nand vouchers", -(v["TEST_RECORD"] + v["GIFT_VOUCHER"] + v["ZERO_PRICE_ADJUSTMENT"])),
        ("Returns to\nown table", -v["RETURN"]),
    ]
    raw, sales = v["TOTAL"], v["VALID_SALE"]
    labels = ["Raw\nextract"] + [s[0] for s in steps] + ["Product\nsales"]
    fig, ax = plt.subplots(figsize=(9.5, 4.9))
    running = raw
    ax.bar(0, raw / 1e6, color=GREY, width=0.62, zorder=3)
    for i, (_, delta) in enumerate(steps, start=1):
        bottom = min(running, running + delta)
        ax.bar(i, abs(delta) / 1e6, bottom=bottom / 1e6, color=BLUE if delta > 0 else AMBER, width=0.62, zorder=3)
        sign = "+" if delta > 0 else "−"
        ax.text(i, (max(running, running + delta)) / 1e6 + 0.03, f"{sign}£{abs(delta) / 1e3:,.0f}k",
                ha="center", fontsize=9.5, color=INK_SOFT)
        running += delta
    assert abs(running - sales) < 0.01, "Value bridge does not close"
    ax.bar(len(labels) - 1, sales / 1e6, color=GREY, width=0.62, zorder=3)
    for i, total in ((0, raw), (len(labels) - 1, sales)):
        ax.text(i, total / 1e6 + 0.03, f"£{total / 1e6:,.2f}m", ha="center", fontsize=9.5, color=INK,
                fontweight="bold")
    ax.set_xticks(range(len(labels)), labels, fontsize=9)
    ax.set_ylim(18.5, 20.0)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"£{x:.1f}m"))
    ax.grid(axis="y", color=GRID, zorder=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (GREY, AMBER, BLUE)]
    ax.legend(handles, ["Total", "Lowers the total", "Raises the total"], frameon=False, ncol=3,
              loc="upper left", fontsize=9)
    title(ax, "From £19.29m of raw lines to £19.64m of product sales",
          "Value removed or added back by each rule. Axis starts at £18.5m so the steps are visible.")
    fig.tight_layout()
    fig.savefig(config.IMAGES_DIR / "02_value_bridge.png", dpi=150, facecolor="white")
    plt.close(fig)


def chart_missing_customer(monthly):
    m = monthly.copy()
    m["month"] = pd.to_datetime(m["month"])
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(m["month"], m["pct_missing_customer"], color=BLUE, linewidth=2, marker="o", markersize=5, zorder=3)
    overall = read("02_warning_summary.csv").set_index("code").loc["W1", "pct_flagged"]
    ax.axhline(overall, color=GREY, linestyle="--", linewidth=1.2, zorder=2)
    ax.text(pd.Timestamp("2010-07-01"), overall + 0.8, f"All months: {overall:.1f}%", ha="center",
            fontsize=9.5, color=INK_SOFT)
    hi = m.loc[m["pct_missing_customer"].idxmax()]
    lo = m.loc[m["pct_missing_customer"].idxmin()]
    for row, va, off in ((hi, "bottom", 1.2), (lo, "top", -1.2)):
        ax.text(row["month"], row["pct_missing_customer"] + off, f"{row['pct_missing_customer']:.1f}%",
                ha="center", va=va, fontsize=9.5, color=INK)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_ylim(0, m["pct_missing_customer"].max() * 1.2)
    ax.grid(axis="y", color=GRID, zorder=0)
    title(ax, "Sales lines with no customer ID, by month",
          "Revenue still counts; these lines cannot be used for customer analysis")
    fig.tight_layout()
    fig.savefig(config.IMAGES_DIR / "03_missing_customer_by_month.png", dpi=150, facecolor="white")
    plt.close(fig)


def chart_weekly_net_sales(weekly):
    w = weekly.copy()
    w["invoice_week"] = pd.to_datetime(w["invoice_week"])
    full, partial = w[w["week_status"] == "Full"], w[w["week_status"] == "Partial"]
    all_weeks = pd.date_range(full["invoice_week"].min(), full["invoice_week"].max(), freq="W-MON")
    line = full.set_index("invoice_week")["net_sales_gbp"].reindex(all_weeks)
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(line.index, line / 1e3, color=BLUE, linewidth=2, zorder=3,
            label="Full week (gaps are the two Christmas weeks with no sales)")
    ax.scatter(partial["invoice_week"], partial["net_sales_gbp"] / 1e3, color=GREY, s=40, zorder=4,
               label="Partial week (start and end of extract)")
    peak = full.loc[full["net_sales_gbp"].idxmax()]
    ax.annotate(f"Peak: w/c {peak['invoice_week']:%d %b %Y}\n£{peak['net_sales_gbp'] / 1e3:,.0f}k",
                (peak["invoice_week"], peak["net_sales_gbp"] / 1e3), xytext=(-110, -6),
                textcoords="offset points", fontsize=9.5, color=INK,
                arrowprops={"arrowstyle": "-", "color": GREY})
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"£{x:,.0f}k"))
    ax.set_ylim(0, w["net_sales_gbp"].max() / 1e3 * 1.15)
    ax.grid(axis="y", color=GRID, zorder=0)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    title(ax, "Weekly net product sales (sales less returns)", "From the recurring SQL weekly trading report")
    fig.tight_layout()
    fig.savefig(config.IMAGES_DIR / "04_weekly_net_sales.png", dpi=150, facecolor="white")
    plt.close(fig)


def rules_sheet(disp, warn):
    d = disp[disp["name"] != "TOTAL"].assign(kind="Disposition", lines=lambda x: x["rows"],
                                             pct=lambda x: x["pct_rows"] / 100, lines_checked=len_raw(disp))
    w = warn.assign(kind="Warning", lines=lambda x: x["rows_flagged"], pct=lambda x: x["pct_flagged"] / 100,
                    lines_checked=lambda x: x["rows_checked"])
    cols = ["code", "kind", "label", "rule", "action", "owner", "lines", "lines_checked", "pct", "value_gbp"]
    out = pd.concat([d[cols], w[cols]])
    return out.rename(columns={"pct": "pct_of_lines_checked", "value_gbp": "net_value_gbp"})


def len_raw(disp):
    return int(disp.loc[disp["name"] == "TOTAL", "rows"].iat[0])


def summary_sheet(disp, warn, recon, integrity, load, fixes, case_dupes, weekly):
    v = disp.set_index("name")
    full = weekly[weekly["week_status"] == "Full"]
    return pd.DataFrame([
        ("Source", "UCI Online Retail II (via the CRAN package onlineretail2)"),
        ("Period covered", "01/12/2009 to 09/12/2011"),
        ("Raw lines checked", f"{len_raw(disp):,}"),
        ("Valid product sales lines", f"{int(v.loc['VALID_SALE', 'rows']):,}"),
        ("Return lines", f"{int(v.loc['RETURN', 'rows']):,}"),
        ("Exception lines routed to owners", f"{int(disp[disp['code'].isin(['D1','D2','D3','D4','D5','D6'])]['rows'].sum()):,}"),
        ("Product sales value", f"£{v.loc['VALID_SALE', 'value_gbp']:,.2f}"),
        ("Returns value", f"£{-v.loc['RETURN', 'value_gbp']:,.2f}"),
        ("Reconciliation checks passed", f"{(recon['status'] == 'PASS').sum()} of {len(recon)}"),
        ("Database load checks passed", f"{(load['status'] == 'PASS').sum()} of {len(load)}"),
        ("Invoice integrity checks", f"{(integrity['status'] == 'PASS').sum()} PASS, "
                                     f"{(integrity['status'] == 'WARN').sum()} WARN"),
        ("Stock codes on the description fix list", f"{len(fixes):,}"),
        ("Products split across upper and lower case codes", f"{len(case_dupes):,}"),
        ("Sales lines with no customer ID", f"{warn.set_index('code').loc['W1', 'pct_flagged']:.1f}%"),
        ("Full trading weeks reported", f"{len(full)}"),
    ], columns=["measure", "value"])


def style_workbook(writer, money_cols, pct_cols):
    header_fill = PatternFill("solid", fgColor="16294A")
    for ws in writer.book.worksheets:
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        headers = [c.value for c in ws[1]]
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for idx, name in enumerate(headers, start=1):
            letter = get_column_letter(idx)
            width = max([len(str(name))] + [len(str(c.value)) for c in ws[letter][1:200] if c.value is not None])
            ws.column_dimensions[letter].width = min(max(width + 2, 10), 60)
            fmt = "£#,##0.00" if name in money_cols else "0.0%" if name in pct_cols else None
            if fmt:
                for cell in ws[letter][1:]:
                    cell.number_format = fmt
        ws.row_dimensions[1].height = 30


def build_excel(disp, warn, recon, integrity, load, fixes, case_dupes, weekly, returns, queue):
    exceptions = pd.read_csv(config.OUTPUTS_DIR / "03_exceptions_log.csv", dtype={"StockCode": str})
    sample = exceptions.groupby("reason_code", group_keys=False).head(200)
    weekly_x = weekly.assign(returns_pct_of_sales=weekly["returns_pct_of_sales"] / 100,
                             pct_lines_missing_customer=weekly["pct_lines_missing_customer"] / 100)
    returns_x = returns.assign(units_returned_pct=returns["units_returned_pct"] / 100)
    sheets = {
        "Summary": summary_sheet(disp, warn, recon, integrity, load, fixes, case_dupes, weekly),
        "Rules": rules_sheet(disp, warn),
        "Reconciliation": pd.concat([recon.assign(stage="Raw to clean tables"),
                                     load.rename(columns={"table_name": "check"}).assign(stage="Clean tables to database")],
                                    ignore_index=True),
        "Invoice integrity": integrity,
        "Exceptions queue": queue,
        "Exceptions sample": sample,
        "Weekly trading": weekly_x,
        "Returns by product": returns_x,
        "Description fixes": fixes,
        "Case-split codes": case_dupes,
    }
    money = {"value_gbp", "net_value_gbp", "absolute_value_gbp", "gross_sales_gbp", "returns_gbp", "net_sales_gbp",
             "avg_order_value_gbp", "sales_gbp", "line_value", "Price", "value_in_file"}
    pct = {"pct_of_lines_checked", "returns_pct_of_sales", "pct_lines_missing_customer", "units_returned_pct"}
    path = config.OUTPUTS_DIR / "retail_data_ops_pack.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name, index=False)
        style_workbook(writer, money, pct)
    return path


def main():
    config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    disp, warn = read("02_disposition_summary.csv"), read("02_warning_summary.csv")
    recon, integrity, load = read("03_reconciliation.csv"), read("03_invoice_integrity.csv"), read("04_load_reconciliation.csv")
    fixes = pd.read_csv(config.OUTPUTS_DIR / "02_product_master_fixes.csv", dtype={"StockCode": str})
    case_dupes = read("02_case_duplicate_codes.csv")
    weekly, monthly = read("04_weekly_trading.csv"), read("04_warnings_by_month.csv")
    returns, queue = read("04_returns_by_product.csv"), read("04_exceptions_queue.csv")

    chart_where_rows_went(disp)
    chart_value_bridge(disp)
    chart_missing_customer(monthly)
    chart_weekly_net_sales(weekly)
    path = build_excel(disp, warn, recon, integrity, load, fixes, case_dupes, weekly, returns, queue)
    print(f"Saved 4 charts to images/ and {path.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
