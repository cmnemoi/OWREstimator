from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
import pandas as pd

from owrestimator.monitoring.drift import Drift, measure_drift, measure_error_drift
from owrestimator.training.dataset import keep_best_possible_times
from owrestimator.training.evaluation import Metrics, measure
from owrestimator.training.model import FEATURES


@dataclass(frozen=True)
class MonitoringReport:
    nb_of_new_tases: int
    nb_of_improved_records: int
    nb_of_beaten_predictions: int
    performance: Optional[Metrics]
    drifts: list[Drift]

    @property
    def nb_of_changes(self) -> int:
        return self.nb_of_new_tases + self.nb_of_improved_records

    def drift_of(self, name: str) -> Drift:
        return next(drift for drift in self.drifts if drift.name == name)


NOTHING_TO_MONITOR = MonitoringReport(0, 0, 0, performance=None, drifts=[])


def examples_since_training(
    leaderboards: pd.DataFrame, training_set: pd.DataFrame
) -> pd.DataFrame:
    """Every TAS published since the training is a label the model never saw."""
    is_known = leaderboards["publication_id"].isin(training_set["publication_id"])
    return leaderboards[~is_known]


def improved_records(
    leaderboards: pd.DataFrame, training_set: pd.DataFrame
) -> pd.DataFrame:
    """World records have fallen far more often than TASes are published."""
    current_records = leaderboards[["publication_id", "wr_time"]]
    known = training_set.merge(
        current_records, on="publication_id", suffixes=("", "_now")
    )
    return known[known["wr_time_now"] < known["wr_time"]]


def monitor(
    model: Any, training_set: pd.DataFrame, leaderboards: pd.DataFrame
) -> MonitoringReport:
    """Compare what the model learned from with the leaderboards of today."""
    dataset = keep_best_possible_times(leaderboards)
    new_tases = examples_since_training(dataset, training_set)
    improved = improved_records(leaderboards, training_set)
    predictions = _predict(model, new_tases)
    data_drifts = [
        measure_drift(feature, training_set[feature], dataset[feature])
        for feature in FEATURES
    ]
    target_drift = measure_drift(
        "tas_share", tas_share(training_set), tas_share(dataset)
    )
    concept_drift = measure_error_drift(
        _relative_errors(training_set, training_set["prediction"]),
        _relative_errors(new_tases, predictions),
    )
    return MonitoringReport(
        nb_of_new_tases=len(new_tases),
        nb_of_improved_records=len(improved),
        nb_of_beaten_predictions=int(
            (improved["wr_time_now"] < improved["prediction"]).sum()
        ),
        performance=(
            None if new_tases.empty else measure(new_tases["tas_time"], predictions)
        ),
        drifts=[*data_drifts, target_drift, concept_drift],
    )


def tas_share(dataset: pd.DataFrame) -> pd.Series:
    return dataset["tas_time"] / dataset["wr_time"]


def _predict(model: Any, leaderboards: pd.DataFrame) -> pd.Series:
    if leaderboards.empty:
        return pd.Series(dtype=float)
    return pd.Series(np.asarray(model.predict(leaderboards)), index=leaderboards.index)


def _relative_errors(dataset: pd.DataFrame, predictions: pd.Series) -> pd.Series:
    return (predictions - dataset["tas_time"]).abs() / dataset["tas_time"]
