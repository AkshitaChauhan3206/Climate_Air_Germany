import json
import time
from datetime import date, timedelta
import requests
from config import CITIES, RAW, YEARS, AIR_START

URLS = {"weather": "https://archive-api.open-meteo.com/v1/archive",
        "air": "https://air-quality-api.open-meteo.com/v1/air-quality"}
FIELDS = {"weather": ("daily", "temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
                      "precipitation_sum,wind_speed_10m_max,sunshine_duration"),
          "air": ("hourly", "pm10,pm2_5,nitrogen_dioxide,ozone")}

# List every request before sending any (request budget)
def plan_requests(mode):
    plan = []
    for city in CITIES:
        for source in URLS:
            if mode == "incremental":
                end = date.today() - timedelta(days=1)
                plan.append((city, source, str(end - timedelta(days=9)), str(end), "latest"))
                continue
            for year in YEARS:
                start = f"{year}-01-01"
                if source == "air":
                    if year < int(AIR_START[:4]):
                        continue
                    start = max(start, AIR_START)
                plan.append((city, source, start, f"{year}-12-31", str(year)))
    return plan

# Retry with a longer wait each time, also for HTTP 429
def get_json(url, params):
    for attempt in range(5):
        try:
            response = requests.get(url, params=params, timeout=60)
            response.raise_for_status()
            time.sleep(1)
            return response.json()
        except requests.exceptions.RequestException as error:
            print(f"Retry {attempt + 1}: {error}")
            time.sleep(10 * 2 ** attempt)
    raise RuntimeError("API failed. Wait some time and run again; saved files are skipped.")

# Save each response as a raw file; existing files are not downloaded again
def extract(mode):
    RAW.mkdir(parents=True, exist_ok=True)
    plan = plan_requests(mode)
    print(f"Planned requests: {len(plan)}")
    for city, source, start, end, label in plan:
        target = RAW / f"{source}_{city}_{label}.json"
        if target.exists() and mode == "full":
            continue
        _, lat, lon = CITIES[city]
        key, fields = FIELDS[source]
        data = get_json(URLS[source], {"latitude": lat, "longitude": lon, "start_date": start,
                                       "end_date": end, key: fields, "timezone": "UTC"})
        target.write_text(json.dumps(data))
        print("Saved", target.name)
    return len(plan)
