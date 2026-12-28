# How to tell that the model is wrong

In many products, the truth arrives quickly: the customer paid, or did not. Here it may never arrive. The app predicts limits for games that will not get a TAS, and about 100 new TASes a year reach the leaderboards we follow.

## Records as evidence

World records fall more often: about 150 of those we follow in 2026. Each one is a test. If a player beats the "best possible time", the model was wrong.

The reverse proves nothing. A prediction that holds may be right, or far too optimistic. Only a new TAS measures the error, which is why the pipeline tracks both.

`mise run backtest` gives an idea of what to expect. It pretends to be at the start of a past year, predicts limits with the runs of that time, and counts those beaten since. Of the 443 limits predicted at the start of 2020, players have beaten 47.

The backtest is approximate. A leaderboard only keeps the best run of each player, so a record later improved by its own holder has disappeared.

## Drift as a warning

The data can move away from what the model learned before any error shows. The pipeline compares the distributions of today with those of the training set.

With a thousand leaderboards, a statistical test detects differences too small to matter. An alert therefore also requires a distance of at least 0.1. Below 30 examples, the page says that it does not know.

## When to retrain

After 30 changes, new TASes and fallen records together, which takes about 6 weeks at the pace of 2026. Waiting for 30 new TASes alone would take months, while the records already make the training data outdated.

A person merges the result. The pipeline can check that a model beats the baseline, and a reviewer can notice that something looks odd.
