"""Build a serverless public companion using only approved aggregate tables."""
import json
import shutil
from pathlib import Path

import polars as pl
from plotly.offline import get_plotlyjs

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "public"


def main():
    DEST.mkdir(exist_ok=True)
    for name in ("index.html", "app.js", "style.css"):
        shutil.copyfile(ROOT / "web" / name, DEST / name)
    for name in ("mark.svg", "city.svg"):
        shutil.copyfile(ROOT / "assets" / name, DEST / name)
    for name in ("demo.mp4", "demo.vtt", "poster.png"):
        shutil.copyfile(ROOT / "docs" / name, DEST / name)
    (DEST / "plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8")
    data = {}
    for name, fields in {
        "hourly": ["day", "hour", "borough", "trips", "cents", "miles100", "seconds"],
        "forecast": ["day", "actual", "baseline", "prediction"],
    }.items():
        table = pl.read_parquet(ROOT / f"data/snapshot/{name}.parquet", columns=fields)
        if name == "hourly":
            for field in ("cents", "miles100", "seconds"):
                if table.filter((pl.col("trips") < 10) & pl.col(field).is_not_null()).height:
                    raise ValueError(f"Statistik kelompok kecil terbuka pada {field}")
        data[name] = table.rows()
    data["borders"] = json.loads((ROOT / "data/boroughs.json").read_text())
    data["model"] = json.loads((ROOT / "data/reports/model.json").read_text())
    (DEST / "data.json").write_text(json.dumps(data, default=str, separators=(",", ":")), encoding="utf-8")
    print(f"Halaman terbangun dari {len(data['hourly'])} agregat dan {len(data['forecast'])} prediksi.")


if __name__ == "__main__":
    main()
