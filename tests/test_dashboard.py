"""Exercise the real Streamlit client against the committed, compact snapshot."""
from datetime import date

from streamlit.testing.v1 import AppTest


def test_interactions_and_reset(monkeypatch):
    monkeypatch.delenv("HF_DATASET", raising=False)
    app = AppTest.from_file("app.py", default_timeout=60).run()
    assert not app.exception and len(app.get("plotly_chart")) == 8
    assert app.metric[0].value == "9.168.685"
    app.radio[0].set_value("Sabtu–Minggu").run()
    assert not app.exception and app.metric[0].value == "2.591.645"
    app.multiselect[0].set_value([]).run()
    assert not app.exception and "Tidak ada perjalanan" in app.info[0].value
    app.button[0].click().run()
    assert not app.exception and app.metric[0].value == "9.168.685"
    app.date_input[0].set_value((date(2024, 2, 29),)).run()
    assert not app.exception and "tanggal akhir" in app.info[0].value


def test_empty_and_masked_metrics(monkeypatch):
    monkeypatch.delenv("HF_DATASET", raising=False)
    app = AppTest.from_file("app.py", default_timeout=60).run()
    app.multiselect[0].set_value(["Staten Island"]).run()
    assert not app.exception and [m.value for m in app.metric[:4]] == ["152", "—", "—", "—"]
    app.multiselect[0].set_value(["Queens"])
    app.date_input[0].set_value((date(2024, 1, 1), date(2024, 1, 1)))
    app.slider[0].set_range(6, 8).run()
    assert not app.exception and app.metric[0].value != "152" and len(app.get("plotly_chart")) == 8


def test_reset_updates_sidebar_and_summary_after_rerun(monkeypatch):
    monkeypatch.delenv("HF_DATASET", raising=False)
    app = AppTest.from_file("app.py", default_timeout=60).run()

    def summary():
        return next(h.proto.body for h in app.get("html") if 'class="lk-top"' in h.proto.body)

    app.date_input[0].set_value((date(2024, 2, 1), date(2024, 3, 4)))
    app.multiselect[0].set_value(["Queens"])
    app.radio[0].set_value("Sabtu–Minggu")
    app.slider[0].set_range(5, 12).run()
    assert app.metric[0].value == "16.090"
    assert all(label in summary() for label in ("Queens", "Sabtu–Minggu", "05.00–12.59"))

    app.sidebar.button[0].click().run()
    # Streamlit harus mengirim nilai baru ke browser, termasuk saat KPI sudah benar.
    widgets = (app.date_input[0], app.multiselect[0], app.radio[0], app.slider[0])
    assert all(widget.proto.set_value for widget in widgets)

    def check_defaults():
        assert not app.exception and not app.warning
        assert app.date_input[0].value == (date(2024, 1, 1), date(2024, 3, 31))
        assert len(app.multiselect[0].value) == 5
        assert app.radio[0].value == "Semua hari" and app.slider[0].value == (0, 23)
        assert all(label in summary() for label in ("5 wilayah", "Semua hari", "00.00–23.59"))
        assert app.metric[0].value == "9.168.685"

    check_defaults()
    app.run()
    check_defaults()
