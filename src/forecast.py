"""Evaluate citywide next-day volume with an expanding information set."""
import json
import math
from datetime import date

import polars as pl
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.pipeline import PROCESSED, REPORTS, ROOT, validate_cube

SPLIT = date(2024, 3, 1)
FEATURES = ["lag1", "lag7", "lag14", "prior7", "sin", "cos", "weekend"]


def make_features(daily):
    """No contemporaneous traffic is available at the forecast origin."""
    day = pl.col("day").dt.weekday()
    angle = (day - 1) * (2 * math.pi / 7)
    trips = pl.col("trips")
    return daily.sort("day").with_columns(
        trips.shift(1).alias("lag1"), trips.shift(7).alias("lag7"),
        trips.shift(14).alias("lag14"), trips.shift(1).rolling_mean(7).alias("prior7"),
        angle.sin().alias("sin"), angle.cos().alias("cos"),
        (day > 5).cast(pl.Int8).alias("weekend"),
    ).drop_nulls()


def scores(actual, prediction):
    error = actual - prediction
    return {"mae": round(float(abs(error).mean()), 2),
            "rmse": round(float((error ** 2).mean() ** 0.5), 2)}


def evaluate(daily):
    frame = make_features(daily)
    train, test = frame.filter(pl.col("day") < SPLIT), frame.filter(pl.col("day") >= SPLIT)
    if train.height < 28 or test.height == 0:
        raise ValueError("Hari latih atau uji tidak mencukupi")
    model = make_pipeline(StandardScaler(), Ridge(alpha=4.0))
    model.fit(train.select(FEATURES).to_numpy(), train["trips"].to_numpy())
    predictions = model.predict(test.select(FEATURES).to_numpy()).clip(min=0).round().astype("int64")
    actual = test["trips"].to_numpy().astype("int64")
    baseline = test["lag7"].to_numpy().astype("int64")
    report = {
        "target": "citywide accepted pickups, one day ahead",
        "model": "StandardScaler + Ridge(alpha=4.0)", "features": FEATURES,
        "train": [str(train["day"].min()), str(train["day"].max()), train.height],
        "test": [str(test["day"].min()), str(test["day"].max()), test.height],
        "ridge": scores(actual, predictions), "lag7": scores(actual, baseline),
    }
    series = test.select("day", pl.col("trips").alias("actual"), pl.col("lag7").alias("baseline"))
    return report, series.with_columns(pl.Series("prediction", predictions))


def main():
    cube = pl.read_parquet(PROCESSED / "hourly.parquet")
    validate_cube(cube)
    daily = cube.group_by("day").agg(pl.col("trips").sum()).sort("day")
    report, series = evaluate(daily)
    print(report)
    (REPORTS / "model.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    series.write_parquet(PROCESSED / "forecast.parquet", compression="zstd")
    # Both public clients consume the same small snapshots, even without network access.
    snapshot = ROOT / "data/snapshot"
    snapshot.mkdir(exist_ok=True)
    for name, frame in [("hourly", cube), ("forecast", series)]:
        frame.write_parquet(snapshot / f"{name}.parquet", compression="zstd")


if __name__ == "__main__":
    main()
