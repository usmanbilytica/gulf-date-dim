-- Example questions a Gulf BI team asks every year, answered with dim_date.
-- Assumes a fact table sales(sale_date DATE, amount NUMERIC).

-- 1. Working days per month in Saudi Arabia (for targets and SLAs)
SELECT year, month, month_name_en, SUM(CASE WHEN is_working_day THEN 1 ELSE 0 END) AS working_days
FROM dim_date
WHERE year = 2026
GROUP BY year, month, month_name_en
ORDER BY month;

-- 2. Ramadan compared with the same number of days before it, by Hijri year.
--    Comparing Gregorian months misleads because Ramadan moves about 11 days earlier each year.
SELECT d.hijri_year,
       SUM(CASE WHEN d.is_ramadan THEN s.amount END) AS ramadan_sales,
       SUM(CASE WHEN d.hijri_month = 8 THEN s.amount END) AS shaban_sales
FROM sales s
JOIN dim_date d ON d.date = s.sale_date
GROUP BY d.hijri_year
ORDER BY d.hijri_year;

-- 3. Daily pattern inside Ramadan: does the last ten nights spike?
SELECT d.ramadan_day, AVG(s.amount) AS avg_daily_sales
FROM sales s
JOIN dim_date d ON d.date = s.sale_date
WHERE d.is_ramadan
GROUP BY d.ramadan_day
ORDER BY d.ramadan_day;

-- 4. SLA due date: add 5 working days to a ticket opened on a given date
SELECT MIN(date) AS due_date
FROM (
    SELECT date, ROW_NUMBER() OVER (ORDER BY date) AS n
    FROM dim_date
    WHERE date > DATE '2026-03-17' AND is_working_day
) w
WHERE n = 5;
