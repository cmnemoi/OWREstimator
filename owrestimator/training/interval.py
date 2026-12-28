import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.model_selection import GroupKFold

from owrestimator.training.evaluation import NB_OF_FOLDS
from owrestimator.training.model import ImprovementRegressor, build_model

CONFIDENCE = 0.8


class LimitInterval(BaseEstimator):
    """Surround the best possible time, in `CONFIDENCE` of the cases.

    Quantile regressions are overconfident on games they never saw, so the
    interval is widened by what they missed there (conformal prediction).
    """

    def fit(self, leaderboards: pd.DataFrame, tas_times: pd.Series) -> LimitInterval:
        wr_times = leaderboards["wr_time"]
        misses = pd.Series(np.nan, index=leaderboards.index)
        folds = GroupKFold(NB_OF_FOLDS).split(leaderboards, groups=leaderboards["game"])
        for training_rows, validation_rows in folds:
            self._fit_quantiles(
                leaderboards.iloc[training_rows], tas_times.iloc[training_rows]
            )
            validation = leaderboards.iloc[validation_rows]
            tas_time = tas_times.iloc[validation_rows]
            miss = np.maximum(
                self.low_.predict(validation) - tas_time,
                tas_time - self.high_.predict(validation),
            )
            misses.iloc[validation_rows] = miss / wr_times.iloc[validation_rows]
        self.margin_ = float(np.quantile(misses, CONFIDENCE))
        self._fit_quantiles(leaderboards, tas_times)
        return self

    def predict(self, leaderboards: pd.DataFrame) -> pd.DataFrame:
        wr_times = leaderboards["wr_time"]
        margins = self.margin_ * wr_times
        bounds = np.sort(
            [
                self.low_.predict(leaderboards) - margins,
                self.high_.predict(leaderboards) + margins,
            ],
            axis=0,
        )
        fastest, slowest = np.clip(bounds, 0, wr_times.to_numpy())
        return pd.DataFrame(
            {"fastest": fastest, "slowest": slowest}, index=leaderboards.index
        )

    def _fit_quantiles(self, leaderboards: pd.DataFrame, tas_times: pd.Series) -> None:
        tail = (1 - CONFIDENCE) / 2
        self.low_ = _build_quantile_model(tail).fit(leaderboards, tas_times)
        self.high_ = _build_quantile_model(1 - tail).fit(leaderboards, tas_times)


def cross_validated_coverage(dataset: pd.DataFrame) -> float:
    """The share of TASes inside the interval, on games it never saw."""
    is_inside = pd.Series(False, index=dataset.index)
    folds = GroupKFold(NB_OF_FOLDS).split(dataset, groups=dataset["game"])
    for training_rows, validation_rows in folds:
        training_data = dataset.iloc[training_rows]
        validation = dataset.iloc[validation_rows]
        interval = (
            LimitInterval()
            .fit(training_data, training_data["tas_time"])
            .predict(validation)
        )
        is_inside.iloc[validation_rows] = validation["tas_time"].between(
            interval["fastest"], interval["slowest"]
        )
    return float(is_inside.mean())


def _build_quantile_model(quantile: float) -> ImprovementRegressor:
    model = build_model()
    model.share_regressor.set_params(loss="quantile", alpha=quantile)
    return model
