# Monitoring signals

The app shows them on its monitoring page, and `mise run pipeline` prints them.

## Counts since the training

| Signal | |
|---|---|
| New TASes | TASes that joined the dataset |
| Improved records | Records of the training set that fell |
| Beaten predictions | Records now faster than the best possible time predicted at training |

The pipeline retrains the model when new TASes and improved records add up to 30.

## Drifts

| Signal | Kind | Compares |
|---|---|---|
| `wr_time`, `nb_of_runs`, `runner_up_gap` | Data drift | The features of today with those of the training set |
| `tas_share` | Target drift | TAS time divided by the record, today and at training |
| `error` | Concept drift | The error on new TASes with the cross-validated error at training |

Each one is a [Kolmogorov-Smirnov test](https://en.wikipedia.org/wiki/Kolmogorov%E2%80%93Smirnov_test):

| Status | Condition |
|---|---|
| Drift | p-value below 0.01 and distance of at least 0.1 |
| Not enough data | Fewer than 30 values on either side |
| Stable | Anything else |

`error` only raises an alert when the errors grow. A drift does not start a retraining: it warns the person who reads the summary of the run.

The constants are in `owrestimator/monitoring/drift.py` and `owrestimator/pipeline.py`.
