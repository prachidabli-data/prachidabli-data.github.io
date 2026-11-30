-- Exceptions work queue: what was routed out of sales and returns, who owns
-- it, and how much value is involved.

SELECT e.reason_code,
       e.reason,
       e.route_to,
       e.action,
       COUNT(*)                                AS lines,
       COUNT(DISTINCT e.invoice)               AS invoices,
       ROUND(SUM(e.line_value), 2)             AS net_value_gbp,
       ROUND(SUM(ABS(e.line_value)), 2)        AS absolute_value_gbp,
       MIN(e.invoice_date)                     AS first_seen,
       MAX(e.invoice_date)                     AS last_seen
FROM exceptions e
GROUP BY e.reason_code, e.reason, e.route_to, e.action
ORDER BY e.reason_code;
