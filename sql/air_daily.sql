-- Daily means need at least 18 hours; ozone is the highest 8-hour rolling mean
INSERT OR REPLACE INTO air_daily
WITH rolled AS (
  SELECT *, AVG(o3) OVER (PARTITION BY city ORDER BY ts ROWS BETWEEN 7 PRECEDING AND CURRENT ROW) AS o3_8h
  FROM raw.air_hourly)
SELECT city, substr(ts,1,10),
  CASE WHEN COUNT(pm10)>=18 THEN ROUND(AVG(pm10),2) END,
  CASE WHEN COUNT(pm25)>=18 THEN ROUND(AVG(pm25),2) END,
  CASE WHEN COUNT(no2)>=18 THEN ROUND(AVG(no2),2) END,
  ROUND(MAX(o3_8h),2), COUNT(pm25)
FROM rolled GROUP BY city, substr(ts,1,10);
