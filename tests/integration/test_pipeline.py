import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from owrestimator.collection.collect import TrainingExample
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.pipeline import run_pipeline


class World:
    """The TASes published so far, and what the pipeline made of them."""

    def __init__(self, directory: Path) -> None:
        self.models = directory / "models"
        self._collected = directory / "data/collected_tas.jsonl"
        self._collected.parent.mkdir()
        self._generator = np.random.default_rng(0)
        self._nb_of_tases = 0

    def publish(self, nb_of_tases: int, popularity_matters: bool = True) -> None:
        for _ in range(nb_of_tases):
            self._nb_of_tases += 1
            nb_of_runs = int(self._generator.integers(1, 200))
            wr_time = float(self._generator.uniform(100, 5000))
            share = 0.5 + nb_of_runs / 500 if popularity_matters else 0.5
            CollectionLog(self._collected).append(
                TrainingExample(
                    publication_id=self._nb_of_tases,
                    game=f"game {self._nb_of_tases}",
                    goal="",
                    tas_time=wr_time * share,
                    category="Any%",
                    subcategory="",
                    released_year=1990,
                    wr_time=wr_time,
                    nb_of_runs=nb_of_runs,
                    published_on="2026-11-30",
                    collected_on="2026-12-28",
                )
            )

    def improve_records(self, nb_of_records: int) -> None:
        log = CollectionLog(self._collected)
        for example in log.examples()[:nb_of_records]:
            assert example.wr_time is not None
            log.append(replace(example, wr_time=example.wr_time * 0.99))

    def run_pipeline(self, today: str = "2027-01-01") -> str:
        return run_pipeline(self._collected, self.models, today)

    def history(self) -> list[dict]:
        lines = (self.models / "monitoring_history.jsonl").read_text().splitlines()
        return [json.loads(line) for line in lines]

    def training_set_size(self) -> int:
        return len(pd.read_csv(self.models / "training_set.csv"))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_first_run_trains_a_model(world: World) -> None:
    world.publish(150)

    summary = world.run_pipeline()

    assert "New model trained" in summary
    assert world.training_set_size() == 150


def test_a_few_new_tases_are_monitored_without_retraining(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.publish(10)

    summary = world.run_pipeline("2027-02-01")

    assert "No retraining" in summary
    assert "(not enough data: error)" in summary
    assert world.training_set_size() == 150
    assert [
        (run["date"], run["nb_of_new_tases"], run["retraining"])
        for run in world.history()
    ] == [("2027-01-01", 0, "accepted"), ("2027-02-01", 10, "not_needed")]


def test_enough_new_tases_trigger_a_retraining(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.publish(40)

    summary = world.run_pipeline("2027-02-01")

    assert "New model trained" in summary
    assert "On the 40 new TASes" in summary
    assert "| Deployed model |" in summary
    assert "| New model |" in summary
    assert "Drifts: none detected" in summary
    assert world.training_set_size() == 190


def test_enough_improved_records_trigger_a_retraining(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.improve_records(40)

    summary = world.run_pipeline("2027-02-01")

    assert "Improved world records: 40" in summary
    assert "nan" not in summary
    assert "New model trained" in summary


def test_rejected_model_keeps_the_deployed_one_and_its_history(world: World) -> None:
    world.publish(150, popularity_matters=False)

    summary = world.run_pipeline()

    assert "rejected" in summary
    assert not (world.models / "model.joblib").exists()
    assert world.history()[0]["retraining"] == "rejected"
