"""Run the Streamlit app without a browser and check that it holds together."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def run_app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=60).run()


def test_app_runs_and_shows_three_charts():
    app = run_app()
    assert not app.exception
    assert app.title[0].value == "Insolvency Map"
    assert len(app.metric) == 3
    assert len(app.get("plotly_chart")) == 3


def test_app_survives_changing_the_inputs():
    app = run_app()
    app.multiselect[0].set_value(["Manitoba"]).run()
    assert not app.exception
    app.multiselect[0].set_value([]).run()  # no provinces: Canada alone
    assert not app.exception
    app.slider[0].set_value(1988).run()  # before the policy rate series starts
    assert not app.exception
