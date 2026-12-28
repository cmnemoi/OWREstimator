# Code map

```mermaid
flowchart LR
    sites[TASVideos and speedrun.com] --> collection
    collection --> data[(collected_tas.jsonl)]
    data --> training
    data --> monitoring
    data --> app
    training --> models[(models/)]
    models --> monitoring
    models --> app
    sites --> app
```

| Package | |
|---|---|
| `owrestimator/collection` | Reads both sites and finds the leaderboard of each TAS |
| `owrestimator/training` | Builds the dataset, evaluates the model, trains it |
| `owrestimator/monitoring` | Drift tests and backtest |
| `owrestimator/pipeline.py` | Monitors, then retrains if needed |
| `owrestimator/experiments` | Candidate models and history of the retrainings, tracked with MLflow |
| `owrestimator/app` | The Streamlit app |
| `tests/unit`, `tests/integration` | The tests |
| `notebooks` | The 2021 analysis, kept as an archive |

`collect.py` holds the rules of the collection without any network call. It receives the functions that find a game or a record, so the tests replace them with fakes.

MLflow is in its own dependency group, `experiments`, so the online app does not install it.
