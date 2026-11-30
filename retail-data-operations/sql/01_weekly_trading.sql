-- Weekly trading summary (weeks start on Monday). The first and last weeks of
-- the extract are partial and flagged so they are not compared like for like.

WITH bounds AS (
    SELECT MIN(invoice_week) AS first_week, MAX(invoice_week) AS last_week FROM sales
),
weekly_sales AS (
    SELECT invoice_week,
           COUNT(DISTINCT invoice)                                    AS orders,
           COUNT(*)                                                   AS sales_lines,
           SUM(quantity)                                              AS units_sold,
           ROUND(SUM(line_value), 2)                                  AS gross_sales_gbp,
           SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)       AS lines_missing_customer
    FROM sales
    GROUP BY invoice_week
),
weekly_returns AS (
    SELECT invoice_week,
           COUNT(*)                     AS return_lines,
           ROUND(-SUM(line_value), 2)   AS returns_gbp
    FROM returns
    GROUP BY invoice_week
)
SELECT s.invoice_week,
       CASE WHEN s.invoice_week IN (b.first_week, b.last_week) THEN 'Partial' ELSE 'Full' END AS week_status,
       s.orders,
       s.units_sold,
       s.gross_sales_gbp,
       COALESCE(r.returns_gbp, 0)                                            AS returns_gbp,
       ROUND(s.gross_sales_gbp - COALESCE(r.returns_gbp, 0), 2)              AS net_sales_gbp,
       ROUND(100.0 * COALESCE(r.returns_gbp, 0) / s.gross_sales_gbp, 2)      AS returns_pct_of_sales,
       ROUND(s.gross_sales_gbp / s.orders, 2)                                AS avg_order_value_gbp,
       ROUND(100.0 * s.lines_missing_customer / s.sales_lines, 2)            AS pct_lines_missing_customer
FROM weekly_sales s
CROSS JOIN bounds b
LEFT JOIN weekly_returns r ON r.invoice_week = s.invoice_week
ORDER BY s.invoice_week;
