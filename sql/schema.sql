CREATE TABLE IF NOT EXISTS dim_city(city TEXT PRIMARY KEY, state TEXT, latitude REAL, longitude REAL, elevation_m REAL);
CREATE TABLE IF NOT EXISTS weather_daily(city TEXT, date TEXT, temp_max REAL, temp_min REAL, temp_mean REAL,
  rain_mm REAL, wind_kmh REAL, sun_hours REAL, PRIMARY KEY(city, date));
CREATE TABLE IF NOT EXISTS air_daily(city TEXT, date TEXT, pm10 REAL, pm25 REAL, no2 REAL, o3_max8h REAL,
  hours INTEGER, PRIMARY KEY(city, date));
CREATE TABLE IF NOT EXISTS raw.air_hourly(city TEXT, ts TEXT, pm10 REAL, pm25 REAL, no2 REAL, o3 REAL,
  PRIMARY KEY(city, ts));
CREATE TABLE IF NOT EXISTS etl_run_log(started TEXT, finished TEXT, mode TEXT, status TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS dq_results(run_at TEXT, rule TEXT, severity TEXT, failed_rows INTEGER);
