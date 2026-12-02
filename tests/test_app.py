"""Exercise the three real Streamlit interaction modes without a browser."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_three_exploration_modes_run():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert "perspective" in app.title[0].value
    app.sidebar.radio(key="page").set_value("Compare periods").run()
    assert not app.exception
    assert len(app.dataframe) >= 1
    app.sidebar.radio(key="page").set_value("Records & quality").run()
    assert not app.exception
    assert len(app.dataframe) >= 2
    app.multiselect[0].set_value(["steps"]).run()
    assert not app.exception
    assert "Steps (count)" in app.dataframe[0].value.columns


def test_upload_mode_prompts_without_leaking_sample():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    app.sidebar.radio(key="data_source").set_value("Upload my data").run()
    assert not app.exception
    assert len(app.metric) == 0
    assert "Choose the public sample" in app.info[0].value
