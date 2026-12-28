# Deploy a model, or roll it back

Streamlit Cloud serves what is on `main`, and the trained model is in `models/`. Deploying a model means committing that folder.

## Deploy

1. Train it:

   ```sh
   mise run retrain
   ```

   The command fails with `BaselineNotBeaten` and saves nothing if the model is no better than the baseline.

2. Check `models/report.json`: the errors, and `interval_coverage`, which should stay close to 0.8.
3. Try it with `mise run app`.
4. Run `mise run ci`, then commit `models/` and push.

## Roll back

Find the commit that brought the bad model, and restore the folder as it was just before:

```sh
git log --oneline -- models/model.joblib
git restore --source <commit>~1 -- models
```

Then commit `models/` and push. If that commit also changed the features, revert it as a whole: a model only works with the features it learned from.

## If the app crashes after a deployment

Open the logs from *Manage app* on Streamlit Cloud. An `AttributeError` or `ImportError` on code that works on your machine means that Python still holds the previous version in memory: choose *⋮ › Reboot app*.
