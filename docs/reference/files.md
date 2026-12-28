# Data and model files

## `data/collected_tas.jsonl`

One JSON object per TAS. Times are in seconds.

| Field | |
|---|---|
| `publication_id`, `game`, `goal`, `system`, `published_on` | The TAS on TASVideos. `goal` is its category, such as `warpless` |
| `tas_time` | Its time |
| `rejection` | Why it cannot be used, or `null` |
| `game_id`, `category_id`, `variables` | The leaderboard on speedrun.com |
| `category`, `subcategory`, `released_year` | Its names, and the release year of the game |
| `wr_time` | The world record |
| `nb_of_runs`, `run_times`, `run_dates` | The runs of the leaderboard, one per player, fastest first |
| `collected_on` | Date of the last update |

### Rejections

Out of 4729 TASes on 2026-12-28:

| Value | TASes | |
|---|---|---|
| `null` (accepted) | 1341 | |
| `unknown_game` | 1431 | No game with this name on speedrun.com |
| `unknown_goal` | 1368 | No leaderboard with the rules of the TAS |
| `ambiguous_goal` | 343 | Several leaderboards could match |
| `other_platform` | 148 | The game found was not released on the platform of the TAS |
| `other_timing` | 62 | Leaderboard ranked without loads or by an in-game timer |
| `no_run` | 36 | Empty leaderboard |

The training set keeps 1023 of the accepted TASes. It leaves out those slower than the world record, those ending the game with a glitch, and all but the fastest TAS of each leaderboard.

The CSV files in `data/` belong to the 2021 version. Nothing reads them except the notebooks.

## `models/`

| File | |
|---|---|
| `model.joblib` | Predicts the best possible time |
| `interval.joblib` | Predicts the range around it |
| `report.json` | Training date, size and hash of the data, errors of the model and of the baseline, coverage of the range |
| `training_set.csv` | What the model learned from, with the prediction made for each TAS without its game |
| `monitoring_history.jsonl` | One line per run of the pipeline. The monthly runs without a new model are only in *Actions › Retraining* |

## Features

| Name | |
|---|---|
| `wr_time` | World record, in seconds |
| `nb_of_runs` | Number of runs on the leaderboard |
| `runner_up_gap` | Gap between the two best runs, divided by the record. `-1` with a single run |

## Errors

| Name | |
|---|---|
| `mean_absolute_error` | Average gap between the prediction and the TAS, in seconds. Long games weigh more |
| `median_relative_error` | Half of the predictions are closer than this, as a share of the TAS time |
| `slower_than_record` | Share of the predictions slower than the record, thus certainly wrong. Only in the experiments |
