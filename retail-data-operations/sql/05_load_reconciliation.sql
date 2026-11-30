-- Row counts and values per table after loading, compared by the load script
-- with the files it loaded.

SELECT 'sales' AS table_name, COUNT(*) AS rows_loaded, ROUND(SUM(line_value), 2) AS value_gbp FROM sales
UNION ALL
SELECT 'returns', COUNT(*), ROUND(SUM(line_value), 2) FROM returns
UNION ALL
SELECT 'exceptions', COUNT(*), ROUND(SUM(line_value), 2) FROM exceptions;
