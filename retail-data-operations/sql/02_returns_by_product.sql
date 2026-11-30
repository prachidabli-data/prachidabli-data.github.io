-- Products with the highest value returned, alongside what was sold, so a
-- high return rate is not hidden behind a high sales volume. Products need at
-- least 100 units sold to be ranked.

WITH sold AS (
    SELECT stock_code, MAX(description) AS description,
           SUM(quantity) AS units_sold, SUM(line_value) AS sales_gbp
    FROM sales
    GROUP BY stock_code
),
returned AS (
    SELECT stock_code, -SUM(quantity) AS units_returned, -SUM(line_value) AS returns_gbp,
           COUNT(DISTINCT invoice) AS return_invoices
    FROM returns
    GROUP BY stock_code
)
SELECT s.stock_code,
       s.description,
       s.units_sold,
       r.units_returned,
       r.return_invoices,
       ROUND(s.sales_gbp, 2)                                  AS sales_gbp,
       ROUND(r.returns_gbp, 2)                                AS returns_gbp,
       ROUND(100.0 * r.units_returned / s.units_sold, 1)      AS units_returned_pct
FROM sold s
JOIN returned r ON r.stock_code = s.stock_code
WHERE s.units_sold >= 100
ORDER BY r.returns_gbp DESC
LIMIT 25;
