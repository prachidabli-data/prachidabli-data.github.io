# Retail Data Operations: Online Retail II

A data operations pipeline for 1,067,371 real transaction lines from a UK
online gift retailer (December 2009 to December 2011). It checks the raw
extract, applies a documented rules catalogue, routes every problem line to
the team that owns it, reconciles the clean tables back to source, loads a
constrained SQLite database, runs recurring SQL reports and writes an Excel
operations pack.

Case study: [retail-data-operations-case-study.html](../retail-data-operations-case-study.html)

## Data

**Online Retail II**, UCI Machine Learning Repository, donated by Dr Daqing
Chen. Chen, D., Sain, S.L. and Guo, K. (2012), *Data mining for the online
retail industry*, Journal of Database Marketing and Customer Strategy
Management, 19(3), 197-208.

The pipeline reads the copy published in the CRAN R package `onlineretail2`
(by Allan Quadros), which includes the data with the donor's permission for
non-commercial use. Step 1 checks that copy against UCI's published figures
(row count, columns, first and last invoice) and stops if they differ. The
raw data is not committed to this repository.

To get the source file:

```bash
git clone --depth 1 https://github.com/allanvc/onlineretail2 ../onlineretail2
# the file is ../onlineretail2/data/onlineretail2.rda
```

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run_pipeline.sh ../onlineretail2/data/onlineretail2.rda
```

The full run takes about 35 seconds. Rerunning from scratch reproduces every
file in `outputs/` byte for byte.

## Steps

| Step | Script | What it does | Stops the run if |
|---|---|---|---|
| 1 | `code/01_ingest.py` | Loads the source and checks it against UCI's figures | Any ingestion check fails |
| 2 | `code/02_quality_checks.py` | Gives every line one disposition (D1 to D8) and any warnings (W1 to W7); builds the product master fix lists | A classification invariant fails |
| 3 | `code/03_clean_and_reconcile.py` | Builds sales, returns and exceptions tables; reconciles rows and value to the raw extract; runs invoice integrity checks | Any reconciliation check fails |
| 4 | `code/04_load_and_report.py` | Loads SQLite using `sql/00_schema.sql`, checks the load, runs the SQL reports | Load counts or values differ |
| 5 | `code/05_build_ops_pack.py` | Writes the Excel pack and the charts | |

Reconciliation checks (completeness) stop the run. Integrity checks (for
example, invoices whose lines carry more than one timestamp) are reported as
PASS or WARN and do not.

## Rules catalogue

Defined once in `code/config.py` and used by every step, the Excel pack and
the database (`dq_rules` table).

**Dispositions**, assigned in this order so each line is counted once:

| Code | Disposition | Rule | Owner |
|---|---|---|---|
| D1 | Exact duplicate row | All eight fields identical to an earlier row | Data operations |
| D2 | Test record | Stock code TEST001 or TEST002 | Data operations |
| D3 | Finance or manual entry | Codes B, M, m, ADJUST, ADJUST2, BANK CHARGES, AMAZONFEE, CRUK, or invoice starting A | Finance |
| D4 | Gift voucher | Codes gift_0001_* and GIFT | Finance |
| D5 | Postage, carriage, discount or samples | Codes POST, DOT, C2, C3, D, S | Fulfilment |
| D6 | Zero-price stock adjustment | Price is 0 | Inventory |
| D7 | Cancellation or return | Invoice starts with C | Customer service |
| D8 | Valid product sale | Passes every rule above | Data operations |

**Warnings** flag lines without removing them: missing customer ID (W1),
unspecified country (W2), stock code with several descriptions (W3),
non-standard code format (W4), quantity of 10,000 or more (W5), price below
1p (W6) and a return with no earlier matching sale (W7).

## Outputs

| File | Contents |
|---|---|
| `outputs/retail_data_ops_pack.xlsx` | Excel pack: summary, rules, reconciliation, integrity, exceptions queue and sample, weekly trading, returns, master data fix lists |
| `outputs/03_exceptions_log.csv` | Every exception line with reason code, owner and action |
| `outputs/01_ingest_checks.csv` | Step 1 checks |
| `outputs/02_*.csv` | Disposition and warning summaries, monthly quality, product master fix lists |
| `outputs/03_reconciliation.csv`, `03_invoice_integrity.csv`, `03_standardisation.csv` | Step 3 checks |
| `outputs/04_*.csv` | SQL report results and the load reconciliation |
| `images/` | Charts used on the case study page |

The SQLite database (`data/retail_ops.db`, about 170 MB) and intermediate
files are rebuilt by the pipeline and not committed.

## Weekly runbook

1. Save the new extract and run `./run_pipeline.sh <file>`.
2. If the run stops, read the failing check in `outputs/` before changing
   anything. Do not loosen a rule to make a check pass.
3. Review WARN results in the **Invoice integrity** sheet and new warnings in
   **Rules**.
4. Send each owner their rows from the **Exceptions queue**: finance (D3, D4),
   fulfilment (D5), inventory (D6), customer service (D7 lines with W7).
5. Send the product data team the **Description fixes** and **Case-split
   codes** sheets.
6. Publish the **Weekly trading** sheet, noting any partial week.

## Build log

`BUILD_LOG.md` records the genuine problems found while building this
pipeline and how each was handled.
