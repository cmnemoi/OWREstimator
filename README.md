# TAS Predictor : Project Overview

[![Continous Integration](https://github.com/cmnemoi/OWREstimator/actions/workflows/ci.yaml/badge.svg)](https://github.com/cmnemoi/OWREstimator/actions/workflows/ci.yaml)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://taspredictor.streamlit.app/)

An app allowing you to predict the best possible time for a game speedrun. 

* Created a web app that estimates the best possible time of a speedrun (MAE ~ 388 seconds).
* Extracted 3800+ game runs from [Speedrun.com](https://speedrun.com) using its [API](https://github.com/speedruncomorg/api) and Python.
* Scrapped 2000+ game runs from [TASvideos](http://tasvideos.org) using Beautiful Soup and Python.
* Engineering features from the time of the world records, number of runners and released year for each game put on Python, Libre Office Calc/Excel and Streamlit.
* Optimized linear, lasso, ridge, random forest, gradient boost regressor using GridSearchCV to find the best model.
* Built a web app using Streamlit.

# Run it
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://taspredictor.streamlit.app/)
## Locally
 * `git clone https://github.com/cmnemoi/OWREstimator.git && cd OWREstimator`
 * `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
 * `streamlit run owrestimator/app/main.py`

# Retraining
The deployed model (`bin/time_prediction.joblib`) was trained on 2021 data and is outdated: speedrun.com leaderboards are now split into subcategories, which it mixes, and its age features drift every year.

A new pipeline, organised after [Made With ML](https://madewithml.com/), replaces it. It is not plugged into the app yet.

 * `make collect` compares each current TAS with the real-time record of its own subcategory and appends the result to `data/collected_tas.jsonl`. It can be interrupted and resumed. TASes whose subcategory is unknown or ambiguous are logged with the reason and left out of training.
 * `make retrain` validates the data, cross-validates the model on games it never saw, and compares it with a baseline (the median improvement over the record). If the model beats the baseline, it writes `models/model.joblib` and `models/report.json`.

 * `make pipeline` chains monitoring and retraining. It is what runs every month.

The collection never hurries the sites: one request at a time, 60 s apart on TASVideos (its `Crawl-delay`) and 10 s apart on speedrun.com. It halves its pace each time a site finds it too fast, backs off exponentially with jitter, obeys `Retry-After`, caches responses for a week, and stops when a site refuses it or stays unavailable. It identifies itself as `OWREstimator-scraper`; add a contact with `uv run python -m owrestimator.collection --contact <url or email>`, and try it first with `--limit 10`.

Both sites restrict AI uses in their robots.txt (speedrun.com: `ai-train=no`). Ask for their agreement before a full collection.

# Monitoring
World records fall far more often than TASes are published, so `make pipeline` watches both:

 * **Beaten predictions**: a record faster than the best possible time predicted at training proves the model wrong. The opposite proves nothing: only TASes measure the error.
 * **Data drift**: do the leaderboards of today still look like the training set?
 * **Target drift**: do TASes still take the same share of the world record?
 * **Concept drift**: are the errors of the deployed model on new TASes larger than at training?

Drifts are Kolmogorov-Smirnov tests, which raise an alert when `p < 0.01` and the distance is at least 0.1, and need at least 30 examples. The model is retrained after 30 changes (new TASes and improved records), a provisional threshold.

`make backtest` replays the model at the start of each year since 2016, from the dates of the runs, and counts the predictions beaten since. It is approximate: a leaderboard only keeps the best run of each player.

The Monitoring page of the app shows these signals, the error by leaderboard size and the outcome of the collection.

The `Retraining` workflow collects the new TASes and refreshes the world records every month, runs the pipeline and opens a pull request that compares the deployed model with the new one. Merging it deploys the new model. The monthly run is off until the repository variable `COLLECTION_ENABLED` is `true`, and it needs the setting "Allow GitHub Actions to create and approve pull requests".

# Code and ressources used
**Python version 3.10**
 
**Packages:** pandas, numpy, sklearn, matplotlib, seaborn, streamlit, joblib, requests
 
# Data collection (2021)
The scripts that collected this first dataset are in the git history. See [Retraining](#retraining) for the current collection.
## Web scrapping 
Tweaked the web scrapper above to scrape 2000+ games from tasvideos.org. With each game the following :
 * Time of the best TAS
 * Emulator the TAS has been made with
## Speedrun.com API
Used the python library to use speedrun.com API (above) and extract 3800+ runs with the following :
 * game name
 * category
 * platform
 * engine the game has been made with
 * developpers
 * publishers
 * released year
 * number of runners for each game

# Data cleaning
After scraping the data, I needed to clean it up so that it was usable for our model. I made the following changes and created the following variables:
 * put the game and category in the same column
 * calculate the age of game from released year
 * removed runs with WR better than collected TAS time
 * created a variable to control outliers : time_difference
   * removed outliers for runs with time_difference > 20
 * added columns coding age and number of runners for each game to categorical variables

# EDA
It revealed that number of runners were a key feature to predict the best possible time.
![graph](https://cdn.discordapp.com/attachments/398531071966445579/859544053326807070/time_vs_tas_-_popularity.png)

# Model building
First, I transformed the categorical variables into dummy variables. I also split the data into train and tests sets with a test size of 30% (studies shows the best repartition is somewhere near that).
 
I tried different models :
 * Simple linear regression 
 * Multiple linear regression
 * Multiple linear regression with significative feautres (p-values < 0.2 on linear regressions)
 * Lasso Regression
 * Ridge Regression
 * Random Forest Regressor
 * Gradient Boost Regressor

# Model performance
The best model was the Gradient Boost Regressor with a MAE of ~388 seconds on test set.

# Productionization
A Streamlit app lets the player type a game, choose one of its categories and subcategories, and compares the world record with the estimated best time.

# Code quality
- The code is formatted with [Ruff](https://github.com/charliermarsh/ruff).
- The code is linted with [Ruff](https://github.com/charliermarsh/ruff).
- The code is tested with [pytest](https://docs.pytest.org/en/7.2.x/).
- Quality is checked by git hooks and GitHub Actions workflows.

