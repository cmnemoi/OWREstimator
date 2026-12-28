from dataclasses import replace
from pathlib import Path

import pytest

from owrestimator.collection.collect import TrainingExample, WorldRecord
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.collection.refresh import refresh_world_records

TODAY = "2027-02-03"
SECONDS_PER_RECORD = 10
EXAMPLE = TrainingExample(
    publication_id=1,
    game="Contra",
    goal="baseline",
    system="NES",
    tas_time=500.0,
    wr_time=600.0,
    category_id="any",
    variables={},
)


class SlowSpeedrunCom:
    def __init__(self) -> None:
        self.now = 0.0
        self.asked_games: list[str] = []

    def get_world_record(self, game_id: str, *_: object) -> WorldRecord:
        self.now += SECONDS_PER_RECORD
        self.asked_games.append(game_id)
        return WorldRecord(550.0, 1, [550.0], [None], "https://run")


@pytest.fixture
def log(tmp_path: Path) -> CollectionLog:
    log = CollectionLog(tmp_path / "collected_tas.jsonl")
    dates = {
        "january": "2027-01-03",
        "november": "2026-11-03",
        "yesterday": "2027-02-02",
        "december": "2026-12-03",
    }
    for id, (game, collected_on) in enumerate(dates.items()):
        log.append(
            replace(EXAMPLE, publication_id=id, game_id=game, collected_on=collected_on)
        )
    return log


def test_oldest_records_are_refreshed_first(log: CollectionLog) -> None:
    """So that a refresh cut short does not always forget the same ones."""
    speedruns = SlowSpeedrunCom()

    refresh_world_records(log, TODAY, speedruns.get_world_record)

    assert speedruns.asked_games == ["november", "december", "january"]


def test_refresh_stops_when_its_time_is_up_and_keeps_its_work(
    log: CollectionLog,
) -> None:
    speedruns = SlowSpeedrunCom()

    refresh_world_records(
        log,
        TODAY,
        speedruns.get_world_record,
        max_seconds=2 * SECONDS_PER_RECORD,
        clock=lambda: speedruns.now,
    )

    assert speedruns.asked_games == ["november", "december"]
    refreshed = {e.game_id for e in log.examples() if e.wr_time == 550.0}
    assert refreshed == {"november", "december"}
