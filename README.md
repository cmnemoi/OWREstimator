# TAS Predictor

[![Continuous Integration](https://github.com/cmnemoi/TAS-Predictor/actions/workflows/ci.yaml/badge.svg)](https://github.com/cmnemoi/TAS-Predictor/actions/workflows/ci.yaml)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://taspredictor.streamlit.app/)

How fast can a speedrun get? Pick a game and a category from [speedrun.com](https://www.speedrun.com), and this app estimates the best possible time.

**[Try it online](https://taspredictor.streamlit.app/)**

<img src="docs/images/predictor.png" alt="Super Mario Odyssey Any%: a world record of 55:13 and a best possible time of 52:08" width="560">

The model learned from 1023 tool-assisted speedruns (TASes) published on [TASVideos](https://tasvideos.org). Their authors build them frame by frame, so they come close to a perfect run.

## Can you trust it?

I tested the method on 453 TASes published after May 2021, with a model trained only on older ones:

| | Mean error | Median error |
|---|---|---|
| My first model (2021) | 392 s | 12.1% |
| Applying the median improvement to every record | 395 s | 9.3% |
| **Current method** | **304 s** | **9.1%** |

Expect about 4% of error on a leaderboard with 20 runs or more, and 14% on one with 3 runs or fewer. The app says which case you are in, and gives a range that contains the real limit 8 times out of 10. The range is wider for small leaderboards.

Games timed without loads or with an in-game timer get a rougher estimate: the model has only seen real-time leaderboards.

## Development

You need [mise](https://mise.jdx.dev), which installs Python and uv:

```sh
mise install
mise run app
```

`mise tasks` lists the other commands. The ones you will use most:

```sh
mise run hooks        # once per clone: format on commit, mise run ci on push
mise run test         # mise run ci adds the format and lint checks
mise run retrain      # train the model on data/collected_tas.jsonl
mise run experiments  # compare the model with 9 others, tracked in MLflow
mise run history      # add the past retrainings to MLflow
```

## Keeping the model up to date

World records keep falling. Every month, a GitHub workflow collects the new records and TASes, checks whether they contradict the model, and retrains it after 30 changes. A new model comes with a pull request; merging it deploys the model.

The monitoring page of the app shows where things stand:

<img src="docs/images/monitoring.png" alt="The monitoring page: training date, error, new TASes, improved records and drift tests" width="560">

## Documentation

- [Train your first model](docs/tutorials/train-your-first-model.md): a tutorial to discover the project
- [How the model predicts a limit](docs/explanation/the-model.md), and what it cannot do
- [Everything else](docs/README.md): how-to guides, reference and explanations

## Background

I made the first version in 2021, as a student. I rebuilt it in 2026 to practise running a model in production, with [Made With ML](https://madewithml.com/) as a guide. The original analysis is still in [notebooks](notebooks).

## License

[MIT](LICENSE). The times come from [TASVideos](https://tasvideos.org) and [speedrun.com](https://www.speedrun.com), and from the people who made these runs.
