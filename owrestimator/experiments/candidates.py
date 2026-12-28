from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import QuantileRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer

from owrestimator.training.model import (
    ImprovementRegressor,
    build_median_baseline,
    build_model,
)

DEPLOYED = "deployed"
# More runs bring a record closer to its limit, a large gap tells the opposite.
FEATURE_DIRECTIONS = [0, 1, -1]


class TimeRegressor(ImprovementRegressor):
    """Predict the time itself, to measure what predicting a share brings."""

    def fit(self, leaderboards: pd.DataFrame, tas_times: pd.Series) -> TimeRegressor:
        self.time_regressor_ = clone(self.share_regressor)
        self.time_regressor_.fit(leaderboards[self.get_features()], tas_times)
        return self

    def predict(self, leaderboards: pd.DataFrame) -> np.ndarray:
        return self.time_regressor_.predict(leaderboards[self.get_features()])


def _predict_the_time() -> TimeRegressor:
    return TimeRegressor(build_model().share_regressor)


def _predict_the_time_with_more_trees() -> TimeRegressor:
    return _predict_the_time().set_params(
        share_regressor__n_estimators=500, share_regressor__max_depth=4
    )


def _without_runner_up_gap() -> ImprovementRegressor:
    return build_model().set_params(features=["wr_time", "nb_of_runs"])


def _deeper_trees() -> ImprovementRegressor:
    return build_model().set_params(
        share_regressor__max_depth=3,
        share_regressor__n_estimators=120,
        share_regressor__learning_rate=0.03,
    )


def _histogram_boosting() -> ImprovementRegressor:
    return ImprovementRegressor(
        HistGradientBoostingRegressor(
            loss="absolute_error",
            learning_rate=0.05,
            max_leaf_nodes=6,
            random_state=0,
        )
    )


def _monotonic_boosting() -> ImprovementRegressor:
    return _histogram_boosting().set_params(
        share_regressor__monotonic_cst=FEATURE_DIRECTIONS
    )


def _random_forest() -> ImprovementRegressor:
    return ImprovementRegressor(
        RandomForestRegressor(200, min_samples_leaf=10, random_state=0, n_jobs=-1)
    )


def _linear() -> ImprovementRegressor:
    return ImprovementRegressor(
        make_pipeline(
            QuantileTransformer(n_quantiles=50), QuantileRegressor(alpha=0.0005)
        )
    )


CANDIDATES: dict[str, Callable[[], ImprovementRegressor]] = {
    DEPLOYED: build_model,
    "median_baseline": build_median_baseline,
    "without_runner_up_gap": _without_runner_up_gap,
    "deeper_trees": _deeper_trees,
    "histogram_boosting": _histogram_boosting,
    "monotonic_boosting": _monotonic_boosting,
    "random_forest": _random_forest,
    "linear": _linear,
    "predict_the_time": _predict_the_time,
    "predict_the_time_with_more_trees": _predict_the_time_with_more_trees,
}
