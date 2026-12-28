# How the model predicts a limit

## The limit nobody can measure

No one knows the best possible time of a game. A TAS is the closest thing we have: its authors play frame by frame, and can retry each input. The model learns to predict the time of the TAS from the leaderboard, then applies that to games without one.

This has a cost. The model only sees games that attracted a TAS author, and a TAS can be improved too. Read "best possible time" as "what a good TAS would do".

## Predicting a share of the record

The model predicts which share of the record the TAS takes, such as 0.94. Multiplying it by the record gives the time.

Why not predict the time itself? I tried, with the same algorithm and features, on 8 cross-validations:

| Prediction | Mean error | Median error | Slower than the record |
|---|---|---|---|
| **Share of the record** | **289 s** | **8.5%** | **never** |
| Time | 411 s | 10.2% | 2.9% of the predictions |
| Time, with 500 deeper trees instead of 80 | 307 s | 10.0% | 1.5% of the predictions |

The time of a TAS is close to the record, and a decision tree is bad at learning that: it answers by steps, such as "54 minutes for every record between 50 and 60". Predicting a share gives it this proportion for free, and leaves it one question: how much room is left?

A share also makes a 2-minute game count as much as a 10-hour one. In seconds, a 5% error on the long game weighs 300 times more. And capping the share at 1 is enough to never announce a limit slower than the record.

`mise run experiments` reproduces this table, with the candidates `predict_the_time` and `predict_the_time_with_more_trees`.

## Three features

- **The record**: long games leave more room for mistakes.
- **The number of runs**: a crowded leaderboard has pushed its record further.
- **The gap between the two best runs**: a small gap means that players fought for the record.

I also tried the release year, the platform, the age of the record and the recent activity. None brought a clear gain.

## Measuring the error honestly

Several TASes can share a game. If one were in the training data and another in the test, the model would recognise the game and look better than it is. The cross-validation therefore keeps all the TASes of a game on the same side.

The baseline is the median improvement applied to every record. A model that cannot beat it on both errors is not saved.

## Why not a stronger algorithm?

`mise run experiments` compares the deployed gradient boosting with deeper trees, a random forest, a linear model and others. The best ones tie with it, and none wins on both errors. On leaderboards of 20 runs or more, the median error is 5%; with 3 runs or fewer, it is 16%. A leaderboard with three runs says little about its game, whatever the algorithm.

More data would help more, but there is little left to find. More than 1500 TASes are left out because the script did not find their game on speedrun.com. I checked 30 of them at random: 28 are fan-made hacks, browser games or games I could not find there, and the other two have no matching category.

## The range

Two other models predict the 10th and 90th percentiles. Alone, they are too confident on games they never saw. The training measures by how much they miss in cross-validation, then widens the range by that margin: this is [conformal prediction](https://en.wikipedia.org/wiki/Conformal_prediction).

The result contains 80% of the TASes in cross-validation. That is an average: the margin is the same share of the record for every game.
