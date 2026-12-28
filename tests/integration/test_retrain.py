import json
from pathlib import Path

import numpy as np
import pytest
from joblib import load

from owrestimator.collection.collect import TrainingExample
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.training.retrain import BaselineNotBeaten, retrain


def collected_file(path: Path, popularity_matters: bool) -> Path:
    generator = np.random.default_rng(0)
    log = CollectionLog(path)
    for id in range(150):
        nb_of_runs = int(generator.integers(1, 200))
        wr_time = float(generator.uniform(100, 5000))
        share_of_record = 0.5 + nb_of_runs / 500 if popularity_matters else 0.5
        log.append(
            TrainingExample(
                publication_id=id,
                game=f"game {id}",
                goal="",
                tas_time=wr_time * share_of_record,
                category="Any%",
                subcategory="",
                released_year=1990,
                wr_time=wr_time,
                nb_of_runs=nb_of_runs,
                collected_on=f"2026-12-{1 + id % 28:02}",
            )
        )
    return path


def test_model_beating_the_baseline_is_saved_with_its_report(tmp_path: Path) -> None:
    collected = collected_file(tmp_path / "tas.jsonl", popularity_matters=True)

    retrain(collected, tmp_path / "models", today="2027-01-01")

    report = json.loads((tmp_path / "models/report.json").read_text())
    assert report["trained_on"] == "2027-01-01"
    assert report["dataset"]["size"] == 150
    assert report["dataset"]["collected_on"] == "2026-12-28"
    assert 0.6 < report["interval_coverage"] < 1
    assert len(report["dataset"]["sha256"]) == 64
    assert (
        report["model"]["mean_absolute_error"]
        < report["baseline"]["mean_absolute_error"]
    )
    assert load(tmp_path / "models/model.joblib") is not None


def test_model_not_beating_the_baseline_is_not_saved(tmp_path: Path) -> None:
    collected = collected_file(tmp_path / "tas.jsonl", popularity_matters=False)

    with pytest.raises(BaselineNotBeaten):
        retrain(collected, tmp_path / "models", today="2027-01-01")

    assert not (tmp_path / "models/model.joblib").exists()
