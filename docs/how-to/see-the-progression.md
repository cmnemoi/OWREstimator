# See how the model has progressed

1. Get the latest retrainings, then add them to MLflow:

   ```sh
   git pull
   mise run history
   ```

   The command reads the versions of `models/report.json` committed on your branch. A retraining you have not committed is missing. You can run it again: it only adds the new ones.

2. Open MLflow:

   ```sh
   mise run experiments-ui
   ```

3. On http://localhost:5000, open the `retrainings` experiment.
   - The `progression` run draws one curve per metric, with one step per retraining.
   - Each other run is a retraining, with its date, its commit and its data. Select two of them to compare.

Compare the model with the baseline of the same retraining, rather than with older models: the data changes too, so an error can drop because the TASes became easier to predict.
