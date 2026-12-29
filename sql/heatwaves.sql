-- Gaps and islands: 3 or more days in a row with max temperature >= 30
WITH hot AS (
  SELECT city, date, temp_max,
    julianday(date) - ROW_NUMBER() OVER (PARTITION BY city ORDER BY date) AS grp
  FROM weather_daily WHERE temp_max >= 30)
SELECT city, MIN(date) AS start, MAX(date) AS end, COUNT(*) AS days, MAX(temp_max) AS peak_c
FROM hot GROUP BY city, grp HAVING COUNT(*) >= 3 ORDER BY start;
