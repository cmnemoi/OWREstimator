from itertools import product
from typing import Any, Optional

from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.http import ThrottledJsonClient
from owrestimator.collection.leaderboard_matching import Leaderboard

FULL_GAME_SCOPES = frozenset({"global", "full-game"})

# The API allows 100 requests per minute.
_client = ThrottledJsonClient(
    "https://www.speedrun.com/api/v1", seconds_between_requests=0.7
)


def find_game(name: str) -> Optional[Game]:
    payload = _client.get("games", name=name, embed="categories.variables")
    for game in payload["data"]:
        if _normalized(game["names"]["international"]) == _normalized(name):
            return Game(
                id=game["id"],
                name=game["names"]["international"],
                released_year=game["released"],
                leaderboards=leaderboards_from_payload(game["categories"]["data"]),
            )
    return None


def get_world_record(game: Game, leaderboard: Leaderboard) -> Optional[WorldRecord]:
    filters = {f"var-{id}": value for id, value in leaderboard.variables.items()}
    payload = _client.get(
        f"leaderboards/{game.id}/category/{leaderboard.category_id}",
        timing="realtime",
        **filters,
    )
    return world_record_from_payload(payload["data"])


def leaderboards_from_payload(categories: list[dict[str, Any]]) -> list[Leaderboard]:
    return [
        leaderboard
        for category in categories
        if category["type"] == "per-game"
        for leaderboard in _category_leaderboards(category)
    ]


def world_record_from_payload(leaderboard: dict[str, Any]) -> Optional[WorldRecord]:
    """TASes are timed in real time, so runs timed only in game are ignored."""
    times = [entry["run"]["times"]["realtime_t"] for entry in leaderboard["runs"]]
    real_times = [time for time in times if time > 0]
    if not real_times:
        return None
    return WorldRecord(time=min(real_times), nb_of_runs=len(real_times))


def _category_leaderboards(category: dict[str, Any]) -> list[Leaderboard]:
    subcategory_variables = [
        variable
        for variable in category["variables"]["data"]
        if variable["is-subcategory"] and variable["scope"]["type"] in FULL_GAME_SCOPES
    ]
    choices_per_variable = [
        [
            (variable["id"], value_id, value["label"])
            for value_id, value in variable["values"]["values"].items()
        ]
        for variable in subcategory_variables
    ]
    return [
        Leaderboard(
            category_id=category["id"],
            category=category["name"],
            subcategory=" ".join(label for _, _, label in choices),
            variables={variable_id: value_id for variable_id, value_id, _ in choices},
        )
        for choices in product(*choices_per_variable)
    ]


def _normalized(name: str) -> str:
    return "".join(character for character in name.lower() if character.isalnum())
