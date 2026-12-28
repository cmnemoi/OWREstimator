# TAS Predictor

[![Continous Integration](https://github.com/cmnemoi/OWREstimator/actions/workflows/ci.yaml/badge.svg)](https://github.com/cmnemoi/OWREstimator/actions/workflows/ci.yaml)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://taspredictor.streamlit.app/)

How fast can a speedrun get? This app predicts the best possible time of any [speedrun.com](https://www.speedrun.com) leaderboard, by learning from tool-assisted speedruns (TASes), which play games close to perfectly.

It started in 2021 as a student project and was rebuilt in 2026 as a monitored product, organised after [Made With ML](https://madewithml.com/).

# Results
On 454 TASes published since May 2021, which none of these models had seen:

| Model | Mean absolute error | Median relative error | Slower than the record |
|---|---|---|---|
| 2021 model | 392 s | 12.8% | 8% of predictions |
| Median improvement (baseline) | 385 s | **9.8%** | never |
| Current method, trained on TASes older than May 2021 | **298 s** | **9.8%** | never |

The deployed model learns from 1007 TASes. Cross-validated on games it never saw, it has a mean absolute error of 292 s (baseline: 351 s) and a median relative error of 8.4% (baseline: 9.9%).

Each prediction comes with an interval that should hold the real limit 8 times out of 10: it held 80% of the TASes in cross-validation. It is wide on obscure leaderboards, where the error is about three times larger than on leaderboards of more than 20 runs.

`mise run experiments` compares the deployed model with other algorithms and features, on 8 repeated cross-validations of the same data. None is better on both errors, so the simplest model stays: the limit is the information in a leaderboard, not the algorithm.

# How it works
 * **Label**: the time of the current TAS, compared with the record of its own subcategory. TASes slower than the record are left out, since they are not a limit, and so are those ending the game with a glitch that runners may ban.
 * **Target**: the share of the record that the TAS takes, bounded so that a prediction is never slower than the record.
 * **Features**: the time of the record, the number of runs, and the gap between the two best runs. Release year, platform, age of the record and recent activity were tried and brought no clear gain.
 * **Limit of the data**: only games with a TAS are learned from, and about one TAS out of five ends up in the training set. Most others have no leaderboard with the same rules.

# Run it
```bash
uv sync --locked
```
```bash
uv run streamlit run owrestimator/app/main.py
```

# Retraining
 * `mise run collect` compares each current TAS with the real-time record of its own subcategory and appends the result to `data/collected_tas.jsonl`. It can be interrupted and resumed. Rejected TASes are logged with the reason. Leaderboards ranked by in-game or loadless time are left out: their best runs often have no real time.
 * `mise run retrain` validates the data, cross-validates the model, and only saves it in `models/` if it beats the baseline.
 * `mise run pipeline` chains monitoring and retraining. It is what runs every month.

The collection never hurries the sites: one request at a time, 60 s apart on TASVideos (its `Crawl-delay`) and 10 s apart on speedrun.com. It halves its pace each time a site finds it too fast, backs off exponentially with jitter, obeys `Retry-After`, caches responses for a week, and stops when a site refuses it or stays unavailable. It identifies itself as `OWREstimator-scraper`; add a contact with `uv run python -m owrestimator.collection --contact <url or email>`, and try it first with `--limit 10`.

Both sites restrict AI uses in their robots.txt (speedrun.com: `ai-train=no`). Ask for their agreement before a full collection.

# Experiments
 * `mise run experiments` measures every candidate of `owrestimator/experiments/candidates.py` and tracks it with [MLflow](https://mlflow.org/): errors, share of the splits won against the deployed model, parameters, version of the code and hash of the data.
 * `mise run experiments-ui` serves the history of the runs on http://localhost:5000/#/experiments/1/runs.

Runs are stored in a local `mlflow.db`. Set `MLFLOW_TRACKING_URI` to share them on a server. MLflow is in its own dependency group, so the app does not install it.

# Monitoring
World records fall far more often than TASes are published, so `mise run pipeline` watches both:

 * **Beaten predictions**: a record faster than the best possible time predicted at training proves the model wrong. The opposite proves nothing: only TASes measure the error.
 * **Data drift**: do the leaderboards of today still look like the training set?
 * **Target drift**: do TASes still take the same share of the world record?
 * **Concept drift**: are the errors of the deployed model on new TASes larger than at training?

Drifts are Kolmogorov-Smirnov tests, which raise an alert when `p < 0.01` and the distance is at least 0.1, and need at least 30 examples. The model is retrained after 30 changes (new TASes and improved records), which happens about every 6 weeks.

`mise run backtest` replays the model at the start of each year since 2016, from the dates of the runs, and counts the predictions beaten since. It is approximate: a leaderboard only keeps the best run of each player.

The Monitoring page of the app shows these signals, the error by leaderboard size and the outcome of the collection.

The `Retraining` workflow collects the new TASes and refreshes the world records every month, runs the pipeline and opens a pull request that compares the deployed model with the new one. Merging it deploys the new model. Set the repository variable `COLLECTION_ENABLED` to `false` to pause the monthly run. It needs the setting "Allow GitHub Actions to create and approve pull requests".

# Code quality
- The code is formatted with [Ruff](https://github.com/charliermarsh/ruff).
- The code is linted with [Ruff](https://github.com/charliermarsh/ruff).
- The code is tested with [pytest](https://docs.pytest.org/en/7.2.x/).
- Quality is checked by git hooks and GitHub Actions workflows.

