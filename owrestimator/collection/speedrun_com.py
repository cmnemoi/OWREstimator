import re
from collections.abc import Iterator
from dataclasses import replace
from functools import cached_property
from itertools import product
from typing import Any

from owrestimator.collection.collect import Game, WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard
from owrestimator.collection.platforms import (
    is_released_on,
    named_platforms,
    without_platforms,
)
from owrestimator.collection.polite_client import NotFound, PoliteClient

FULL_GAME_SCOPES = frozenset({"global", "full-game"})

BASE_URL = "https://www.speedrun.com/api/v1"
# The documentation allows 100 requests per minute, but 12 per minute were enough
# to be told to wait 10 minutes in December 2026. 6 per minute were accepted.
SECONDS_BETWEEN_REQUESTS = 10
PC = "PC"
PAGE_SIZE = 20
MAX_PAGES = 5
PLATFORMS_PAGE_SIZE = 200
# The first and the last words of `Gold/Silver`.
VERSIONS = re.compile(r"([^\s/]+)(?:/[^\s/]+)*/([^\s/]+)")


class SpeedrunCom:
    def __init__(self, client: PoliteClient) -> None:
        self._client = client

    def search_games(self, name: str, page: int = 0) -> list[Game]:
        # The first page keeps the address it has in the cache.
        offset = {"offset": page * PAGE_SIZE} if page else {}
        payload = self._client.get(
            "games", name=_without_article(name), embed="categories.variables", **offset
        )
        return [
            Game(
                id=game["id"],
                name=game["names"]["international"],
                released_year=game["released"],
                leaderboards=leaderboards_from_payload(game["categories"]["data"]),
                timing=game["ruleset"]["default-time"],
                platform_ids=tuple(game["platforms"]),
            )
            for game in payload["data"]
        ]

    def find_game(self, name: str, system: str) -> Game | None:
        game = self._find_game(name, system)
        if game is None:
            return None
        return replace(game, platforms=self._platforms_of(game))

    def _find_game(self, name: str, system: str) -> Game | None:
        for searched_name in dict.fromkeys([name, _simplified(name)]):
            games: dict[str, Game] = {}
            for page in self._search_pages(searched_name):
                games |= {game.name: game for game in page}
                chosen_name = choose_game_name(searched_name, system, list(games))
                if chosen_name is not None:
                    return games[chosen_name]
            subtitled_game = self._find_subtitled_game(
                searched_name, system, list(games.values())
            )
            if subtitled_game is not None:
                return subtitled_game
        return None

    def _search_pages(self, name: str) -> Iterator[list[Game]]:
        for page in range(MAX_PAGES):
            games = self.search_games(name, page)
            yield games
            if len(games) < PAGE_SIZE:
                return

    def _find_subtitled_game(
        self, name: str, system: str, games: list[Game]
    ) -> Game | None:
        """`Hagane` is `Hagane: The Final Conflict`, if no other game could be."""
        if named_platforms(system) == named_platforms(PC):
            return None  # So many games run on PC that it proves nothing.
        candidates = [
            game
            for game in games
            if ":" in game.name
            and _normalized(game.name.split(":")[0]) == _normalized(name)
            and is_released_on(system, self._platforms_of(game))
        ]
        return candidates[0] if len(candidates) == 1 else None

    def _platforms_of(self, game: Game) -> tuple[str, ...]:
        names = (self._platform_names.get(id) for id in game.platform_ids)
        return tuple(name for name in names if name is not None)

    @cached_property
    def _platform_names(self) -> dict[str, str]:
        names: dict[str, str] = {}
        for page in range(MAX_PAGES):
            payload = self._client.get(
                "platforms", max=PLATFORMS_PAGE_SIZE, offset=page * PLATFORMS_PAGE_SIZE
            )
            names |= {platform["id"]: platform["name"] for platform in payload["data"]}
            if len(payload["data"]) < PLATFORMS_PAGE_SIZE:
                break
        return names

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
        if _normalized(name) in _known_names(candidate)
    ]
    for candidate in same_names:
        if named_platforms(system) & named_platforms(candidate):
            return candidate
    for candidate in same_names:
        if not named_platforms(candidate):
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


def _known_names(candidate: str) -> set[str]:
    """`Pokémon Gold/Silver` holds the leaderboards of both versions."""
    names = [candidate, without_platforms(candidate)]
    versions = [
        VERSIONS.sub(version, name) for name in names for version in (r"\1", r"\2")
    ]
    return {_normalized(name) for name in names + versions}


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
