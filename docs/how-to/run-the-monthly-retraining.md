# Run the monthly retraining

The [Retraining workflow](../../.github/workflows/retraining.yaml) starts on the 3rd of each month at 03:17 UTC. It refreshes the data, runs the pipeline and opens a pull request.

GitHub stops a job after 6 hours, so the refresh stops after 3 and a half. It starts with the oldest records: those left out come first the next month. If a site fails, the workflow continues with what it collected and says so in the pull request.

## Set it up

In the repository, open *Settings › Actions › General* and tick *Allow GitHub Actions to create and approve pull requests*. Without it, the last step fails.

## Review its pull request

Its description tells whether the model was retrained, how many records and TASes changed, and which signals drifted. When there are new TASes, it also compares the errors of both models on them.

Merge it to deploy the new model. When nothing was retrained, merge it anyway to keep the new data and the history.

## Start it by hand

In *Actions › Retraining*, choose *Run workflow*. Tick *Collect* to refresh the data first, which takes hours. Otherwise, it uses the data on the branch.

To run the same pipeline on your machine:

```sh
mise run pipeline
```

## Pause it

In *Settings › Secrets and variables › Actions › Variables*, set `COLLECTION_ENABLED` to `false`. You can still start it by hand.
