import json
from itertools import pairwise
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from joblib import load

from owrestimator.app.hot_update import forget_outdated_modules

forget_outdated_modules()

from owrestimator.collection.collection_log import CollectionLog
from owrestimator.monitoring.drift import MIN_EXAMPLES, Drift, Status
from owrestimator.monitoring.monitor import (
    MonitoringReport,
    monitor,
    tas_share,
)
from owrestimator.pipeline import HISTORY_FILE
from owrestimator.training.dataset import (
    build_leaderboards,
    keep_best_possible_times,
)
from owrestimator.training.retrain import MODEL_FILE, REPORT_FILE, load_training_set

MODELS = Path("models")
COLLECTED = Path("data/collected_tas.jsonl")

ACCENT = "#257de0"
CONTEXT = "#8a8a8a"
TRAINING = "Training set"
NOW = "Today"
NB_OF_BINS = 8

SIGNALS = {
    "wr_time": ("World record time (s)", "Data drift"),
    "runner_up_gap": ("Gap to the second run", "Data drift"),
    "nb_of_runs": ("Number of runs", "Data drift"),
    "tas_share": ("TAS / world record", "Target drift"),
    "error": ("Model error", "Concept drift"),
}
LOGARITHMIC = {"wr_time", "nb_of_runs"}
STATUSES = {
    Status.STABLE: "✅ Stable",
    Status.DRIFT: "🚨 Drift",
    Status.NOT_ENOUGH_DATA: "⏳ Not enough data",
}


def show_monitoring() -> None:
    if not (MODELS / MODEL_FILE).exists():
        st.info("No model has been trained yet. Run `mise run pipeline` to train one.")
        return

    training_report = json.loads((MODELS / REPORT_FILE).read_text())
    training_set = load_training_set(MODELS)
    collected = CollectionLog(COLLECTED).examples()
    leaderboards = build_leaderboards(collected)
    report = monitor(load(MODELS / MODEL_FILE), training_set, leaderboards)

    trained, updated, published = st.columns(3)
    trained.metric("Model trained on", training_report["trained_on"])
    updated.metric("Data updated on", _latest(leaderboards["collected_on"]))
    published.metric("Latest TAS published on", _latest(leaderboards["published_on"]))

    model, baseline = training_report["model"], training_report["baseline"]
    error, size, alerts = st.columns(3)
    error.metric(
        "Typical error",
        f"{model['median_relative_error']:.1%}",
        delta=_points(model, baseline),
        delta_color="inverse",
        help="Median relative error on games the model never saw, "
        "and its gap with the baseline (the median improvement).",
    )
    size.metric("TASes learned from", len(training_set))
    alerts.metric("Alerts", sum(d.status == Status.DRIFT for d in report.drifts))

    st.subheader("What happened since the training?")
    tases, records, beaten = st.columns(3)
    tases.metric("New TASes", report.nb_of_new_tases)
    records.metric("Improved records", report.nb_of_improved_records)
    beaten.metric(
        "Beaten predictions",
        report.nb_of_beaten_predictions,
        help="Records now faster than the best possible time predicted at training: "
        "the model was certainly wrong.",
    )

    _show_history()
    _show_error_on_new_tases(report, expected_error=model["median_relative_error"])

    st.subheader("Do the data still look like the training set?")
    st.dataframe(_drift_table(report.drifts), hide_index=True, width="stretch")
    st.caption(
        "Kolmogorov-Smirnov tests between the training set and the leaderboards of "
        f"today. The model error needs {MIN_EXAMPLES} new TASes. "
        "The distance goes from 0 (same distribution) to 1."
    )
    _show_distributions(training_set, keep_best_possible_times(leaderboards))

    st.subheader("Where is the model wrong?")
    _show_bars(
        pd.DataFrame(
            {
                "Leaderboard size": label,
                "Median relative error": metrics["median_relative_error"],
                "TASes": metrics["size"],
            }
            for label, metrics in training_report["model_by_popularity"].items()
        ),
        category="Leaderboard size",
        value="Median relative error",
        value_format="%",
    )

    st.subheader("What happened to the collected TASes?")
    outcomes = pd.Series([e.rejection or "accepted" for e in collected])
    _show_bars(
        outcomes.str.replace("_", " ")
        .value_counts()
        .rename_axis("Outcome")
        .reset_index(name="TASes"),
        category="Outcome",
        value="TASes",
        value_format="d",
    )


def _points(model: dict, baseline: dict) -> str:
    gap = model["median_relative_error"] - baseline["median_relative_error"]
    return f"{gap * 100:+.1f} pts"


def _drift_table(drifts: list[Drift]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Signal": SIGNALS[drift.name][0],
            "Kind": SIGNALS[drift.name][1],
            "Status": STATUSES[drift.status],
            "Distance": drift.distance,
            "p-value": None if drift.p_value is None else f"{drift.p_value:.2g}",
        }
        for drift in drifts
    ).round({"Distance": 2})


def _latest(dates: pd.Series) -> str:
    return max(dates.dropna(), default="Unknown")


def _show_history() -> None:
    lines = (MODELS / HISTORY_FILE).read_text().splitlines()
    history = pd.DataFrame(json.loads(line) for line in lines)
    if len(history) < 2:
        st.caption("The history starts with the second run of the pipeline.")
        return
    chart = (
        alt.Chart(history)
        .mark_line(color=ACCENT, strokeWidth=2, point={"size": 70, "color": ACCENT})
        .encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(grid=False)),
            y=alt.Y(
                "nb_of_beaten_predictions:Q",
                title="Beaten predictions",
                axis=alt.Axis(tickMinStep=1, format="d"),
            ),
            tooltip=[
                alt.Tooltip("date:T", title="Date"),
                alt.Tooltip("nb_of_beaten_predictions:Q", title="Beaten predictions"),
                alt.Tooltip("nb_of_improved_records:Q", title="Improved records"),
                alt.Tooltip("nb_of_new_tases:Q", title="New TASes"),
            ],
        )
    )
    st.altair_chart(chart, width="stretch")
    st.caption("It starts again from zero each time the model is retrained.")


def _show_error_on_new_tases(report: MonitoringReport, expected_error: float) -> None:
    if report.performance is None or report.nb_of_new_tases < MIN_EXAMPLES:
        st.caption(
            f"The error on new TASes is shown from {MIN_EXAMPLES} of them: "
            "below, a single odd TAS would change everything."
        )
        return
    error = report.performance.median_relative_error
    st.metric(
        "Error on new TASes",
        f"{error:.1%}",
        delta=f"{(error - expected_error) * 100:+.1f} pts since the training",
        delta_color="inverse",
    )


def _show_distributions(training_set: pd.DataFrame, dataset: pd.DataFrame) -> None:
    signals = [name for name in SIGNALS if name != "error"]
    signal = st.selectbox(
        "Compare the distributions of:", signals, format_func=lambda s: SIGNALS[s][0]
    )
    samples = {
        TRAINING: training_set.assign(tas_share=tas_share(training_set))[signal],
        NOW: dataset.assign(tas_share=tas_share(dataset))[signal],
    }
    shares = _share_per_bin(samples, is_logarithmic=signal in LOGARITHMIC)
    chart = (
        alt.Chart(shares)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X(
                "Range:O", sort=None, title=SIGNALS[signal][0], axis={"labelAngle": 0}
            ),
            xOffset=alt.XOffset("Sample:N", sort=[TRAINING, NOW]),
            y=alt.Y("Share:Q", axis=alt.Axis(format="%"), title="Share of TASes"),
            color=alt.Color(
                "Sample:N",
                scale=alt.Scale(domain=[TRAINING, NOW], range=[CONTEXT, ACCENT]),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=["Sample:N", "Range:O", alt.Tooltip("Share:Q", format=".1%")],
        )
    )
    st.altair_chart(chart, width="stretch")


def _share_per_bin(samples: dict[str, pd.Series], is_logarithmic: bool) -> pd.DataFrame:
    values = pd.concat(samples.values())
    spread = np.geomspace if is_logarithmic else np.linspace
    edges = spread(values.min(), values.max(), NB_OF_BINS + 1)
    decimals = 2 if values.max() <= 1 else 0
    labels = [
        f"{low:.{decimals}f}–{high:.{decimals}f}" for low, high in pairwise(edges)
    ]
    return pd.DataFrame(
        {"Sample": name, "Range": label, "Share": count / len(sample)}
        for name, sample in samples.items()
        if len(sample) > 0
        for label, count in zip(labels, np.histogram(sample, edges)[0])
    )


def _show_bars(
    data: pd.DataFrame, category: str, value: str, value_format: str
) -> None:
    bars = (
        alt.Chart(data)
        .mark_bar(color=ACCENT, cornerRadiusEnd=4, size=18)
        .encode(
            y=alt.Y(f"{category}:N", sort=None, title=None),
            x=alt.X(f"{value}:Q", axis=alt.Axis(format=value_format)),
            tooltip=[
                f"{category}:N",
                alt.Tooltip(f"{value}:Q", format=value_format),
                "TASes:Q",
            ],
        )
        .properties(height=40 * len(data) + 40)
    )
    st.altair_chart(bars, width="stretch")


st.title("Model monitoring")
st.write(
    "World records keep falling and TASes keep being published: this page tells "
    "whether they prove the model wrong."
)
show_monitoring()
