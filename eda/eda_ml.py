"""EDA, data preparation and ML: will tomorrow's PM2.5 be above 15?"""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FEATURES = ["pm25", "pm25_3day", "temp_mean", "temp_range", "rain_mm", "wind_kmh", "sun_hours", "month_sin", "month_cos"]

# Step 1: load and join weather with air quality
def load_data():
    with sqlite3.connect(ROOT / "data" / "climate.db") as con:
        df = pd.read_sql("SELECT * FROM weather_daily JOIN air_daily USING(city, date)", con)
    df["date"] = pd.to_datetime(df.date)
    return df.sort_values(["city", "date"])

# Step 2: basic EDA
def explore(df):
    print("Shape:", df.shape)
    print("Missing values:\n", df.isna().sum())
    print(df.describe().round(2))
    df.select_dtypes("number").corr().round(2).to_csv(OUT / "correlation.csv")

# Step 3: feature engineering (only past and same-day values, to avoid leakage)
def prepare(df):
    df = df.set_index("date").groupby("city").resample("D").first().drop(columns="city", errors="ignore").reset_index()
    group = df.groupby("city")
    df["pm25_3day"] = group.pm25.transform(lambda s: s.rolling(3).mean())
    df["temp_range"] = df.temp_max - df.temp_min
    df["month_sin"] = np.sin(2 * np.pi * df.date.dt.month / 12)
    df["month_cos"] = np.cos(2 * np.pi * df.date.dt.month / 12)
    next_pm = group.pm25.shift(-1)
    df["target"] = (next_pm > 15).astype(int)
    return df[next_pm.notna()].dropna(subset=FEATURES)

# Step 4: train on years before 2025, test on 2025
def train(df):
    train_df = df[df.date < "2024-12-31"]
    test_df = df[df.date.dt.year == 2025]
    models = {
        "Baseline (same as today)": None,
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced")),
        "Random Forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=5, class_weight="balanced", random_state=42),
    }
    scores = []
    for name, model in models.items():
        if model is None:
            pred = (test_df.pm25 > 15).astype(int)
        else:
            pred = model.fit(train_df[FEATURES], train_df.target).predict(test_df[FEATURES])
        scores.append((name, precision_score(test_df.target, pred, zero_division=0),
                       recall_score(test_df.target, pred, zero_division=0),
                       f1_score(test_df.target, pred, zero_division=0)))
    table = pd.DataFrame(scores, columns=["model", "precision", "recall", "f1"]).round(3)
    table.to_csv(OUT / "model_scores.csv", index=False)
    forest = models["Random Forest"]
    pd.Series(forest.feature_importances_, index=FEATURES).sort_values(ascending=False).to_csv(OUT / "feature_importance.csv")
    print(table)

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = load_data()
    explore(data)
    train(prepare(data))
