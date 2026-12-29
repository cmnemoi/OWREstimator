from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

NB_OF_FOLDS = 5
POPULARITY_BOUNDS = [3, 7, 19]
POPULARITY_LABELS = ["1-3 runs", "4-7 runs", "8-19 runs", "20+ runs"]


@dataclass(frozen=True)
class Metrics:
    size: int
    mean_absolute_error: float
    median_relative_error: float


def cross_validated_predictions(
    build_model: Callable[[], Any], dataset: pd.DataFrame, seed: int | None = None
) -> pd.Series:
    """Predict each TAS time with a model that never saw its game."""
    predictions = pd.Series(np.nan, index=dataset.index)
    splitter = GroupKFold(NB_OF_FOLDS, shuffle=seed is not None, random_state=seed)
    folds = splitter.split(dataset, groups=dataset["game"])
    for training_rows, validation_rows in folds:
        training_data = dataset.iloc[training_rows]
        model = build_model().fit(training_data, training_data["tas_time"])
        predictions.iloc[validation_rows] = model.predict(dataset.iloc[validation_rows])
    return predictions


def measure(tas_times: pd.Series, predictions: pd.Series) -> Metrics:
    errors = (predictions - tas_times).abs()
    return Metrics(
        size=len(tas_times),
        mean_absolute_error=float(errors.mean()),
        median_relative_error=float((errors / tas_times).median()),
    )


def measure_by_popularity(
    dataset: pd.DataFrame, predictions: pd.Series
) -> dict[str, Metrics]:
    popularity = dataset["nb_of_runs"].map(popularity_of)
    return {
        label: measure(dataset.loc[rows, "tas_time"], predictions[rows])
        for label in POPULARITY_LABELS
        if (rows := popularity == label).any()
    }


def popularity_of(nb_of_runs: int) -> str:
    return POPULARITY_LABELS[bisect_left(POPULARITY_BOUNDS, nb_of_runs)]


def beats(model: Metrics, baseline: Metrics) -> bool:
    return (
        model.mean_absolute_error < baseline.mean_absolute_error
        and model.median_relative_error < baseline.median_relative_error
    )
