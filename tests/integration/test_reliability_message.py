from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from owrestimator.collection import speedrun_com
from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard

APP = Path("owrestimator/app/main.py").resolve()


def show(monkeypatch: pytest.MonkeyPatch, nb_of_runs: int, timing: str) -> AppTest:
    run_times = [100.0 + rank for rank in range(nb_of_runs)]

    class SpeedrunCom:
        def __init__(self, client: object) -> None:
            pass

        def search_games(self, name: str) -> list[Game]:
            board = Leaderboard("any", "Any%", "", {})
            return [Game("id", "Furi", 2016, [board], timing=timing)]

        def get_world_record(self, *_: object) -> WorldRecord:
            return WorldRecord(100.0, nb_of_runs, run_times, [], "https://run")

    monkeypatch.setattr(speedrun_com, "SpeedrunCom", SpeedrunCom)
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    return app.text_input[0].set_value("Furi").run()


def test_player_can_trust_a_popular_leaderboard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = show(monkeypatch, nb_of_runs=50, timing="realtime")

    assert "Good estimate" in app.success[0].value


def test_player_is_warned_about_an_obscure_leaderboard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = show(monkeypatch, nb_of_runs=2, timing="realtime")

    assert "Rough estimate" in app.warning[0].value
    assert "1-3 runs" in app.warning[0].value


def test_player_is_warned_about_a_game_not_timed_in_real_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = show(monkeypatch, nb_of_runs=50, timing="ingame")

    assert "real time" in app.warning[0].value
