from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
import pandas as pd

from owrestimator.monitoring.drift import Drift, measure_drift, measure_error_drift
from owrestimator.training.evaluation import Metrics, measure
from owrestimator.training.model import FEATURES


@dataclass(frozen=True)
class MonitoringReport:
    nb_of_new_examples: int
    performance: Optional[Metrics]
    drifts: list[Drift]

    def drift_of(self, name: str) -> Drift:
        return next(drift for drift in self.drifts if drift.name == name)


def examples_since_training(
    dataset: pd.DataFrame, training_set: pd.DataFrame
) -> pd.DataFrame:
    """Every TAS published since the training is a label the model never saw."""
    is_known = dataset["publication_id"].isin(training_set["publication_id"])
    return dataset[~is_known]


def monitor(
    model: Any, training_set: pd.DataFrame, new_examples: pd.DataFrame
) -> MonitoringReport:
    predictions = _predict(model, new_examples)
    data_drifts = [
        measure_drift(feature, training_set[feature], new_examples[feature])
        for feature in FEATURES
    ]
    target_drift = measure_drift(
        "tas_share", tas_share(training_set), tas_share(new_examples)
    )
    concept_drift = measure_error_drift(
        _relative_errors(training_set, training_set["prediction"]),
        _relative_errors(new_examples, predictions),
    )
    return MonitoringReport(
        nb_of_new_examples=len(new_examples),
        performance=(
            None
            if new_examples.empty
            else measure(new_examples["tas_time"], predictions)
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
