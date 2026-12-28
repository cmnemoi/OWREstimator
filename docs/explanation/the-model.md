# How the model predicts a limit

## The limit nobody can measure

No one knows the best possible time of a game. A TAS is the closest thing we have: its authors play frame by frame, and can retry each input. The model learns to predict the time of the TAS from the leaderboard, then applies that to games without one.

This has a cost. The model only sees games that attracted a TAS author, and a TAS can be improved too. Read "best possible time" as "what a good TAS would do".

## Predicting a share of the record

The model predicts which share of the record the TAS takes, such as 0.94. Multiplying it by the record gives the time.

Two reasons for this. A share makes a 2-minute game comparable with a 10-hour one. It can also be capped at 1, so the app never announces a limit slower than the record. The 2021 model did, for 8% of the TASes it was tested on.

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

More data is a better lead. More than 1500 TASes are left out because the script did not find their game on speedrun.com. Some of them are there under another name.

## The range

Two other models predict the 10th and 90th percentiles. Alone, they are too confident on games they never saw. The training measures by how much they miss in cross-validation, then widens the range by that margin: this is [conformal prediction](https://en.wikipedia.org/wiki/Conformal_prediction).

The result contains 80% of the TASes in cross-validation. That is an average: the margin is the same share of the record for every game.
