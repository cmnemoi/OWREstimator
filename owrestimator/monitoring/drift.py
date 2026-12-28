from dataclasses import dataclass
from enum import Enum
from typing import Optional

import pandas as pd
from scipy.stats import ks_2samp

MIN_EXAMPLES = 30
MAX_P_VALUE = 0.01
# On large samples, even a negligible shift is statistically significant.
MIN_DISTANCE = 0.1


class Status(str, Enum):
    STABLE = "stable"
    DRIFT = "drift"
    NOT_ENOUGH_DATA = "not_enough_data"


@dataclass(frozen=True)
class Drift:
    name: str
    status: Status
    distance: Optional[float] = None
    p_value: Optional[float] = None


def measure_drift(name: str, reference: pd.Series, current: pd.Series) -> Drift:
    """Tell whether both samples come from the same distribution."""
    return _kolmogorov_smirnov(name, reference, current, alternative="two-sided")


def measure_error_drift(reference: pd.Series, current: pd.Series) -> Drift:
    """Only alert when errors grew: a model getting better is not a problem."""
    # "greater": the reference distribution function is above the current one,
    # which means that the reference errors are smaller.
    return _kolmogorov_smirnov("error", reference, current, alternative="greater")


def _kolmogorov_smirnov(
    name: str, reference: pd.Series, current: pd.Series, alternative: str
) -> Drift:
    if min(len(reference), len(current)) < MIN_EXAMPLES:
        return Drift(name, Status.NOT_ENOUGH_DATA)
    result = ks_2samp(reference, current, alternative=alternative)
    has_drifted = result.pvalue < MAX_P_VALUE and result.statistic >= MIN_DISTANCE
    return Drift(
        name,
        Status.DRIFT if has_drifted else Status.STABLE,
        distance=float(result.statistic),
        p_value=float(result.pvalue),
    )
