from datetime import date

import polars as pl
import pytest

from src.forecast import FEATURES, evaluate, make_features, scores


def daily():
    days = pl.date_range(date(2024, 1, 1), date(2024, 3, 31), eager=True)
    return pl.DataFrame({"day": days, "trips": [50 + i % 7 for i in range(len(days))]})


def test_prediction_cannot_see_today_or_future():
    first = daily()
    altered = first.with_columns(pl.when(pl.col("day") >= date(2024, 3, 1))
                                 .then(1000).otherwise(pl.col("trips")).alias("trips"))
    def first_march(data):
        return make_features(data).filter(pl.col("day") == date(2024, 3, 1)).select(FEATURES)
    assert first_march(first).equals(first_march(altered))
    assert evaluate(first)[1]["prediction"][0] == evaluate(altered)[1]["prediction"][0]


def test_split_and_weekly_benchmark():
    report, series = evaluate(daily())
    assert report["train"] == ["2024-01-15", "2024-02-29", 46]
    assert report["test"] == ["2024-03-01", "2024-03-31", 31]
    assert report["lag7"]["mae"] == 0
    assert series["baseline"].to_list() == series["actual"].to_list()


def test_error_metrics_are_in_trips():
    actual = pl.Series([10, 20]).to_numpy()
    predicted = pl.Series([7, 24]).to_numpy()
    assert scores(actual, predicted) == {"mae": 3.5, "rmse": 3.54}
    with pytest.raises(ValueError):
        evaluate(daily().head(20))
