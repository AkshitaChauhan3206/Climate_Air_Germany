from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "climate.db"          # small file, pushed to GitHub
HOURLY_DB = RAW / "hourly.db"              # large file, stays on your laptop
YEARS = range(2015, 2026)
AIR_START = "2022-08-01"

# city: (state, latitude, longitude)
CITIES = {
    "Berlin": ("Berlin", 52.52, 13.41), "Hamburg": ("Hamburg", 53.55, 9.99),
    "Munich": ("Bavaria", 48.14, 11.58), "Düsseldorf": ("North Rhine-Westphalia", 51.23, 6.78),
    "Stuttgart": ("Baden-Württemberg", 48.78, 9.18), "Dresden": ("Saxony", 51.05, 13.74),
    "Hannover": ("Lower Saxony", 52.37, 9.73), "Mainz": ("Rhineland-Palatinate", 50.00, 8.27),
    "Wiesbaden": ("Hesse", 50.08, 8.24), "Saarbrücken": ("Saarland", 49.24, 6.99),
    "Kiel": ("Schleswig-Holstein", 54.32, 10.14), "Schwerin": ("Mecklenburg-Vorpommern", 53.63, 11.41),
    "Potsdam": ("Brandenburg", 52.39, 13.06), "Magdeburg": ("Saxony-Anhalt", 52.13, 11.63),
    "Erfurt": ("Thuringia", 50.98, 11.03), "Bremen": ("Bremen", 53.08, 8.80),
}
