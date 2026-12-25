"""The demo must open and show a result for every model and version, using only files in the repository."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.mark.parametrize("model", [0, 1])
@pytest.mark.parametrize("version", ["A", "B"])
def test_demo(model, version):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.selectbox[0].select_index(model)
    at.selectbox[1].select(version)
    at.checkbox[0].uncheck()
    at.run()
    assert not at.exception
    assert len(at.selectbox[3].options) == 60
