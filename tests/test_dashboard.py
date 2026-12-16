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
