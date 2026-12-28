# Try another model

## Compare it

1. Add a function that builds it in `owrestimator/experiments/candidates.py`, and register it in `CANDIDATES`. Any scikit-learn regressor works:

   ```python
   def _nearest_neighbours() -> ImprovementRegressor:
       return ImprovementRegressor(KNeighborsRegressor(30))
   ```

2. Run the comparison:

   ```sh
   mise run experiments
   ```

3. Read the last two columns: the share of the 8 splits where your model beats the deployed one, on each error. A gain on the average alone may be luck.

## Try another feature

1. Compute the column in `build_leaderboards`, in `owrestimator/training/dataset.py`.
2. Build a candidate that uses it: `build_model().set_params(features=[*FEATURES, "my_feature"])`.
3. Run `mise run experiments`.

## Adopt it

1. Change `build_model` in `owrestimator/training/model.py`. For a new feature, also change `FEATURES`, `TRAINING_SET_COLUMNS` in `retrain.py`, the leaderboard built in `app/ml.py`, `SIGNALS` in `app/pages/monitoring.py`, and `_leaderboards_as_of` in `monitoring/backtest.py`.
2. The range uses the same model with a quantile loss. If yours has no such loss, change `_build_quantile_model` in `owrestimator/training/interval.py`.
3. Train it with `mise run retrain`, then [deploy it](deploy-a-model.md).

## Share the experiments

Runs go to a local `mlflow.db`. To send them to a server:

```sh
MLFLOW_TRACKING_URI=https://mlflow.example.com mise run experiments
```
