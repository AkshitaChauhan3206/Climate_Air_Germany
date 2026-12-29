import json
import sqlite3
from config import CITIES, RAW, DB, HOURLY_DB, ROOT

def connect():
    RAW.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("ATTACH DATABASE ? AS raw", (str(HOURLY_DB),))
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    return con

# Upsert raw files into tables, so running twice adds no duplicates
def load(con):
    for path in sorted(RAW.glob("*.json"), key=lambda p: p.stat().st_mtime):
        source, city, _ = path.stem.split("_")
        data = json.loads(path.read_text())
        state, lat, lon = CITIES[city]
        con.execute("INSERT OR REPLACE INTO dim_city VALUES (?,?,?,?,?)",
                    (city, state, lat, lon, data.get("elevation")))
        if source == "weather":
            d = data["daily"]
            sun = [None if s is None else round(s / 3600, 2) for s in d["sunshine_duration"]]
            rows = zip(d["time"], d["temperature_2m_max"], d["temperature_2m_min"],
                       d["temperature_2m_mean"], d["precipitation_sum"], d["wind_speed_10m_max"], sun)
            con.executemany("INSERT OR REPLACE INTO weather_daily VALUES (?,?,?,?,?,?,?,?)",
                            [(city, *r) for r in rows])
        else:
            h = data["hourly"]
            rows = zip(h["time"], h["pm10"], h["pm2_5"], h["nitrogen_dioxide"], h["ozone"])
            con.executemany("INSERT OR REPLACE INTO raw.air_hourly VALUES (?,?,?,?,?,?)",
                            [(city, *r) for r in rows])
    con.execute((ROOT / "sql" / "air_daily.sql").read_text())
