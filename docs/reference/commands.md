# Commands

`mise tasks` prints this list. Arguments after the name of a task go to its command.

| Command | What it does |
|---|---|
| `mise run app` | Runs the app on http://localhost:8501 |
| `mise run test` | Runs the tests and measures their coverage |
| `mise run format` | Formats the code and fixes what the linter can fix |
| `mise run check` | Fails on unformatted code or a lint error |
| `mise run ci` | `check` and `test` |
| `mise run hooks` | Installs the git hooks |
| `mise run collect` | Collects the new TASes and their world records |
| `mise run retrain` | Trains the model, and saves it if it beats the baseline |
| `mise run pipeline` | Monitors the model, and retrains it after 30 changes |
| `mise run backtest` | Replays the model at the start of each year |
| `mise run experiments` | Compares the candidate models |
| `mise run history` | Adds the committed retrainings to MLflow |
| `mise run experiments-ui` | Serves the experiments and the retrainings on http://localhost:5000 |

## Options

| Command | Option | Default | |
|---|---|---|---|
| `collect` | `--output` | `data/collected_tas.jsonl` | File to complete |
| | `--limit` | none | Number of new TASes to collect |
| | `--refresh` | off | Also update the records collected at least a week ago |
| | `--max-refresh-minutes` | none | Time after which `--refresh` leaves the other records for the next time |
| | `--retry-rejected` | off | Try again to find the leaderboard of the rejected TASes |
| | `--contact` | none | URL or email added to the user agent |
| `retrain` | `--data` | `data/collected_tas.jsonl` | Collected TASes |
| | `--output` | `models` | Folder of the model |
| `pipeline` | `--data` | `data/collected_tas.jsonl` | Collected TASes |
| | `--models` | `models` | Folder of the deployed model |
| `backtest` | `--data` | `data/collected_tas.jsonl` | Collected TASes |
| | `--from-year`, `--to-year` | `2016`, `2026` | Years to replay |
| `experiments` | `--data` | `data/collected_tas.jsonl` | Collected TASes |
| | `--repeats` | `8` | Number of cross-validations |

## Environment variables

| Variable | Used by | |
|---|---|---|
| `MLFLOW_TRACKING_URI` | `experiments`, `history` | Where to store the runs, instead of `mlflow.db` |
