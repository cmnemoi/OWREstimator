# Train your first model

You will run the app, train its model, then add a model of your own and compare the two. The data is in the repository, so you have nothing to collect.

## 1. Run the app

Install [mise](https://mise.jdx.dev/getting-started.html), then:

```sh
git clone https://github.com/cmnemoi/TAS-Predictor.git
cd TAS-Predictor
mise install
mise run app
```

mise may ask whether you trust `mise.toml`: answer yes. The first start is slow, because uv downloads the dependencies.

Open http://localhost:8501, type `Super Mario Odyssey` and press Enter. You get the world record, the best possible time and a range around it. Stop the app with Ctrl+C.

## 2. Train the model

```sh
mise run retrain
```

After a few seconds, you see two lines like these:

```
Model: Metrics(size=1023, mean_absolute_error=290.4..., median_relative_error=0.081...)
Baseline: Metrics(size=1023, mean_absolute_error=353.8..., median_relative_error=0.094...)
```

The baseline applies the same improvement to every record. Your model makes smaller errors, so the command saved it in `models/`. The app will use it next time you start it.

## 3. Add your own model

The deployed model combines small decision trees, each two questions deep. You will find out what happens with a single question.

Open `owrestimator/experiments/candidates.py`. Just above `CANDIDATES`, add:

```python
def _shallow_trees() -> ImprovementRegressor:
    return build_model().set_params(share_regressor__max_depth=1)
```

Then add it at the end of `CANDIDATES`:

```python
    "linear": _linear,
    "shallow_trees": _shallow_trees,
}
```

## 4. Compare it

```sh
mise run experiments
```

In a minute or two, you get one line per model. Here are three of them:

```
                 mean_absolute_error  median_relative_error  slower_than_record  wins_on_mean_absolute_error  wins_on_median_relative_error
deployed                    288.2882                 0.0816              0.0000                        0.000                          0.000
median_baseline             354.0289                 0.0947              0.0000                        0.000                          0.000
shallow_trees               303.5708                 0.0828              0.0000                        0.000                          0.125
```

The command tested each model on 8 different splits of the games. Your model lost all 8 on the mean error, and won one of them on the median error. A tree with one question cannot combine two facts, such as a long game with few runs.

## 5. Find it again in MLflow

```sh
mise run experiments-ui
```

Open http://localhost:5000/#/experiments/1/runs. Each line is a model you tested. Click `shallow_trees` to see its parameters and its errors.

You are done. To go back to the original code and model:

```sh
git restore owrestimator models
```

Next, you can [try another model](../how-to/try-another-model.md) for real, or read [how the model predicts a limit](../explanation/the-model.md).
