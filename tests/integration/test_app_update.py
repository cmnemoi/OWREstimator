from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from owrestimator.collection import speedrun_com
from owrestimator.collection.collect import Game

APP = Path("owrestimator/app/main.py").resolve()


def version_of_the_code(game_name: str) -> type:
    class SpeedrunCom:
        def __init__(self, client: object) -> None:
            pass

        def search_games(self, name: str) -> list[Game]:
            return [Game("id", game_name, 2016, [])]

    return SpeedrunCom


def test_updated_app_does_not_keep_objects_of_its_previous_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for version in ("before", "after"):
        monkeypatch.setattr(speedrun_com, "SpeedrunCom", version_of_the_code(version))
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        app.text_input[0].set_value("Furi").run()

        assert app.selectbox[0].value == version
