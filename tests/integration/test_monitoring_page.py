from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.integration.test_pipeline import World

PAGE = Path("owrestimator/app/pages/monitoring.py").resolve()


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.chdir(tmp_path)
    return World(tmp_path)


def open_page() -> AppTest:
    page = AppTest.from_file(str(PAGE), default_timeout=30).run()
    assert not page.exception
    return page


def test_page_without_model_says_so(world: World) -> None:
    assert "No model has been trained yet" in open_page().info[0].value


def test_page_shows_the_quality_of_the_deployed_model(world: World) -> None:
    world.publish(150)
    world.run_pipeline()

    metrics = {metric.label: metric.value for metric in open_page().metric}

    assert metrics["TASes learned from"] == "150"
    assert metrics["New TASes"] == "0"
    assert metrics["Alerts"] == "0"


def test_page_shows_drifts_on_new_tases(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.publish(40, popularity_matters=False)

    page = open_page()

    metrics = {metric.label: metric.value for metric in page.metric}
    assert metrics["New TASes"] == "40"
    assert int(metrics["Alerts"]) >= 1
    statuses = page.dataframe[0].value.set_index("Signal")["Status"]
    assert "Drift" in statuses["Model error"]


def test_page_shows_the_records_that_fell(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.improve_records(12)

    metrics = {metric.label: metric.value for metric in open_page().metric}

    assert metrics["Improved records"] == "12"
    assert int(metrics["Beaten predictions"]) <= 12


def test_error_on_a_few_tases_is_not_shown(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.publish(2)

    labels = [metric.label for metric in open_page().metric]

    assert "Error on new TASes" not in labels


def test_error_on_enough_tases_is_shown(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")
    world.publish(30)

    labels = [metric.label for metric in open_page().metric]

    assert "Error on new TASes" in labels


def test_page_dates_the_model_and_its_data(world: World) -> None:
    world.publish(150)
    world.run_pipeline("2027-01-01")

    metrics = {metric.label: metric.value for metric in open_page().metric}

    assert metrics["Model trained on"] == "2027-01-01"
    assert metrics["Data updated on"] == "2026-12-28"
    assert metrics["Latest TAS published on"] == "2026-11-30"
