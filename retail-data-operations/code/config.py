"""Shared paths, expected source figures and the data quality rules catalogue."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
OUTPUTS_DIR = ROOT / "outputs"
IMAGES_DIR = ROOT / "images"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "data" / "retail_ops.db"

RAW_EXTRACT = INTERIM_DIR / "01_raw_extract.parquet"
CLASSIFIED = INTERIM_DIR / "02_classified_lines.parquet"

# Published by UCI for Online Retail II; ingestion stops if the extract disagrees.
EXPECTED_ROWS = 1_067_371
EXPECTED_COLUMNS = ["Invoice", "StockCode", "Description", "Quantity",
                    "InvoiceDate", "Price", "CustomerID", "Country"]
EXPECTED_FIRST_INVOICE = "2009-12-01 07:45:00"
EXPECTED_LAST_INVOICE = "2011-12-09 12:50:00"

# Non-product stock codes, grouped by the team that would own them.
TEST_CODES = {"TEST001", "TEST002"}
FINANCE_CODES = {"B", "M", "m", "ADJUST", "ADJUST2", "BANK CHARGES", "AMAZONFEE", "CRUK"}
VOUCHER_CODE_PATTERN = r"^(gift_0001_\d+|GIFT)$"
FULFILMENT_CODES = {"POST", "DOT", "C2", "C3", "D", "S"}

STANDARD_CODE_PATTERN = r"^\d{5}[A-Z]{0,2}$"
LARGE_QUANTITY_THRESHOLD = 10_000
MIN_SENSIBLE_PRICE = 0.01

# Each line gets exactly one disposition, assigned in this priority order, so
# every raw row is accounted for once in the reconciliation.
DISPOSITIONS = [
    {"code": "D1", "name": "DUPLICATE_ROW", "label": "Exact duplicate row",
     "rule": "All eight fields identical to an earlier row",
     "action": "Remove; keep the first occurrence", "owner": "Data operations"},
    {"code": "D2", "name": "TEST_RECORD", "label": "Test record",
     "rule": "Stock code TEST001 or TEST002",
     "action": "Remove from all reporting", "owner": "Data operations"},
    {"code": "D3", "name": "FINANCE_ENTRY", "label": "Finance or manual entry",
     "rule": "Stock code B, M, ADJUST, BANK CHARGES, AMAZONFEE or CRUK",
     "action": "Route to finance; exclude from product sales", "owner": "Finance"},
    {"code": "D4", "name": "GIFT_VOUCHER", "label": "Gift voucher",
     "rule": "Stock code gift_0001_* or GIFT",
     "action": "Route to finance as a liability, not product sales", "owner": "Finance"},
    {"code": "D5", "name": "FULFILMENT_CHARGE", "label": "Postage, carriage, discount or samples",
     "rule": "Stock code POST, DOT, C2, C3, D or S",
     "action": "Report separately from product sales", "owner": "Fulfilment"},
    {"code": "D6", "name": "ZERO_PRICE_ADJUSTMENT", "label": "Zero-price stock adjustment",
     "rule": "Price is 0 (damaged, missing, found or undescribed lines)",
     "action": "Route to inventory for stock reconciliation", "owner": "Inventory"},
    {"code": "D7", "name": "RETURN", "label": "Cancellation or return",
     "rule": "Invoice number starts with C",
     "action": "Load to the returns table", "owner": "Customer service"},
    {"code": "D8", "name": "VALID_SALE", "label": "Valid product sale",
     "rule": "Passes every rule above",
     "action": "Load to the sales table", "owner": "Data operations"},
]

# Warnings never remove a row; they flag it for follow-up.
WARNINGS = [
    {"code": "W1", "name": "MISSING_CUSTOMER_ID", "label": "Missing customer ID",
     "rule": "CustomerID is blank", "action": "Keep for revenue; exclude from customer analysis",
     "owner": "Data operations"},
    {"code": "W2", "name": "UNSPECIFIED_COUNTRY", "label": "Unspecified country",
     "rule": "Country is 'Unspecified'", "action": "Look up from the customer record",
     "owner": "Data operations"},
    {"code": "W3", "name": "MULTIPLE_DESCRIPTIONS", "label": "Stock code has several descriptions",
     "rule": "The stock code appears with more than one description",
     "action": "Add to the product master fix list", "owner": "Product data"},
    {"code": "W4", "name": "NONSTANDARD_CODE", "label": "Non-standard product code format",
     "rule": "Code is not 5 digits plus up to 2 capital letters",
     "action": "Confirm with product data and standardise", "owner": "Product data"},
    {"code": "W5", "name": "LARGE_QUANTITY", "label": "Very large quantity",
     "rule": f"Absolute quantity of {LARGE_QUANTITY_THRESHOLD:,} or more",
     "action": "Confirm with sales before reporting", "owner": "Sales"},
    {"code": "W6", "name": "SUB_PENNY_PRICE", "label": "Price below 1p",
     "rule": "Unit price above 0 but below £0.01", "action": "Check the price list",
     "owner": "Product data"},
    {"code": "W7", "name": "UNMATCHED_RETURN", "label": "Return with no matching sale",
     "rule": "Customer has no earlier sale of this stock code in at least the returned quantity",
     "action": "Investigate; original sale may predate the extract", "owner": "Customer service"},
]
