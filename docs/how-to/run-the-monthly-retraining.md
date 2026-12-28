# Run the monthly retraining

The [Retraining workflow](../../.github/workflows/retraining.yaml) starts on the 3rd of each month at 03:17 UTC. It refreshes the data and runs the pipeline. It opens a pull request only when it has trained a better model than the baseline.

The summary of each run, in *Actions › Retraining*, tells what changed and which signals drifted. Without a new model, the refreshed data is not kept: the next run collects it again, and still counts the changes since the last training.

GitHub stops a job after 6 hours, so the refresh stops after 3 and a half. It starts with the records we have not checked for the longest time. If a site fails, the workflow continues with what it collected, then ends in failure, so GitHub sends you an email.

## Set it up

In the repository, open *Settings › Actions › General* and tick *Allow GitHub Actions to create and approve pull requests*. Without it, the workflow cannot open its pull request.

## Review its pull request

Its description tells how many records and TASes changed, and which signals drifted. When there are new TASes, it also compares the errors of both models on them.

Merge it to deploy the new model, with its data and the monitoring history.

## Start it by hand

In *Actions › Retraining*, choose *Run workflow*. Tick *Collect* to refresh the data first, which takes hours. Otherwise, it uses the data on the branch.

To run the same pipeline on your machine:

```sh
mise run pipeline
```

## Pause it

In *Settings › Secrets and variables › Actions › Variables*, set `COLLECTION_ENABLED` to `false`. You can still start it by hand.
