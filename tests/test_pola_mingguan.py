"""Regresi halaman tambahan. Tidak memerlukan koneksi internet."""
from datetime import date
import json

import pytest
from streamlit.testing.v1 import AppTest

from src import queries as q

PAGE = "pages/1_Pola_Mingguan.py"


def open_page(monkeypatch):
    monkeypatch.delenv("HF_DATASET", raising=False)
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    assert not page.exception
    return page


def notes(page):
    return " ".join(item.proto.body for item in page.get("html") if item.proto.body.startswith('<div class="lk-insight">'))


def test_daily_rates_and_separate_citywide_evaluation(monkeypatch):
    page = open_page(monkeypatch)
    assert [k.value for k in page.metric] == ["101.185,2", "99.678,7", "-1.506,6"]
    assert len(page.get("plotly_chart")) == 6
    assert "1,49% lebih rendah" in notes(page) and "Kamis pukul 18.00" in notes(page)
    assert "31 hari uji" in notes(page) and "5.425,77" in notes(page)
    page.radio[0].set_value("Sabtu–Minggu").run()
    assert "10 hari uji" in notes(page) and "5.084,90" in notes(page)
    page.multiselect[0].set_value(["Queens"]).run()
    assert page.metric[0].value != "101.185,2" and "5.084,90" in notes(page)
    page.radio[0].set_value("Senin–Jumat").run()
    assert not page.exception and "21 hari uji" in notes(page) and "5.588,10" in notes(page)


def test_hourly_profile_weights_dates_not_day_names(monkeypatch):
    page = open_page(monkeypatch)
    # Two Mondays and Tuesdays, but only one Wednesday, Thursday and Friday.
    page.date_input[0].set_value((date(2024, 1, 1), date(2024, 1, 9))).run()
    assert not page.exception
    traces = json.loads(page.get("plotly_chart")[0].proto.spec)["data"]
    assert traces[0]["y"][18] == pytest.approx(44181 / 7)
    assert traces[1]["y"][18] == pytest.approx(10122 / 2)


def test_incomplete_range_empty_filters_and_reset(monkeypatch):
    page = open_page(monkeypatch)
    page.date_input[0].set_value((date(2024, 1, 1),)).run()
    assert not page.exception and "tanggal akhir" in page.info[0].value
    page.button[0].click().run()
    page.multiselect[0].set_value([]).run()
    assert not page.exception and "minimal satu wilayah" in page.info[0].value
    page.button[0].click().run()
    assert not page.exception and page.metric[0].value == "101.185,2"


def test_single_day_and_no_matches(monkeypatch):
    page = open_page(monkeypatch)
    jan1 = date(2024, 1, 1)
    page.date_input[0].set_value((jan1, jan1))
    page.multiselect[0].set_value(["Staten Island"])
    page.slider[0].set_range(0, 0).run()
    assert not page.exception and [k.value for k in page.metric] == ["1,0", "—", "—"]
    assert "satu kelompok" in page.info[0].value and "satu jam" in notes(page)
    page.slider[0].set_range(1, 1).run()
    assert not page.exception and "Tidak ada penjemputan" in page.info[0].value
    assert not page.metric and "31 hari uji" in notes(page)


def test_failed_remote_load_falls_back_to_local(monkeypatch):
    original = q.connect

    def offline(dataset=""):
        if dataset:
            raise OSError("simulasi dataset tidak tersedia")
        return original()

    monkeypatch.setattr(q, "connect", offline)
    monkeypatch.setenv("HF_DATASET", "test/weekly-offline")
    page = AppTest.from_file(PAGE, default_timeout=60).run()
    assert not page.exception and page.metric[1].value == "99.678,7"
    assert "salinan lokal" in page.warning[0].value
    assert any("Agregat lokal" in c.value for c in page.caption)


def test_model_survives_incomplete_pickup_filters(monkeypatch):
    page = open_page(monkeypatch)
    page.radio[0].set_value("Sabtu–Minggu").run()

    def check_weekend_model():
        assert not page.exception
        assert [t.label for t in page.tabs] == ["Penjemputan", "Akurasi prediksi"]
        assert page.radio[0].value == "Sabtu–Minggu"
        assert "10 hari uji" in notes(page) and "5.084,90" in notes(page)
        assert len(page.get("plotly_chart")) == 2
        assert not page.metric and not page.get("download_button")

    page.multiselect[0].set_value([]).run()
    check_weekend_model()
    page.button[0].click().run()
    assert page.radio[0].value == "Sabtu–Minggu" and len(page.metric) == 3
    # Streamlit 1.54 mereset rentang kosong ke nilai awal pada AppTest.
    page.date_input[0].set_value(()).run()
    assert page.radio[0].value == "Sabtu–Minggu" and "10 hari uji" in notes(page)
    page.date_input[0].set_value((date(2024, 2, 29),)).run()
    check_weekend_model()
    page.date_input[0].set_value((date(2024, 2, 29), date(2024, 3, 3))).run()
    assert not page.exception and len(page.get("plotly_chart")) == 6
    assert page.radio[0].value == "Sabtu–Minggu" and "10 hari uji" in notes(page)


def test_default_chart_titles_axes_and_insights(monkeypatch):
    page = open_page(monkeypatch)
    charts = [json.loads(c.proto.spec) for c in page.get("plotly_chart")]
    assert len(charts) == 6
    assert len({c["data"][0]["type"] for c in charts}) >= 3
    for chart in charts:
        for axis in ("xaxis", "yaxis"):
            assert chart["layout"][axis]["title"]["text"].strip()
    titles = {s.value for s in page.subheader}
    assert {"Kapan jam tersibuk?", "Hari paling ramai", "Pola per hari dan jam",
            "Sebaran volume harian", "Metode paling akurat", "Arah kesalahan"} <= titles
    assert notes(page).count('class="lk-insight"') >= 5


@pytest.mark.parametrize("areas", [[], ["Queens"]], ids=["tanpa-wilayah", "satu-wilayah"])
def test_reset_syncs_pickup_widgets_without_changing_prediction(monkeypatch, areas):
    page = open_page(monkeypatch)
    page.radio[0].set_value("Sabtu–Minggu")
    page.date_input[0].set_value((date(2024, 2, 1), date(2024, 2, 29)))
    page.multiselect[0].set_value(areas)
    page.slider[0].set_range(6, 9).run()
    assert not page.exception
    if areas:
        assert page.metric[0].value != "101.185,2"
    else:
        assert "minimal satu wilayah" in page.info[0].value

    page.sidebar.button[0].click().run()
    # Periksa juga pembaruan yang dikirim ke browser agar pilihan lama tidak muncul lagi.
    widgets = (page.date_input[0], page.multiselect[0], page.slider[0])
    assert all(widget.proto.set_value for widget in widgets)
    page.run()
    assert not page.exception and not page.warning
    assert page.date_input[0].value == (q.START, q.END)
    assert page.multiselect[0].value == list(q.BOROUGHS)
    assert page.slider[0].value == (0, 23)
    assert page.metric[0].value == "101.185,2" and len(page.get("download_button")) == 1
    assert page.radio[0].value == "Sabtu–Minggu" and "10 hari uji" in notes(page)
