import argparse
from datetime import datetime, timezone
from extract import extract
from load import connect, load

W, A = "weather_daily", "air_daily"
# (rule, severity, SQL that counts failing rows)
RULES = [
    ("duplicate weather keys", "ERROR", f"SELECT COUNT(*)-COUNT(DISTINCT city||date) FROM {W}"),
    ("temperature order", "ERROR", f"SELECT COUNT(*) FROM {W} WHERE temp_min>temp_mean OR temp_mean>temp_max"),
    ("temperature range", "ERROR", f"SELECT COUNT(*) FROM {W} WHERE temp_min<-35 OR temp_max>45"),
    ("negative rain", "ERROR", f"SELECT COUNT(*) FROM {W} WHERE rain_mm<0"),
    ("wind range", "ERROR", f"SELECT COUNT(*) FROM {W} WHERE wind_kmh NOT BETWEEN 0 AND 200"),
    ("sunshine range", "WARN", f"SELECT COUNT(*) FROM {W} WHERE sun_hours NOT BETWEEN 0 AND 24"),
    ("negative pollutant", "ERROR", f"SELECT COUNT(*) FROM {A} WHERE pm10<0 OR pm25<0 OR no2<0 OR o3_max8h<0"),
    ("missing temperature", "WARN", f"SELECT COUNT(*) FROM {W} WHERE temp_mean IS NULL"),
    ("incomplete air day", "WARN", f"SELECT COUNT(*) FROM {A} WHERE hours<18"),
    ("all 16 cities per date", "ERROR", f"SELECT COUNT(*) FROM (SELECT date FROM {W} GROUP BY date HAVING COUNT(*)<16)"),
    ("future dates", "ERROR", f"SELECT COUNT(*) FROM {W} WHERE date>date('now')"),
    ("90% air hours per month", "WARN", f"SELECT COUNT(*) FROM (SELECT 1 FROM {A} GROUP BY city,substr(date,1,7) "
     "HAVING SUM(hours)<0.9*24*CAST(strftime('%d',MIN(date),'start of month','+1 month','-1 day') AS INT))"),
]

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

# Extract, load, check; any ERROR rule rolls back the load
def run(mode):
    started = now()
    con = None
    try:
        extract(mode)
        con = connect()
        load(con)
        results = [(started, n, s, con.execute(q).fetchone()[0]) for n, s, q in RULES]
        failed = [r[1] for r in results if r[2] == "ERROR" and r[3]]
        if failed:
            con.rollback()
        con.executemany("INSERT INTO dq_results VALUES (?,?,?,?)", results)
        status, error = ("FAILED", ", ".join(failed)) if failed else ("SUCCESS", "")
    except Exception as exc:
        con = con or connect()
        con.rollback()
        status, error = "FAILED", str(exc)
    con.execute("INSERT INTO etl_run_log VALUES (?,?,?,?,?)", (started, now(), mode, status, error))
    con.commit()
    con.close()
    print(status, error)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["full", "incremental"], default="full")
    run(parser.parse_args().mode)
