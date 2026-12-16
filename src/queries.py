"""Read only the two published, anonymized aggregate tables."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import re

import duckdb
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "data/snapshot"
BOROUGHS = ("Manhattan", "Queens", "Brooklyn", "Bronx", "Staten Island")
DAYS = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
START, END = date(2024, 1, 1), date(2024, 3, 31)


@dataclass(frozen=True)
class Filters:
    start: date = START
    end: date = END
    boroughs: tuple[str, ...] = BOROUGHS
    hours: tuple[int, int] = (0, 23)
    weekdays: tuple[int, ...] = tuple(range(1, 8))


def sources(dataset=""):
    if dataset and not re.fullmatch(r"[\w-][\w.-]*/[\w-][\w.-]*", dataset, re.ASCII):
        raise ValueError("Gunakan format pemilik/nama-dataset di HF_DATASET")
    prefix = f"hf://datasets/{dataset}" if dataset else LOCAL.as_posix()
    return [f"{prefix}/{name}.parquet" for name in ("hourly", "forecast")]


def connect(dataset=""):
    con = duckdb.connect(config={"memory_limit": "200MB", "threads": 2})
    try:
        hourly, forecast = sources(dataset)
        con.execute("CREATE TABLE hourly AS SELECT * FROM read_parquet(?)", [hourly])
        con.execute("CREATE TABLE forecast AS SELECT * FROM read_parquet(?)", [forecast])
        if not con.execute("SELECT count(*) FROM hourly").fetchone()[0]:
            raise ValueError("Agregat tidak tersedia")
        return con
    except Exception:
        con.close()
        raise


def analytics(db, filters):
    """Every call owns its cursor. A shared Streamlit resource stays read-only."""
    f = filters
    if f.start > f.end or f.start < START or f.end > END or not 0 <= f.hours[0] <= f.hours[1] <= 23:
        raise ValueError("Rentang tanggal atau jam tidak valid")
    with db.cursor() as con:
        con.execute("""
            CREATE TEMP TABLE chosen AS
            SELECT *, isodow(day)::INTEGER AS dow,
                   CASE WHEN cents IS NOT NULL THEN trips ELSE 0 END AS measured
            FROM hourly WHERE day BETWEEN ? AND ? AND hour BETWEEN ? AND ?
              AND borough IN (SELECT unnest(?)) AND isodow(day) IN (SELECT unnest(?))
        """, [f.start, f.end, *f.hours, list(f.boroughs), list(f.weekdays)])
        kpi = con.execute("""
            SELECT coalesce(sum(trips),0)::BIGINT AS trips,
                   coalesce(sum(measured),0)::BIGINT AS measured,
                   sum(cents)/nullif(sum(measured),0)/100 AS usd,
                   sum(seconds)/nullif(sum(measured),0)/60 AS minutes,
                   sum(miles100)/nullif(sum(measured),0)/100 AS miles
            FROM chosen
        """).fetchone()
        if not kpi[0]:
            return None
        con.execute("""
            CREATE TEMP TABLE calendar AS
            SELECT d::DATE AS day, isodow(d)::INTEGER AS dow
            FROM generate_series(?::DATE, ?::DATE, INTERVAL 1 DAY) dates(d)
            WHERE isodow(d) IN (SELECT unnest(?))
        """, [f.start, f.end, list(f.weekdays)])
        daily = con.execute("""
            SELECT c.day, c.dow, coalesce(sum(trips),0)::BIGINT AS trips,
                sum(cents)/nullif(sum(measured),0)/100 AS usd,
                sum(seconds)/nullif(sum(measured),0)/60 AS minutes
            FROM calendar c LEFT JOIN chosen USING(day, dow)
            GROUP BY c.day, c.dow ORDER BY c.day
        """).pl()
        daily = daily.with_columns(
            pl.col("trips").rolling_mean_by("day", window_size="7d").alias("ma7")
        )
        boroughs = con.execute("""
            SELECT borough, sum(trips)::BIGINT AS trips,
                   sum(cents)/nullif(sum(measured),0)/100 AS usd,
                   sum(seconds)/nullif(sum(measured),0)/60 AS minutes,
                   sum(miles100)/nullif(sum(measured),0)/100 AS miles,
                   sum(measured)::BIGINT AS measured
            FROM chosen GROUP BY borough ORDER BY trips DESC, borough
        """).pl()
        hours = con.execute("""
            SELECT h.i::INTEGER AS hour, coalesce(sum(trips),0)::BIGINT AS trips
            FROM range(?, ?) AS h(i) LEFT JOIN chosen ON h.i = chosen.hour
            GROUP BY h.i ORDER BY h.i
        """, [f.hours[0], f.hours[1]+1]).pl()
        heat = con.execute("""
            WITH days AS (SELECT dow, count(*) n FROM calendar GROUP BY dow)
            SELECT d.dow, h.i::INTEGER AS hour, coalesce(sum(c.trips),0)/d.n AS mean
            FROM days d CROSS JOIN range(?, ?) AS h(i)
            LEFT JOIN chosen c ON c.dow = d.dow AND c.hour = h.i
            GROUP BY d.dow, h.i, d.n ORDER BY d.dow, h.i
        """, [f.hours[0], f.hours[1]+1]).pl()
        return dict(kpi=dict(zip(("trips", "measured", "usd", "minutes", "miles"), kpi)),
                    daily=daily, boroughs=boroughs, hours=hours, heat=heat)


def evaluation(db):
    with db.cursor() as con:
        return con.execute("""
            SELECT *, prediction - actual AS ridge_error, baseline - actual AS weekly_error
            FROM forecast ORDER BY day
        """).pl()


def errors(series, column):
    return series.select(pl.col(column).abs().mean().alias("mae"),
                         pl.col(column).cast(pl.Float64).pow(2).mean().sqrt().alias("rmse")).row(0)


def verify_remote_counts():
    """Read only the public Parquet metadata, separate from the dashboard aggregates."""
    with duckdb.connect(config={"memory_limit": "150MB", "threads": 2}) as con:
        con.execute("SET http_timeout=15")
        counts = []
        for month in ("01", "02", "03"):
            uri = ("hf://datasets/dknoxon/nyc-tlc-yellow-2024-25/"
                   f"year=2024/month={month}/yellow_tripdata_2024-{month}.parquet")
            counts.append(con.execute("SELECT count(*) FROM read_parquet(?)", [uri]).fetchone()[0])
        return counts
