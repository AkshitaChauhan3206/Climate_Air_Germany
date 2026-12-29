"""Builds the insights PDF from your own data, so every number is real."""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parents[1]
con = sqlite3.connect(ROOT / "data" / "climate.db")
w = pd.read_sql("SELECT * FROM weather_daily WHERE date < '2026'", con)
a = pd.read_sql("SELECT * FROM air_daily WHERE date < '2026'", con)
waves = pd.read_sql((ROOT / "sql" / "heatwaves.sql").read_text(), con)
waves = waves[waves.start < "2026"]
scores = pd.read_csv(ROOT / "outputs" / "model_scores.csv")

styles = getSampleStyleSheet()
story = []

def add(title, *lines):
    story.append(Paragraph(title, styles["Heading2"]))
    story.extend(Paragraph(line, styles["BodyText"]) for line in lines)
    story.append(Spacer(1, 8))

def table(df):
    rows = [list(df.columns)] + df.astype(str).values.tolist()
    story.append(Table(rows, style=TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6edf2"))])))

# Calculate the findings
w["year"] = w.date.str[:4].astype(int)
hot = w[w.temp_max >= 30]
top = w.loc[w.temp_max.idxmax()]
city_hot = hot.groupby("city").size().sort_values(ascending=False)
year_hot = hot.groupby("year").size()
means = w.groupby(["city", "year"]).temp_mean.mean()
trend = means.groupby("city").apply(lambda s: np.polyfit(s.index.get_level_values("year"), s.values, 1)[0] * 10)
pm = a.groupby("city").pm25.mean().sort_values(ascending=False)
both = w.merge(a, on=["city", "date"])
rain = both.pm10[both.rain_mm > 1].mean()
dry = both.pm10[both.rain_mm <= 1].mean()
wind = both.wind_kmh.corr(both.pm10)
hot_o3 = both.o3_max8h[both.temp_max >= 30].mean()
mild_o3 = both.o3_max8h[both.temp_max < 25].mean()

story.append(Paragraph("Climate and Air Quality in Germany: Insights Report", styles["Title"]))
add("1. How the project was made",
    "We took daily weather (2015 to 2025) and hourly air quality (from August 2022) from Open-Meteo.",
    "We saved the raw files, loaded them into a database, and made daily air values with SQL.",
    "We ran quality checks. Then we did analysis, a dashboard and a model.")
add("2. Heat",
    f"The hottest day was {top.temp_max:.1f} °C in {top.city} on {top.date}.",
    f"{city_hot.index[0]} had the most hot days ({city_hot.iloc[0]}).",
    f"{year_hot.idxmax()} was the year with the most hot days across all cities.",
    f"We found {len(waves)} city heatwaves. A heatwave means 3 or more days in a row at 30 °C or more.")
add("3. Warming trend",
    f"The fastest trend is in {trend.idxmax()} ({trend.max():.2f} °C per decade). The slowest is {trend.idxmin()} ({trend.min():.2f}).",
    "11 years is too short to prove climate change. One unusual year can change the result.")
add("4. Air quality",
    f"Average PM2.5 is highest in {pm.index[0]} ({pm.iloc[0]:.1f}) and lowest in {pm.index[-1]} ({pm.iloc[-1]:.1f}).",
    f"There were {(a.pm25 > 15).sum()} city-days above 15 micrograms (WHO daily guideline).")
add("5. Weather and pollution",
    f"Average PM10 on rainy days is {rain:.1f} and on other days is {dry:.1f}.",
    f"The link between wind and PM10 is {wind:.2f} (correlation from -1 to 1).",
    f"Ozone is {hot_o3:.1f} on hot days and {mild_o3:.1f} on days below 25 °C.",
    "These are links in the data. They do not prove that one thing causes the other.")
add("6. Model: will tomorrow have high PM2.5?", "We trained on older data and tested on 2025.")
table(scores)
best = scores.loc[scores.f1.idxmax()]
add("Result", f"Best F1 score: {best.model} ({best.f1}). Use a model only if it beats the simple baseline.")
add("7. What to do",
    f"City planners: plan cooling places and drinking water first in {', '.join(city_hot.index[:3])}.",
    f"Health teams: watch air warnings first in {', '.join(pm.index[:3])}. Measure how many warnings were correct.",
    "Insurers: compare heat claims with heatwave dates before changing any price.")
add("8. Limits, bias and use in real life",
    "Open-Meteo gives model estimates at one point per city, not street sensor readings.",
    "Air data covers only about 3 years. The model may work worse in unusual weather.",
    "The test uses observed weather of today. It has not been tested live.",
    "For real use: run the pipeline daily, check the F1 score every month, retrain when it drops, "
    "and move to PostgreSQL if the data or number of users grows.")

SimpleDocTemplate(str(ROOT / "report" / "insights_report.pdf")).build(story)
print("Created report/insights_report.pdf")
