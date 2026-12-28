import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor

FEATURES = ["wr_time", "nb_of_runs", "runner_up_gap"]


class ImprovementRegressor(BaseEstimator, RegressorMixin):
    """Predict which share of the world record time the best possible run takes.

    Bounding this share guarantees a prediction never slower than the record.
    """

    def __init__(
        self, share_regressor: BaseEstimator, features: list[str] | None = None
    ) -> None:
        self.share_regressor = share_regressor
        self.features = features

    def fit(
        self, leaderboards: pd.DataFrame, tas_times: pd.Series
    ) -> ImprovementRegressor:
        shares = tas_times / leaderboards["wr_time"]
        self.share_regressor_ = clone(self.share_regressor)
        self.share_regressor_.fit(leaderboards[self.get_features()], shares)
        return self

    def predict(self, leaderboards: pd.DataFrame) -> np.ndarray:
        shares = self.share_regressor_.predict(leaderboards[self.get_features()])
        return leaderboards["wr_time"].to_numpy() * np.clip(shares, 0, 1)

    def get_features(self) -> list[str]:
        return self.features or FEATURES


def build_model() -> ImprovementRegressor:
    return ImprovementRegressor(
        GradientBoostingRegressor(
            loss="absolute_error",
            learning_rate=0.05,
            n_estimators=80,
            max_depth=2,
            min_samples_leaf=15,
            subsample=0.8,
            random_state=0,
        )
    )


def build_median_baseline() -> ImprovementRegressor:
    return ImprovementRegressor(DummyRegressor(strategy="median"))
