import re
from itertools import product
from typing import Any

from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard
from owrestimator.collection.platforms import named_platforms, without_platforms
from owrestimator.collection.polite_client import NotFound, PoliteClient

FULL_GAME_SCOPES = frozenset({"global", "full-game"})

BASE_URL = "https://www.speedrun.com/api/v1"
# The documentation allows 100 requests per minute, but 12 per minute were enough
# to be told to wait 10 minutes in December 2026. 6 per minute were accepted.
SECONDS_BETWEEN_REQUESTS = 10


class SpeedrunCom:
    def __init__(self, client: PoliteClient) -> None:
        self._client = client

    def search_games(self, name: str) -> list[Game]:
        payload = self._client.get(
            "games", name=_without_article(name), embed="categories.variables"
        )
        return [
            Game(
                id=game["id"],
                name=game["names"]["international"],
                released_year=game["released"],
                leaderboards=leaderboards_from_payload(game["categories"]["data"]),
                timing=game["ruleset"]["default-time"],
            )
            for game in payload["data"]
        ]

    def find_game(self, name: str, system: str) -> Game | None:
        for searched_name in dict.fromkeys([name, _simplified(name)]):
            games = {game.name: game for game in self.search_games(searched_name)}
            chosen_name = choose_game_name(searched_name, system, list(games))
            if chosen_name is not None:
                return games[chosen_name]
        return None

    def get_world_record(
        self, game_id: str, category_id: str, variables: dict[str, str], timing: str
    ) -> WorldRecord | None:
        filters = {f"var-{id}": value for id, value in variables.items()}
        try:
            payload = self._client.get(
                f"leaderboards/{game_id}/category/{category_id}",
                timing=timing,
                **filters,
            )
        except NotFound:
            return None
        return world_record_from_payload(payload["data"])


def choose_game_name(name: str, system: str, candidates: list[str]) -> str | None:
    """Prefer the game of the TAS platform, as in `Bubble Bobble (NES)`."""
    same_names = [
        candidate
        for candidate in candidates
        if _normalized(without_platforms(candidate)) == _normalized(name)
    ]
    for platforms in (named_platforms(system), frozenset()):
        for candidate in same_names:
            if named_platforms(candidate) == platforms:
                return candidate
    return None


def leaderboards_from_payload(categories: list[dict[str, Any]]) -> list[Leaderboard]:
    return [
        leaderboard
        for category in categories
        if category["type"] == "per-game"
        for leaderboard in _category_leaderboards(category)
    ]


def world_record_from_payload(leaderboard: dict[str, Any]) -> WorldRecord | None:
    time_field = f"{leaderboard['timing']}_t"
    timed_runs = sorted(
        (
            (entry["run"]["times"][time_field], entry["run"])
            for entry in leaderboard["runs"]
            if entry["run"]["times"][time_field] > 0
        ),
        key=lambda timed_run: timed_run[0],
    )
    if not timed_runs:
        return None
    record_time, record = timed_runs[0]
    return WorldRecord(
        time=record_time,
        nb_of_runs=len(timed_runs),
        run_times=[time for time, _ in timed_runs],
        run_dates=[run["date"] for _, run in timed_runs],
        weblink=record["weblink"],
    )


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


def _simplified(name: str) -> str:
    """`Pokémon: Yellow Version` is `Pokémon Yellow` on speedrun.com."""
    name = re.sub(r"^Disney's\s+", "", name)
    return re.sub(r"^(Pokémon): (.*) Version$", r"\1 \2", name)


def _normalized(name: str) -> str:
    letters = _without_article(name).lower()
    return "".join(
        character for character in letters if character.isalnum() or character == "+"
    )


def _without_article(name: str) -> str:
    return re.sub(r"^the\s+", "", name, flags=re.IGNORECASE)
