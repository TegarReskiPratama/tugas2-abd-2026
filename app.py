"""Lintas Kota · Dashboard operasional taksi kuning New York."""
import base64
import json
import math
import os

import plotly.graph_objects as go
import streamlit as st

from src import queries as q
from src.utils import number as fmt, short_date

TEAL, BLUE, GOLD, INK = "#11786D", "#42689C", "#C17D09", "#183643"
ASSETS = q.ROOT / "assets"
st.set_page_config(page_title="Lintas Kota · Taksi New York", page_icon="🚕", layout="wide")
st.html(f"<style>{(ASSETS / 'style.css').read_text(encoding='utf-8')}</style>")


def asset(name):
    return "data:image/svg+xml;base64," + base64.b64encode((ASSETS / name).read_bytes()).decode()


@st.cache_resource(ttl=21600, show_spinner=False)
def database(dataset):
    return q.connect(dataset)


@st.cache_data(ttl=3600, max_entries=64, show_spinner=False)
def query(dataset, selection):
    return q.analytics(database(dataset), selection)


@st.cache_data(ttl=3600, show_spinner=False)
def model_data(dataset):
    return q.evaluation(database(dataset))


@st.cache_data(ttl=86400, show_spinner=False)
def source_counts():
    return q.verify_remote_counts()


def heading(title, detail):
    st.html(f'<div class="lk-card"><h3>{title}</h3><p>{detail}</p></div>')


def note(text):
    st.html(f'<div class="lk-insight">{text}</div>')


def chart(fig, label, x="", y="", height=310, *, grid="y", legend=False, **extra):
    fig.update_layout(
        height=height, margin=dict(l=8, r=12, t=8, b=8), template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", color="#496372", size=12),
        showlegend=legend, legend=dict(orientation="h", y=1.03, x=0, yanchor="bottom"),
        hoverlabel=dict(bgcolor=INK, font_color="white"), separators=",.",
        **extra,
    )
    fig.update_xaxes(title_text=x, showgrid=grid == "x", gridcolor="#e3eaed", zeroline=False,
                     automargin=True, title_font_size=12)
    fig.update_yaxes(title_text=y, showgrid=grid == "y", gridcolor="#e3eaed", zeroline=False,
                     automargin=True, title_font_size=12)
    st.plotly_chart(fig, key=label, width="stretch", theme=None,
                    config={"displaylogo": False, "scrollZoom": False, "responsive": True})


def reset():
    st.session_state.update(
        dates=(q.START, q.END), boroughs=list(q.BOROUGHS),
        day_kind="Semua hari", hours=(0, 23),
    )


def sidebar():
    if not all(key in st.session_state for key in ("dates", "boroughs", "day_kind", "hours")):
        reset()
    with st.sidebar:
        st.html(f'<div class="lk-brand"><img src="{asset("mark.svg")}" alt="">'
                '<div><b>Lintas Kota</b><small>MOBILITAS PERKOTAAN</small></div></div>'
                '<div class="lk-side-title">FILTER ANALISIS</div>')
        dates = st.date_input("Tanggal penjemputan",
                              min_value=q.START, max_value=q.END, format="DD/MM/YYYY", key="dates")
        boroughs = st.multiselect("Wilayah asal", q.BOROUGHS, key="boroughs",
                                  placeholder="Pilih wilayah")
        kind = st.radio("Kelompok hari", ["Semua hari", "Senin–Jumat", "Sabtu–Minggu"], key="day_kind")
        hours = st.slider("Jam lokal New York", 0, 23, format="%02d.00", key="hours")
        st.button("Atur ulang filter", icon=":material/restart_alt:", on_click=reset, width="stretch")
        st.html('<div class="lk-side-title">SUMBER DATA</div>'
                '<div class="lk-foot">NYC Taxi &amp; Limousine Commission<br>'
                'Taksi kuning · Triwulan I 2024</div>')
        st.markdown("[Dataset Hugging Face ↗](https://huggingface.co/datasets/dknoxon/nyc-tlc-yellow-2024-25)")
    if not dates or len(dates) != 2:
        st.info("Pilih tanggal akhir untuk melengkapi rentang penjemputan.")
        st.stop()
    if not boroughs:
        st.info("Tidak ada perjalanan yang ditampilkan. Pilih minimal satu wilayah atau atur ulang filter.")
        st.stop()
    weekdays = {"Semua hari": tuple(range(1, 8)), "Senin–Jumat": (1, 2, 3, 4, 5),
                "Sabtu–Minggu": (6, 7)}[kind]
    return q.Filters(*dates, tuple(boroughs), hours, weekdays), kind


def main_chart(daily):
    heading("Volume harian", "Penjemputan per tanggal dan rata-rata bergerak tujuh hari kalender.")
    fig = go.Figure()
    fig.add_scatter(x=daily["day"], y=daily["trips"], name="Harian", mode="lines+markers",
                    line=dict(color="#87BDB6", width=1.6), marker_size=4, fill="tozeroy",
                    fillcolor="rgba(114,184,170,.15)", hovertemplate="%{y:,.0f}<extra>Harian</extra>")
    fig.add_scatter(x=daily["day"], y=daily["ma7"], name="Rata-rata 7 hari", mode="lines+markers",
                    marker_size=3, line=dict(color=TEAL, width=3),
                    hovertemplate="%{y:,.0f}<extra>7 hari</extra>")
    fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.12), tickformat="%d %b", nticks=6)
    chart(fig, "trend", "Tanggal", "Perjalanan", 345, legend=True, hovermode="x unified")
    high = daily.sort(["trips", "day"], descending=[True, False]).row(0, named=True)
    note(f'Puncak pada <b>{short_date(high["day"])}</b> dengan <b>{fmt(high["trips"])}</b> '
         'penjemputan. Gunakan garis rata-rata untuk membaca pola di balik lonjakan harian.')


def hours_chart(data):
    headings = data["hours"]
    peak = headings.sort(["trips", "hour"], descending=[True, False]).row(0, named=True)
    heading("Jam tersibuk", "Total penjemputan menurut jam lokal.")
    fig = go.Figure(go.Bar(x=headings["hour"], y=headings["trips"],
                           marker_color=["#EAB338" if h == peak["hour"] else TEAL for h in headings["hour"]],
                           hovertemplate="Jam %{x}:00<br>%{y:,.0f} perjalanan<extra></extra>"))
    fig.update_xaxes(dtick=max(1, math.ceil(headings.height / 6)), tick0=headings["hour"][0])
    chart(fig, "hour", "Jam penjemputan", "Perjalanan", 345)
    pct = 100 * peak["trips"] / data["kpi"]["trips"]
    note(f'Pukul <b>{peak["hour"]:02d}.00–{peak["hour"]:02d}.59</b> mencakup '
         f'<b>{fmt(pct, 1)}%</b> volume terpilih. Periksa ketersediaan armada pada jam ini.')


def heat_chart(data):
    h = data["heat"]
    heading("Ritme mingguan", "Rata-rata perjalanan per kemunculan hari dan jam dalam periode terpilih.")
    matrix = h.pivot(on="hour", index="dow", values="mean").sort("dow")
    x = data["hours"]["hour"].to_list()
    fig = go.Figure(go.Heatmap(x=x, y=[q.DAYS[d - 1] for d in matrix["dow"]],
                               z=matrix.select([str(i) for i in x]).to_numpy(),
                               colorscale=["#F1F6F5", "#BDE2D9", "#64B3A6", "#198171", "#0B4447"],
                               xgap=2, ygap=2, colorbar=dict(title="Rerata", thickness=12),
                               hovertemplate="%{y}, jam %{x}:00<br>%{z:,.1f} perjalanan<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(dtick=max(1, math.ceil(len(x) / 12)), tick0=x[0])
    chart(fig, "heat", "Jam lokal", "Hari", 310, grid="")
    best = h.sort("mean", descending=True).row(0, named=True)
    note(f'<b>{q.DAYS[best["dow"] - 1]} pukul {best["hour"]:02d}.00</b> memiliki rata-rata '
         f'tertinggi, yaitu <b>{fmt(best["mean"], 1)}</b> perjalanan. Perbandingan memakai jumlah '
         'kemunculan tiap hari sehingga jumlah Senin dan Minggu yang berbeda tetap diperhitungkan.')


def area_panel(data):
    areas = data["boroughs"]
    counts = dict(areas.select("borough", "trips").iter_rows())
    top = areas.row(0, named=True)
    left, right = st.columns(2)
    with left, st.container(border=True):
        heading("Peta penjemputan", "Warna lebih gelap menandai volume lebih tinggi pada skala logaritmik.")
        shapes = json.loads((q.ROOT / "data/boroughs.json").read_text())
        heat = ["#E1EBEB", "#B7DAD3", "#80C3B6", "#388F84", "#135F57", "#084344"]
        fig = go.Figure()
        for name, regions in shapes.items():
            v = counts.get(name, 0)
            shade = heat[round(5 * math.log1p(v) / math.log1p(top["trips"]))] if v else "#EFF1F2"
            xs, ys = [], []
            for region in regions:
                xs.extend([p[0] for p in region] + [None])
                ys.extend([p[1] for p in region] + [None])
            fig.add_scatter(x=xs, y=ys, fill="toself", mode="lines", fillcolor=shade,
                            line=dict(width=1, color="white"), hoveron="fills", name=name,
                            text=f"{name} · {fmt(v)} perjalanan" if v else f"{name} · tanpa data terpilih",
                            hoverinfo="text")
        for name, lon, lat in [("Manhattan", -74.075, 40.79), ("Brooklyn", -73.96, 40.641),
                               ("Queens", -73.813, 40.725), ("Bronx", -73.86, 40.858),
                               ("Staten Island", -74.15, 40.58)]:
            fig.add_annotation(x=lon, y=lat, text=name, showarrow=False, bgcolor="rgba(255,255,255,.9)",
                               borderpad=2, font=dict(color=INK, size=11))
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1.32)
        chart(fig, "map", height=355, grid="")
    with right, st.container(border=True):
        heading("Pangsa wilayah", "Persentase seluruh penjemputan yang lolos filter.")
        af = areas.reverse()
        shares = [100 * n / data["kpi"]["trips"] for n in af["trips"]]
        fig = go.Figure(go.Bar(y=af["borough"], x=shares, orientation="h", marker_color=TEAL,
                               customdata=af["trips"], text=[f"{fmt(p, 2)}%" if p >= .01 else "<0,01%" for p in shares],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>%{customdata:,.0f} perjalanan<extra></extra>"))
        fig.update_xaxes(range=[0, max(shares) * 1.3])
        chart(fig, "shares", "Pangsa (%)", "Wilayah", 355, grid="x")
    note(f'<b>{top["borough"]}</b> menyumbang <b>{fmt(100*top["trips"]/data["kpi"]["trips"], 2)}%</b> '
         'penjemputan terpilih. Bandingkan konsentrasi wilayah sebelum memakai angka kota untuk satu area.')
    with st.container(border=True):
        heading("Durasi dan tagihan", "Satu titik per wilayah dengan statistik yang tersedia. Ukuran menunjukkan volume terukur.")
        valid = areas.filter(areas["measured"] > 0)
        if valid.height:
            fig = go.Figure(go.Scatter(x=valid["minutes"], y=valid["usd"], mode="markers+text",
                                       text=valid["borough"], textposition="top center",
                                       marker=dict(size=[14 + 24 * (x / valid["measured"].max())**.5
                                                        for x in valid["measured"]], color=TEAL, opacity=.82),
                                       hovertemplate="%{text}<br>%{x:.1f} menit · US$ %{y:.2f}<extra></extra>"))
            fig.update_xaxes(rangemode="tozero")
            fig.update_yaxes(range=[0, float(valid["usd"].max()) * 1.28])
            chart(fig, "scatter", "Rata-rata durasi (menit)", "Rata-rata tagihan (USD)", 310)
            longest = valid.sort("minutes", descending=True).row(0, named=True)
            note(f'<b>{longest["borough"]}</b> mencatat rata-rata durasi terpanjang '
                 f'(<b>{fmt(longest["minutes"], 1)} menit</b>) di antara wilayah terukur. '
                 'Perbedaan jarak dan rute dapat memengaruhi perbandingan biaya.')
        else:
            st.info("Kelompok terpilih terlalu kecil untuk menampilkan durasi dan tagihan.")


def model_panel(dataset):
    st.info("Evaluasi tetap untuk seluruh New York pada 1–31 Maret 2024. Filter di samping hanya mengubah eksplorasi perjalanan.")
    series = model_data(dataset)
    rmae, rrmse = q.errors(series, "ridge_error")
    wmae, wrmse = q.errors(series, "weekly_error")
    a, b, c, d = st.columns(4)
    for col, label, value in [(a, "MAE mingguan", wmae), (b, "MAE Ridge", rmae),
                              (c, "RMSE mingguan", wrmse), (d, "RMSE Ridge", rrmse)]:
        col.metric(label, fmt(value, 2))
    with st.container(border=True):
        heading("Prediksi satu hari ke depan", "Volume aktual dibanding regresi Ridge dan volume tepat tujuh hari lalu.")
        fig = go.Figure()
        for column, label, color in [("actual", "Aktual", TEAL), ("baseline", "Minggu lalu", GOLD),
                                     ("prediction", "Ridge", BLUE)]:
            fig.add_scatter(x=series["day"], y=series[column], mode="lines+markers", name=label,
                            line=dict(color=color, width=2.7 if column == "actual" else 1.8), marker_size=5)
        fig.update_xaxes(tickformat="%d %b")
        chart(fig, "model", "Tanggal uji", "Perjalanan per hari", 325, legend=True, hovermode="x unified")
        better = "Acuan mingguan" if wmae < rmae else "Ridge"
        note(f'<b>{better}</b> memiliki MAE lebih rendah sebesar '
             f'<b>{fmt(abs(rmae-wmae)/max(rmae,wmae)*100, 1)}%</b> dibanding pembandingnya. '
             'Gunakan hasil ini sebagai acuan awal dan uji kembali pada periode lain.')
    with st.container(border=True):
        heading("Kapan model meleset?", "Selisih prediksi Ridge dikurangi aktual. Nilai negatif berarti prediksi terlalu rendah.")
        errors = series["ridge_error"]
        fig = go.Figure(go.Bar(x=series["day"], y=errors,
                               marker_color=[GOLD if n < 0 else TEAL for n in errors],
                               hovertemplate="%{x|%d %b}<br>Galat %{y:,.0f}<extra></extra>"))
        fig.update_xaxes(tickformat="%d %b")
        chart(fig, "error", "Tanggal uji", "Galat (perjalanan)", 260)
        worst = series.row(errors.abs().arg_max(), named=True)
        note(f'Galat absolut Ridge terbesar terjadi pada <b>{short_date(worst["day"])}</b>, '
             f'sebesar <b>{fmt(abs(worst["ridge_error"]))}</b> perjalanan. '
             'Siapkan ruang penyesuaian untuk lonjakan di luar pola reguler.')
    st.markdown("**Cara membaca model** · MAE mengukur rata-rata besar kesalahan. RMSE lebih peka "
                "terhadap selisih besar. Ridge dilatih pada 46 hari di Januari–Februari dengan lag 1, 7, "
                "dan 14 hari, rata-rata tujuh hari sebelumnya serta pola hari. Setiap prediksi Maret "
                "hanya menggunakan data aktual yang tersedia sampai kemarin.")


def table_panel(data):
    heading("Ringkasan harian", "Angka nol menunjukkan tanggal terpilih tanpa penjemputan yang memenuhi filter.")
    st.dataframe(data["daily"].drop("dow").rename({"day": "Tanggal", "trips": "Perjalanan",
                 "minutes": "Menit per perjalanan", "usd": "Tagihan rata-rata (USD)", "ma7": "Rata-rata 7 hari"}),
                 width="stretch", hide_index=True, height=350,
                 column_config={"Tanggal": st.column_config.DateColumn(format="DD MMM YYYY"),
                                "Tagihan rata-rata (USD)": st.column_config.NumberColumn(format="%.2f"),
                                "Menit per perjalanan": st.column_config.NumberColumn(format="%.1f"),
                                "Rata-rata 7 hari": st.column_config.NumberColumn(format="%.1f")})
    st.download_button("Unduh ringkasan CSV", data["daily"].write_csv().encode("utf-8-sig"),
                       "lintas-kota-harian.csv", "text/csv", icon=":material/download:")
    st.markdown("**Cakupan dan privasi** · Satu observasi adalah satu perjalanan taksi kuning. "
                "Hanya kelompok wilayah, tanggal dan jam yang ditampilkan. Tagihan, durasi dan jarak "
                "disembunyikan untuk kelompok dengan kurang dari 10 perjalanan. Rata-rata hanya memakai "
                "perjalanan yang memiliki pengukuran. Jam mengikuti waktu lokal yang dilaporkan.")
    st.caption("Data sumber publik · dknoxon/nyc-tlc-yellow-2024-25 · Januari–Maret 2024. "
               "Pemeriksaan berikut hanya membaca metadata berkas Parquet di Hugging Face.")
    if st.button("Periksa jumlah baris di Hugging Face", icon=":material/cloud_sync:"):
        try:
            with st.spinner("Memeriksa metadata tiga partisi…"):
                monthly = source_counts()
            message = f"Januari–Maret memuat {fmt(sum(monthly))} baris sumber."
            if monthly == [2964624, 3007526, 3582628]:
                st.success(message + " Jumlah cocok dengan laporan kualitas.")
            else:
                st.warning(message + " Sumber terkini berbeda dari revisi yang dianalisis.")
        except Exception:
            st.warning("Metadata jarak jauh belum dapat dibuka. Ringkasan terverifikasi tetap tersedia.")


filters, day_kind = sidebar()
area_label = (f"{len(filters.boroughs)} wilayah" if len(filters.boroughs) == len(q.BOROUGHS)
              else ", ".join(filters.boroughs))
st.html(f'<div class="lk-top"><div><div class="lk-over">NEW YORK CITY &nbsp; / &nbsp; 2024</div>'
        f'<h1>Penjemputan taksi kuning</h1><p>{short_date(filters.start)} – {short_date(filters.end)}'
        f' 2024 · {area_label}</p>'
        f'<p>{day_kind} · {filters.hours[0]:02d}.00–{filters.hours[1]:02d}.59 waktu New York</p></div>'
        f'<img src="{asset("city.svg")}" alt="Ilustrasi taksi kuning dan kota New York"></div>')
dataset = os.getenv("HF_DATASET", "").strip()
try:
    result = query(dataset, filters)
except Exception:
    if not dataset:
        st.error("Agregat lokal tidak dapat dibaca. Periksa kedua berkas Parquet di data/snapshot.")
        st.stop()
    dataset = ""
    st.warning("Dataset olahan jarak jauh tidak tersedia. Menampilkan salinan terverifikasi triwulan I 2024.")
    result = query(dataset, filters)
if result is None:
    st.info("Tidak ada perjalanan yang cocok. Pilih wilayah, perluas rentang waktu, atau atur ulang filter.")
    st.stop()

k = result["kpi"]
with st.container(key="metrics"):
    cols = st.columns(4)
    for col, title, val in zip(cols, ["Total perjalanan", "Rerata tagihan", "Rerata durasi", "Rerata jarak"],
                               [fmt(k["trips"]), f'US$ {fmt(k["usd"], 2)}' if k["usd"] is not None else "—",
                                f'{fmt(k["minutes"], 1)} mnt' if k["minutes"] is not None else "—",
                                f'{fmt(k["miles"], 2)} mil' if k["miles"] is not None else "—"]):
        col.metric(title, val)
st.caption(f'Rata-rata memakai {fmt(k["measured"])} perjalanan. Statistik untuk kelompok di bawah 10 perjalanan disembunyikan.')
trend, areas, model, details = st.tabs(["Ikhtisar", "Wilayah", "Uji prediksi", "Data & unduhan"])
with trend:
    left, right = st.columns([1.6, 1])
    with left, st.container(border=True):
        main_chart(result["daily"])
    with right, st.container(border=True):
        hours_chart(result)
    with st.container(border=True):
        heat_chart(result)
with areas:
    area_panel(result)
with model:
    model_panel(dataset)
with details:
    table_panel(result)
st.caption("Lintas Kota  ·  Analisis Big Data  ·  Tegar Reski Pratama & Aldela Kurniawati  ·  UMM")
