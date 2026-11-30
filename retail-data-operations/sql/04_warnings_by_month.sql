-- Share of sales lines carrying each warning, by month, to show whether data
-- quality is improving at source.

SELECT SUBSTR(invoice_date, 1, 7)                                                              AS month,
       COUNT(*)                                                                                AS sales_lines,
       ROUND(100.0 * SUM(CASE WHEN warning_codes LIKE '%W1%' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_missing_customer,
       ROUND(100.0 * SUM(CASE WHEN warning_codes LIKE '%W3%' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_code_with_several_descriptions,
       ROUND(100.0 * SUM(CASE WHEN warning_codes LIKE '%W4%' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_nonstandard_code,
       SUM(CASE WHEN warning_codes LIKE '%W2%' THEN 1 ELSE 0 END)                              AS lines_unspecified_country,
       SUM(CASE WHEN warning_codes LIKE '%W5%' THEN 1 ELSE 0 END)                              AS lines_large_quantity
FROM sales
GROUP BY month
ORDER BY month;
