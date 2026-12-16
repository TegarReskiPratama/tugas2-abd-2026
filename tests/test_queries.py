from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json

import polars as pl
import pytest

from src import queries as q


@pytest.fixture(scope="module")
def db():
    with q.connect() as con:
        yield con


def test_reconcile_published_tables(db):
    item = q.analytics(db, q.Filters())
    report = json.loads((q.ROOT / "data/reports/quality.json").read_text())
    kpi = item["kpi"]
    assert kpi["trips"] == report["rows_accepted"]
    assert kpi["measured"] == kpi["trips"] - report["protected_trips"]
    assert kpi["usd"] == pytest.approx(27.3898206)
    assert item["daily"].height == 91
    for table in ("daily", "hours", "boroughs"):
        assert item[table]["trips"].sum() == kpi["trips"]
    assert item["heat"]["mean"].sum() * 13 == pytest.approx(kpi["trips"])


def test_empty_selection_and_parameter_binding(db):
    assert q.analytics(db, q.Filters(boroughs=())) is None
    assert q.analytics(db, q.Filters(weekdays=())) is None
    assert q.analytics(db, q.Filters(boroughs=("Queens' OR TRUE --",))) is None
    assert q.analytics(db, q.Filters(start=date(2024, 1, 1), end=date(2024, 1, 1),
                                     weekdays=(7,))) is None
    with pytest.raises(ValueError):
        q.analytics(db, q.Filters(hours=(14, 8)))


def test_selection_and_calendar_based_window(db):
    data = q.analytics(db, q.Filters(boroughs=("Queens",), hours=(6, 8), weekdays=(6, 7)))
    assert data["hours"]["hour"].to_list() == [6, 7, 8]
    assert data["daily"].height == 26
    assert data["boroughs"]["borough"].to_list() == ["Queens"]
    assert data["heat"].height == 6
    row = data["daily"].row(2, named=True)
    assert row["ma7"] == pytest.approx(data["daily"]["trips"][1:3].mean())


def test_small_cells_do_not_leak_measurements(db):
    item = q.analytics(db, q.Filters(boroughs=("Staten Island",)))
    assert item["kpi"]["trips"] > 0
    assert item["kpi"]["measured"] == 0 and item["kpi"]["usd"] is None
    assert item["daily"]["usd"].null_count() == item["daily"].height


def test_filter_sessions_are_isolated(db):
    def total(borough):
        return q.analytics(db, q.Filters(boroughs=(borough,)))["kpi"]["trips"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(total, ["Queens", "Manhattan"])) == [782973, 8277908]


def test_model_rows_match_citywide_totals(db):
    report = json.loads((q.ROOT / "data/reports/model.json").read_text())
    series = q.evaluation(db)
    actual = q.analytics(db, q.Filters())["daily"].filter(pl.col("day") >= date(2024, 3, 1))
    assert series["actual"].to_list() == actual["trips"].to_list()
    for model, col in (("ridge", "ridge_error"), ("lag7", "weekly_error")):
        mae, rmse = q.errors(series, col)
        assert [round(mae, 2), round(rmse, 2)] == [report[model]["mae"], report[model]["rmse"]]


def test_only_named_hf_repositories_are_accepted():
    assert q.sources("team/aggregate")[0] == "hf://datasets/team/aggregate/hourly.parquet"
    with pytest.raises(ValueError):
        q.sources("https://example.org/other")
