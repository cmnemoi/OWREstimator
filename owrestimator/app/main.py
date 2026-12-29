import tempfile
from pathlib import Path

import streamlit as st

from owrestimator.app.hot_update import forget_outdated_modules

forget_outdated_modules()

from owrestimator.app.back import Reliability, TASPrediction, predict_tas_time
from owrestimator.collection.polite_client import (
    CollectionRefused,
    PoliteClient,
    ServiceUnavailable,
)
from owrestimator.collection.speedrun_com import BASE_URL, SpeedrunCom
from owrestimator.training.evaluation import popularity_of
from owrestimator.training.interval import CONFIDENCE

ONE_HOUR_IN_SECONDS = 3600


@st.cache_resource
def get_speedrun_com(code_version: int) -> SpeedrunCom:
    """Shared by every visitor, so that they respect the rate limit together.

    Streamlit reloads the code of an updated app but keeps its cache, which would
    then mix objects of both versions.
    """
    return SpeedrunCom(
        PoliteClient(
            BASE_URL,
            seconds_between_requests=1,
            user_agent="OWREstimator",
            cache_directory=Path(tempfile.gettempdir()) / "owrestimator",
            cache_lifetime=ONE_HOUR_IN_SECONDS,
            max_wait=5,
        )
    )


def show_predictor() -> None:
    speedrun_com = get_speedrun_com(code_version=id(SpeedrunCom))
    name = st.text_input("Type a game:")
    if not name:
        return

    games = {game.name: game for game in speedrun_com.search_games(name)}
    if not games:
        st.error("Your game has not been found. Try to look for typos.")
        return
    game = games[st.selectbox("Game:", list(games))]

    leaderboards = {board.name: board for board in game.leaderboards}
    if not leaderboards:
        st.error("This game doesn't have any full-game category.")
        return
    leaderboard = leaderboards[st.selectbox("Category:", list(leaderboards))]

    prediction = predict_tas_time(game, leaderboard, speedrun_com.get_world_record)
    if prediction is None:
        st.error("This category doesn't have any timed run to learn from.")
        return
    record_column, prediction_column = st.columns(2)
    record_column.metric("World record", prediction.WR_time)
    record_column.markdown(f"[Watch the run]({prediction.WR_link})")
    prediction_column.metric("Best possible time", prediction.predicted_time)
    prediction_column.markdown(
        f"{CONFIDENCE:.0%} chance that it lies between "
        f"**{prediction.fastest_time}** and **{prediction.slowest_time}**"
    )
    show_reliability(prediction)


def show_reliability(prediction: TASPrediction) -> None:
    if prediction.reliability == Reliability.UNKNOWN:
        st.warning(
            "**Rough estimate.** This game is not ranked in real time, and the model "
            "only learned from games that are."
        )
        return
    show, verdict = {
        Reliability.GOOD: (st.success, "Good estimate"),
        Reliability.FAIR: (st.info, "Fair estimate"),
        Reliability.LOW: (st.warning, "Rough estimate"),
    }[prediction.reliability]
    show(
        f"**{verdict}.** On leaderboards with {popularity_of(prediction.nb_of_runs)}, "
        f"half of the predictions are within {prediction.typical_error:.0%} of the TAS."
    )


st.title("TAS Predictor")
st.header("Predict the best possible times of your favorite speedgame.")
st.write(
    "Your speedgame doesn't have a TAS? Do you want to know how fast this goofy "
    "category extension can be? This machine learning app gives you an answer."
)
try:
    show_predictor()
except ServiceUnavailable, CollectionRefused:
    st.error("speedrun.com is not available right now. Please try again later.")
