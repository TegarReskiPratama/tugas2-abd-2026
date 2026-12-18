"""Bandingkan penjemputan per hari dan galat prediksi menurut kelompok hari."""
import os
from statistics import median

import plotly.graph_objects as go
import polars as pl
import streamlit as st

from src import queries as q
from src.utils import number as fmt, short_date

GROUPS = ("Senin–Jumat", "Sabtu–Minggu")
TEAL, ORANGE, BLUE = "#11786D", "#BC5E1C", "#406DA5"
COLORS = (TEAL, ORANGE)
FILTER_KEYS = ("pola_tanggal", "pola_wilayah", "pola_jam")
st.set_page_config(page_title="Pola mingguan · Lintas Kota", page_icon="🚕", layout="wide")
base_css = (q.ROOT / "assets/style.css").read_text(encoding="utf-8")
st.html("<style>" + base_css + """
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding:1rem 0!important}
[data-testid="stSidebar"] [data-testid="stDateInput"] input {font-size:.9rem}
[data-testid="stMain"] h3 {font-size:1.18rem;letter-spacing:-.03em}
[data-testid="stMain"] [data-testid="stLayoutWrapper"]:has(>div>div [data-testid="stPlotlyChart"]) {
    border-color:#dce5e7;
}
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"] {background:#fff}
@media(max-width:700px) {
    .st-key-pola_metrics [data-testid="stHorizontalBlock"] {display:grid;grid-template-columns:1fr 1fr;gap:8px}
    .st-key-pola_metrics [data-testid="stColumn"] {min-width:0;width:100%}
    .st-key-pola_metrics [data-testid="stColumn"]:last-child {grid-column:1/-1}
    .st-key-pola_metrics [data-testid="stMetricValue"] {font-size:1.25rem}
    .st-key-pola_metrics [data-testid="stMetric"] {padding:.65rem}
}
</style>""")


@st.cache_resource(ttl=21600, show_spinner=False)
def database(dataset):
    return q.connect(dataset)


@st.cache_data(ttl=3600, max_entries=32, show_spinner=False)
def pickup_data(dataset, filters):
    return q.analytics(database(dataset), filters)


@st.cache_data(ttl=3600, max_entries=4, show_spinner=False)
def prediction_data(dataset):
    return q.evaluation(database(dataset))


def read_data(dataset, filters):
    # Model seluruh kota tetap tersedia selama pengguna mengisi filter penjemputan.
    data = pickup_data(dataset, filters) if filters is not None else None
    return data, prediction_data(dataset)


def reset_filters():
    st.session_state[FILTER_KEYS[0]] = (q.START, q.END)
    st.session_state[FILTER_KEYS[1]] = list(q.BOROUGHS)
    st.session_state[FILTER_KEYS[2]] = (0, 23)


def select_filters():
    if not all(key in st.session_state for key in FILTER_KEYS):
        reset_filters()
    with st.sidebar:
        st.html('<div class="lk-over">LINTAS KOTA</div>')
        st.subheader("Filter penjemputan")
        dates = st.date_input("Tanggal penjemputan", min_value=q.START,
                              max_value=q.END, format="DD/MM/YYYY", key=FILTER_KEYS[0])
        areas = st.multiselect("Wilayah asal", q.BOROUGHS,
                               placeholder="Pilih wilayah", key=FILTER_KEYS[1])
        hours = st.slider("Jam lokal New York", 0, 23, format="%02d.00", key=FILTER_KEYS[2])
        st.button("Atur ulang filter", on_click=reset_filters, width="stretch",
                  icon=":material/restart_alt:")
        st.caption("Filter ini hanya berlaku pada tab Penjemputan. Hari libur mengikuti kalender.")
    if not dates:
        return None, "Pilih tanggal awal dan akhir."
    if len(dates) != 2:
        return None, "Pilih tanggal akhir untuk melengkapi rentang."
    if not areas:
        return None, "Pilih minimal satu wilayah atau atur ulang filter."
    return q.Filters(*dates, tuple(areas), hours), None


def plot(fig, x, y, *, legend=False, height=290):
    fig.update_layout(
        height=height, margin=dict(t=10, r=12, b=10, l=8), template="plotly_white",
        font=dict(family="Arial, sans-serif", color="#3F5666", size=12),
        separators=",.", showlegend=legend, hovermode="x unified" if legend else "closest",
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(title_text=x, showgrid=False, automargin=True)
    fig.update_yaxes(title_text=y, gridcolor="#E0E9EB", automargin=True, zerolinecolor="#B8C7CC")
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displaylogo": False, "scrollZoom": False})


def insight(text):
    st.html(f'<div class="lk-insight">{text}</div>')


def daily_summary(daily):
    groups = [daily.filter(daily["dow"] <= 5), daily.filter(daily["dow"] >= 6)]
    rates = [group["trips"].mean() for group in groups]
    with st.container(key="pola_metrics"):
        first, second, gap = st.columns(3)
        for col, name, group, value in zip((first, second), GROUPS, groups, rates):
            col.metric(name, fmt(value, 1))
            col.caption(f'{fmt(group["trips"].sum())} perjalanan · {group.height} hari')
        delta = rates[1] - rates[0] if None not in rates else None
        gap.metric("Selisih per hari", ("+" if delta and delta > 0 else "") + fmt(delta, 1))
        gap.caption("Akhir pekan dikurangi Senin–Jumat")
    if delta is None:
        st.info("Rentang ini hanya mencakup satu kelompok hari. Perluas tanggal untuk membandingkan keduanya.")
    elif rates[0] == 0:
        st.info("Tidak ada penjemputan pada Senin–Jumat. Perubahan persentase tidak dapat dihitung.")
    elif delta == 0:
        insight("Kedua kelompok mencatat rata-rata perjalanan per hari yang sama.")
    else:
        direction = "lebih tinggi" if delta > 0 else "lebih rendah"
        insight(f'Rata-rata penjemputan pada akhir pekan <b>{fmt(abs(delta) / rates[0] * 100, 2)}% '
                f'{direction}</b> dibanding Senin–Jumat. Perhitungan mencakup tanggal dengan nol perjalanan.')
    return groups


def hour_profile(data, groups):
    st.subheader("Kapan jam tersibuk?")
    hours = data["hours"]["hour"].to_list()
    heat = data["heat"]
    fig = go.Figure()
    peaks = []
    for name, group, color, dash in zip(GROUPS, groups, COLORS, ("solid", "dash")):
        if not group.height:
            continue
        # Beri bobot sesuai jumlah kemunculan tiap hari pada rentang tanggal terpilih.
        counts = group["dow"].value_counts()
        frequency = dict(counts.iter_rows())
        by_hour = dict.fromkeys(hours, 0.0)
        for dow, hour, avg in heat.select("dow", "hour", "mean").iter_rows():
            by_hour[hour] += avg * frequency.get(dow, 0) / group.height
        fig.add_scatter(x=hours, y=list(by_hour.values()), name=name, mode="lines+markers",
                        line=dict(color=color, width=2.8, dash=dash), marker_size=5,
                        hovertemplate="%{y:,.1f} perjalanan<extra></extra>")
        peak = max(by_hour, key=by_hour.get)
        if by_hour[peak]:
            peaks.append(f'{name} pukul <b>{peak:02d}.00</b> ({fmt(by_hour[peak], 1)} perjalanan)')
    fig.update_xaxes(tickmode="array", tickvals=hours[::max(1, len(hours) // 7)], tickformat="02d")
    fig.update_yaxes(rangemode="tozero")
    plot(fig, "Jam lokal", "Rata-rata perjalanan per hari", legend=True)
    if len(hours) == 1:
        insight("Hanya satu jam yang dipilih. Perluas jam untuk mencari puncak penjemputan.")
    else:
        insight("Jam dengan rata-rata tertinggi untuk " + " dan ".join(peaks) + ".")


def day_profile(daily):
    st.subheader("Hari paling ramai")
    by_day = daily.group_by("dow").agg(pl.col("trips").mean()).sort("dow")
    days = [q.DAYS[n - 1] for n in by_day["dow"]]
    values = by_day["trips"].to_list()
    fig = go.Figure(go.Bar(x=[d[:3] for d in days], y=values, customdata=days,
                           marker_color=[COLORS[int(n >= 6)] for n in by_day["dow"]],
                           hovertemplate="%{customdata} · %{y:,.1f} perjalanan<extra></extra>"))
    plot(fig, "Hari penjemputan", "Rata-rata perjalanan", height=290)
    top = values.index(max(values))
    if len(days) == 1:
        insight(f'Hanya <b>{days[0]}</b> yang terpilih. Pilih hari lain sebagai pembanding.')
    else:
        insight(f'<b>{days[top]}</b> mencapai rata-rata tertinggi dengan <b>{fmt(values[top], 1)}</b> '
                'perjalanan. Setiap hari dibandingkan berdasarkan jumlah kemunculannya.')


def heat_profile(data):
    st.subheader("Pola per hari dan jam")
    heat = data["heat"].pivot(on="hour", index="dow", values="mean").sort("dow")
    hours = data["hours"]["hour"].to_list()
    days = [q.DAYS[i - 1] for i in heat["dow"]]
    fig = go.Figure(go.Heatmap(
        x=hours, y=days, z=heat.select([str(h) for h in hours]).to_numpy(),
        colorscale=["#EDF6F4", "#95D2C3", "#399B8D", "#0B504B"], zmin=0,
        xgap=1, ygap=2, colorbar=dict(thickness=10, len=.82),
        hovertemplate="%{y}, pukul %{x}:00 · %{z:,.1f} perjalanan<extra></extra>",
    ))
    fig.update_xaxes(dtick=max(1, len(hours) // 7), tick0=hours[0])
    fig.update_yaxes(autorange="reversed")
    plot(fig, "Jam lokal", "Hari")
    best = data["heat"].sort(["mean", "dow", "hour"], descending=[True, False, False]).row(0, named=True)
    insight(f'Sel tergelap mencapai <b>{fmt(best["mean"], 1)}</b> perjalanan rata-rata pada '
            f'<b>{q.DAYS[best["dow"] - 1]} pukul {best["hour"]:02d}.00</b>. '
            'Warna menunjukkan rata-rata pada jam tersebut.')


def spread(groups):
    st.subheader("Sebaran volume harian")
    fig = go.Figure()
    medians = []
    for name, group, color in zip(GROUPS, groups, COLORS):
        if group.height:
            values = group["trips"].to_list()
            fig.add_box(y=values, name=name, marker_color=color, boxpoints="all",
                        jitter=.35, pointpos=0, marker_size=4, quartilemethod="linear")
            medians.append(f'{name} <b>{fmt(median(values), 1)}</b>')
    plot(fig, "Kelompok hari", "Perjalanan per tanggal")
    insight("Median penjemputan per hari untuk " + " dan ".join(medians) +
            ". Garis tengah kotak membantu membaca hari yang lazim saat ada lonjakan.")


def model_panel(series):
    st.info("Pengujian mencakup seluruh kota pada 1–31 Maret 2024. Filter di samping hanya berlaku pada tab Penjemputan.")
    selection = st.radio("Hari uji", ["Semua hari", *GROUPS], horizontal=True, key="pola_uji")
    if selection != "Semua hari":
        weekdays = series["day"].dt.weekday() <= 5
        series = series.filter(weekdays if selection == GROUPS[0] else ~weekdays)
    if series.is_empty():
        st.info("Data evaluasi untuk kelompok hari ini belum tersedia.")
        return

    methods = [("Acuan mingguan", "weekly_error", TEAL), ("Ridge", "ridge_error", BLUE)]
    scores = go.Figure()
    errors = go.Figure()
    maes = []
    for name, column, color in methods:
        mae, rmse = q.errors(series, column)
        maes.append(mae)
        scores.add_bar(name=name, x=["MAE", "RMSE"], y=[mae, rmse], marker_color=color,
                       hovertemplate="%{y:,.2f} perjalanan<extra></extra>")
        errors.add_scatter(name=name, x=series["day"], y=series[column], mode="markers",
                           marker=dict(color=color, size=9, symbol="circle" if column == "ridge_error" else "diamond"),
                           hovertemplate="%{y:+,.0f} perjalanan<extra></extra>")
    left, right = st.columns([1, 1.4])
    with left, st.container(border=True):
        st.subheader("Metode paling akurat")
        st.caption("MAE mengukur besar galat rata-rata. RMSE lebih peka pada kesalahan besar.")
        plot(scores, "Ukuran galat", "Perjalanan", legend=True)
        if maes[0] == maes[1]:
            insight(f'MAE kedua metode sama pada {series.height} hari uji.')
        else:
            winner, other = ("acuan mingguan", "Ridge") if maes[0] < maes[1] else ("Ridge", "acuan mingguan")
            insight(f'Pada <b>{series.height} hari uji</b>, MAE {winner} lebih rendah '
                    f'(<b>{fmt(min(maes), 2)}</b> perjalanan) dibanding {other} ({fmt(max(maes), 2)}).')
    with right, st.container(border=True):
        st.subheader("Arah kesalahan")
        st.caption("Titik di bawah nol berarti prediksi lebih rendah dari jumlah aktual.")
        errors.add_hline(y=0, line_color="#778693", line_dash="dot")
        errors.update_xaxes(tickformat="%d %b", nticks=6)
        plot(errors, "Tanggal uji", "Prediksi dikurangi aktual", legend=True)
        under = [(series[col] < 0).sum() for _, col, _ in methods]
        insight(f'Dari {series.height} hari, Ridge memprediksi terlalu rendah pada <b>{under[1]} hari</b> '
                f'dan acuan mingguan pada <b>{under[0]} hari</b>. Periksa kapasitas ekstra saat ada lonjakan.')
    st.caption("Acuan mingguan memakai jumlah tujuh hari sebelumnya. Ridge dilatih pada 46 hari. "
               "Pemilihan hari hanya menyaring hasil uji historis dan tidak melatih ulang model.")


def main():
    filters, filter_message = select_filters()
    st.html('<div class="lk-top"><div><div class="lk-over">LINTAS KOTA &nbsp; / &nbsp; NEW YORK 2024</div>'
            '<h1>Pola mingguan</h1>'
            '<p>Penjemputan taksi kuning dan akurasi prediksi harian</p></div></div>')
    dataset = os.getenv("HF_DATASET", "").strip()
    try:
        data, series = read_data(dataset, filters)
    except Exception:
        if not dataset:
            st.error("Data lokal tidak dapat dibuka. Periksa kedua berkas di data/snapshot.")
            st.stop()
        st.warning("Hugging Face tidak dapat dibuka. Halaman ini memakai salinan lokal.")
        dataset = ""
        try:
            data, series = read_data(dataset, filters)
        except Exception:
            st.error("Salinan lokal tidak dapat dibuka. Periksa kedua berkas di data/snapshot.")
            st.stop()

    trips, model = st.tabs(["Penjemputan", "Akurasi prediksi"])
    with trips:
        if filter_message:
            st.info(filter_message)
        elif data is None:
            st.info("Tidak ada penjemputan yang cocok. Perluas wilayah, tanggal atau jam.")
        else:
            st.caption(f'{short_date(filters.start)} – {short_date(filters.end)} 2024 · '
                       f'{len(filters.boroughs)} wilayah · '
                       f'Pukul {filters.hours[0]:02d}.00–{filters.hours[1]:02d}.59 waktu New York')
            st.markdown("**Rata-rata perjalanan per hari**")
            groups = daily_summary(data["daily"])
            left, right = st.columns([1.2, 1])
            with left, st.container(border=True):
                hour_profile(data, groups)
            with right, st.container(border=True):
                day_profile(data["daily"])
            left, right = st.columns([1.2, 1])
            with left, st.container(border=True):
                heat_profile(data)
            with right, st.container(border=True):
                spread(groups)
            csv = data["daily"].select("day", "dow", "trips").write_csv()
            st.download_button("Unduh volume harian", csv.encode("utf-8-sig"), "pola-mingguan.csv",
                               "text/csv", icon=":material/download:")
            st.caption("CSV memuat tanggal, nomor hari (Senin = 1 hingga Minggu = 7) dan jumlah perjalanan.")
    with model:
        model_panel(series)
    st.caption("NYC TLC · Taksi kuning · " + (f"Agregat Hugging Face ({dataset})" if dataset else "Agregat lokal"))


main()
