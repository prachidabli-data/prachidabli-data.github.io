-- Reporting database for the cleaned Online Retail II extract.

DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS returns;
DROP TABLE IF EXISTS exceptions;
DROP TABLE IF EXISTS dq_rules;

CREATE TABLE sales (
    source_row     INTEGER PRIMARY KEY,
    invoice        TEXT    NOT NULL,
    invoice_date   TEXT    NOT NULL,
    invoice_week   TEXT    NOT NULL,
    stock_code     TEXT    NOT NULL,
    description    TEXT,
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    unit_price     REAL    NOT NULL CHECK (unit_price > 0),
    line_value     REAL    NOT NULL,
    customer_id    INTEGER,
    country        TEXT    NOT NULL,
    warning_codes  TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE returns (
    source_row     INTEGER PRIMARY KEY,
    invoice        TEXT    NOT NULL CHECK (invoice LIKE 'C%'),
    invoice_date   TEXT    NOT NULL,
    invoice_week   TEXT    NOT NULL,
    stock_code     TEXT    NOT NULL,
    description    TEXT,
    quantity       INTEGER NOT NULL CHECK (quantity < 0),
    unit_price     REAL    NOT NULL,
    line_value     REAL    NOT NULL,
    customer_id    INTEGER,
    country        TEXT    NOT NULL,
    warning_codes  TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE exceptions (
    source_row     INTEGER PRIMARY KEY,
    reason_code    TEXT    NOT NULL,
    reason         TEXT    NOT NULL,
    route_to       TEXT    NOT NULL,
    action         TEXT    NOT NULL,
    invoice        TEXT    NOT NULL,
    stock_code     TEXT    NOT NULL,
    description    TEXT,
    quantity       INTEGER NOT NULL,
    invoice_date   TEXT    NOT NULL,
    unit_price     REAL    NOT NULL,
    line_value     REAL    NOT NULL,
    customer_id    INTEGER,
    country        TEXT    NOT NULL
);

CREATE TABLE dq_rules (
    code     TEXT PRIMARY KEY,
    kind     TEXT NOT NULL CHECK (kind IN ('Disposition', 'Warning')),
    name     TEXT NOT NULL,
    label    TEXT NOT NULL,
    rule     TEXT NOT NULL,
    action   TEXT NOT NULL,
    owner    TEXT NOT NULL
);

CREATE INDEX idx_sales_week ON sales (invoice_week);
CREATE INDEX idx_sales_stock ON sales (stock_code);
CREATE INDEX idx_returns_stock ON returns (stock_code);
CREATE INDEX idx_exceptions_reason ON exceptions (reason_code);
