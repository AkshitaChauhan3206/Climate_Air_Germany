import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "climate.db"
INK, LILAC, ROSE = "#2b2147", "#b9a7e8", "#e8608a"
PASTEL = ["#b8d8f5", "#e4f0fb", "#fff6d9", "#ffd6c2", "#f5a3b5"]
NAMES = {"PM2.5 (fine dust)": "pm25", "PM10 (dust)": "pm10", "Nitrogen dioxide": "no2", "Ozone": "o3_max8h"}
WEATHER = {"Wind speed (km/h)": "wind_kmh", "Rain (mm)": "rain_mm", "Max temperature (°C)": "temp_max", "Sunshine (hours)": "sun_hours"}
st.set_page_config(page_title="Sky Atlas Germany", page_icon="✨", layout="wide")

# Pastel "twilight sky" styling
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600&family=Nunito:wght@400;700&display=swap');
.stApp{background:linear-gradient(180deg,#efe8ff 0,#ffeef5 320px,#fbf9ff 620px);font-family:Nunito,sans-serif}
h1,h2,h3{font-family:Fraunces,serif!important;color:#2b2147}
.card{border-radius:20px;padding:16px 18px;min-height:132px;color:#2b2147;box-shadow:0 6px 18px #6b4fbb1f;margin-bottom:12px}
.card b{display:block;font:600 1.9rem Fraunces,serif;margin:4px 0}
.note{background:#fff;border-left:6px solid #b9a7e8;border-radius:12px;padding:12px 16px;margin:4px 0 14px;font-size:1.05rem}
</style>""", unsafe_allow_html=True)

@st.cache_data
def query(sql, stamp):
    with sqlite3.connect(DB) as con:
        return pd.read_sql(sql, con)

# Same readable look for every chart
def show(fig, height=420):
    fig.update_layout(height=height, font=dict(size=14, color=INK), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="#ffffff", margin=dict(l=10, r=40, t=60, b=10))
    st.plotly_chart(fig, theme=None)

def note(text):
    st.markdown(f'<div class="note">✨ {text}</div>', unsafe_allow_html=True)

# Sorted bars with the value written on each bar; the focus city is pink
def ranked(series, title, fmt, focus):
    s = series.sort_values()
    fig = px.bar(x=s.values, y=s.index, orientation="h", text=[fmt.format(v) for v in s.values], title=title)
    fig.update_traces(marker_color=[ROSE if c == focus else LILAC for c in s.index], textposition="outside", cliponaxis=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(title="")
    show(fig, 140 + 28 * len(s))

if not DB.exists():
    st.error("No data yet. Run: python src/pipeline.py")
    st.stop()

stamp = DB.stat().st_mtime
weather = query("SELECT * FROM weather_daily WHERE date < '2026'", stamp)
air = query("SELECT * FROM air_daily WHERE date < '2026'", stamp)
places = query("SELECT * FROM dim_city", stamp)
waves = query((ROOT / "sql" / "heatwaves.sql").read_text(), stamp)
for df, col in ((weather, "date"), (air, "date"), (waves, "start")):
    df["year"] = df[col].str[:4].astype(int)

st.title("✨ Sky Atlas: heat and air in Germany")
st.write("Pick a city to see its story. It is shown in pink on every ranking.")

# Simple filters at the top
c1, c2, c3 = st.columns([2, 2, 2])
focus = c1.selectbox("🏙️ Your city", sorted(places.city), index=sorted(places.city).index("Berlin"))
years = c2.slider("📅 Years", 2015, 2025, (2015, 2025))
label = c3.selectbox("🌫️ Pollutant", list(NAMES))
pollutant = NAMES[label]
with st.expander("Compare only some cities"):
    picked = st.multiselect("Cities", sorted(places.city), placeholder="All 16 cities")
picked = sorted(set(picked or places.city) | {focus})

def keep(df):
    return df[df.city.isin(picked) & df.year.between(*years)]

w, a, hw = keep(weather), keep(air), keep(waves)
me, my_air, my_waves = w[w.city == focus], a[a.city == focus], hw[hw.city == focus]

# City report card
hot_per_city = (w.temp_max >= 30).groupby(w.city).sum()
rank = int(hot_per_city.rank(ascending=False, method="min")[focus])
best = me.loc[me.temp_max.idxmax()]
cards = [
    ("#ffd9e3", "🔥 Hottest day", f"{best.temp_max:.1f} °C", best.date),
    ("#ffe6cc", "☀️ Hot days (30 °C+)", f"{hot_per_city[focus]}", f"Rank {rank} of {len(picked)} cities"),
    ("#e5dbff", "🌡️ Heatwaves", f"{len(my_waves)}", f"Longest: {my_waves.days.max() if len(my_waves) else 0} days"),
    ("#d6ecff", "❄️ Frost days", f"{(me.temp_min < 0).sum()}", f"{years[0]} to {years[1]}"),
    ("#d8f3e4", "🍃 Average PM2.5", f"{my_air.pm25.mean():.1f}" if len(my_air) else "No data", "µg/m³"),
]
for col, (color, title, value, sub) in zip(st.columns(5), cards):
    col.markdown(f'<div class="card" style="background:{color}">{title}<b>{value}</b>{sub}</div>', unsafe_allow_html=True)

SECTIONS = ["🌈 Warming", "🔥 Heatwaves", "🏆 City ranking", "🍃 Air quality", "🌦️ Weather and air", "🩺 Data health"]
section = st.radio("Section", SECTIONS, horizontal=True, label_visibility="collapsed")

if section == "🌈 Warming":
    annual = weather[weather.city == focus].groupby("year").temp_mean.mean().loc[years[0]:years[1]]
    fig = px.bar(x=annual.index, y=annual.values, text=[f"{v:.1f}°" for v in annual.values],
                 color=annual.values - annual.mean(), color_continuous_scale=PASTEL, color_continuous_midpoint=0,
                 title=f"Average temperature per year in {focus} (°C)")
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(dtick=1, title="")
    fig.update_yaxes(visible=False)
    show(fig)
    note(f"Warmest year here: <b>{annual.idxmax()}</b> ({annual.max():.1f} °C). Coolest: <b>{annual.idxmin()}</b> ({annual.min():.1f} °C).")
    if len(annual) > 1:
        means = w.groupby(["city", "year"]).temp_mean.mean()
        trend = means.groupby("city").apply(lambda s: np.polyfit(s.index.get_level_values("year"), s.values, 1)[0] * 10)
        ranked(trend, "Temperature change per decade (°C)", "{:+.2f}", focus)
        st.caption("These years are too few to prove climate change.")

if section == "🔥 Heatwaves":
    hot = me[me.temp_max >= 30]
    grid = pd.crosstab(hot.year, hot.date.str[5:7].astype(int)).reindex(
        index=range(years[0], years[1] + 1), columns=range(4, 10), fill_value=0)
    grid.columns = ["Apr", "May", "Jun", "Jul", "Aug", "Sep"]
    fig = px.imshow(grid, text_auto=True, aspect="auto", color_continuous_scale=["#ffffff", "#ffd6c2", "#f5a3b5"],
                    title=f"Hot days per month in {focus}")
    fig.update_layout(coloraxis_showscale=False)
    fig.update_yaxes(dtick=1, title="")
    show(fig, 120 + 36 * len(grid))
    st.subheader("Heatwave list")
    st.dataframe(my_waves.sort_values("start", ascending=False)[["start", "end", "days", "peak_c"]].rename(
        columns={"start": "From", "end": "To", "days": "Days", "peak_c": "Peak °C"}), hide_index=True)

if section == "🏆 City ranking":
    yearly = w.assign(hot=w.temp_max >= 30, frost=w.temp_min < 0).groupby(["city", "year"])[
        ["hot", "frost", "rain_mm", "sun_hours"]].sum()
    table = yearly.groupby("city").mean()
    table.columns = ["Hot days", "Frost days", "Rain (mm)", "Sunshine (hours)"]
    metric = st.radio("Rank by (average per year)", table.columns, horizontal=True)
    ranked(table[metric], f"{metric} per year", "{:,.1f}", focus)
    st.map(places[places.city.isin(picked)].assign(color=lambda d: np.where(d.city == focus, ROSE, "#6b4fbb")),
           latitude="latitude", longitude="longitude", color="color", size=9000)

if section == "🍃 Air quality":
    if a[pollutant].notna().any():
        monthly = my_air.groupby(my_air.date.str[:7])[pollutant].mean()
        fig = px.line(x=monthly.index, y=monthly.values, markers=True, text=[f"{v:.0f}" for v in monthly.values],
                      title=f"Monthly average {label} in {focus} (µg/m³)")
        fig.update_traces(line_color="#6b4fbb", textposition="top center", textfont_size=11)
        fig.update_xaxes(title="")
        fig.update_yaxes(title="")
        show(fig)
        ranked(a.groupby("city")[pollutant].mean().dropna(), f"Average {label} by city (µg/m³)", "{:.1f}", focus)
        if pollutant == "pm25":
            ranked((a.pm25 > 15).groupby(a.city).sum(), "Days above the WHO daily guideline (15 µg/m³)", "{:.0f}", focus)
    else:
        st.info("No air data for these years. Air data starts in August 2022.")

if section == "🌦️ Weather and air":
    factor_label = st.radio("Weather factor", list(WEATHER), horizontal=True)
    factor = WEATHER[factor_label]
    both = me.merge(my_air, on=["city", "date"]).dropna(subset=[factor, pollutant])
    if len(both) > 20:
        groups = pd.qcut(both[factor].rank(method="first"), 4, labels=False)
        summary = both.groupby(groups).agg(low=(factor, "min"), high=(factor, "max"), value=(pollutant, "mean"))
        ranges = [f"{r.low:.1f} to {r.high:.1f}" for r in summary.itertuples()]
        fig = px.bar(x=ranges, y=summary.value, text=[f"{v:.1f}" for v in summary.value],
                     title=f"Average {label} by {factor_label.lower()}, {focus}")
        fig.update_traces(marker_color=["#cfe8ff", "#dcd0fa", "#f7cfe0", "#ffd6c2"], textposition="outside", cliponaxis=False)
        fig.update_xaxes(title=factor_label + " (lowest to highest quarter of days)")
        fig.update_yaxes(visible=False)
        show(fig)
        change = summary.value.iloc[-1] - summary.value.iloc[0]
        note(f"In the highest group, {label} is <b>{abs(change):.1f} µg/m³ {'higher' if change > 0 else 'lower'}</b> "
             "than in the lowest group. This is a link, not proof of cause.")
    else:
        st.info("Not enough matching days. Include 2023 to 2025.")

if section == "🩺 Data health":
    st.subheader("Pipeline runs")
    st.dataframe(query("SELECT * FROM etl_run_log ORDER BY started DESC", stamp), hide_index=True)
    st.subheader("Quality checks")
    checks = query("SELECT rule, severity, failed_rows FROM dq_results WHERE run_at=(SELECT MAX(run_at) FROM dq_results)", stamp)
    checks["result"] = np.where(checks.failed_rows == 0, "✅ Pass", "⚠️ Check")
    st.dataframe(checks, hide_index=True)

st.caption("Source: Open-Meteo.com (CC BY 4.0)")
