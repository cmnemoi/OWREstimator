from typing import Any

from owrestimator.collection.collect import WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard
from owrestimator.collection.speedrun_com import (
    SpeedrunCom,
    choose_game_name,
    leaderboards_from_payload,
    world_record_from_payload,
)


def variable(id: str, labels: dict[str, str], scope: str = "global", sub: bool = True):
    return {
        "id": id,
        "is-subcategory": sub,
        "scope": {"type": scope},
        "values": {"values": {key: {"label": label} for key, label in labels.items()}},
    }


def category(name: str, variables: list, type: str = "per-game"):
    return {"id": name, "name": name, "type": type, "variables": {"data": variables}}


def test_each_combination_of_subcategories_is_a_leaderboard() -> None:
    categories = [
        category(
            "Any%",
            [
                variable("seed", {"s": "Seeded", "u": "Unseeded"}),
                variable("fps", {"60": "60 FPS"}),
            ],
        )
    ]

    assert leaderboards_from_payload(categories) == [
        Leaderboard("Any%", "Any%", "Seeded 60 FPS", {"seed": "s", "fps": "60"}),
        Leaderboard("Any%", "Any%", "Unseeded 60 FPS", {"seed": "u", "fps": "60"}),
    ]


def test_levels_and_plain_filters_do_not_split_leaderboards() -> None:
    categories = [
        category("Level%", [], type="per-level"),
        category(
            "Any%",
            [
                variable("weapon", {"x": "Sword"}, sub=False),
                variable("stage", {"y": "Stage 1"}, scope="all-levels"),
            ],
        ),
    ]

    assert leaderboards_from_payload(categories) == [
        Leaderboard("Any%", "Any%", "", {})
    ]


def test_world_record_comes_with_every_real_time_run() -> None:
    runs = [
        {"run": {"times": {"realtime_t": 0}, "date": "2020-01-01"}},
        {"run": {"times": {"realtime_t": 105.6}, "date": None}},
        {
            "run": {
                "times": {"realtime_t": 97.3},
                "date": "2026-05-01",
                "weblink": "https://run",
            }
        },
    ]

    assert world_record_from_payload(
        {"timing": "realtime", "runs": runs}
    ) == WorldRecord(
        time=97.3,
        nb_of_runs=2,
        run_times=[97.3, 105.6],
        run_dates=["2026-05-01", None],
        weblink="https://run",
    )


def test_leaderboard_without_time_has_no_world_record() -> None:
    runs = [{"run": {"times": {"realtime_t": 0}, "date": None}}]

    assert world_record_from_payload({"timing": "realtime", "runs": runs}) is None


BUBBLE_BOBBLES = ["Bubble Bobble (GB)", "Bubble Bobble (NES)", "Final Bubble Bobble"]


def test_game_is_chosen_on_the_platform_of_the_tas() -> None:
    assert choose_game_name("Bubble Bobble", "NES", BUBBLE_BOBBLES) == (
        "Bubble Bobble (NES)"
    )
    assert choose_game_name("Bubble Bobble", "SMS", BUBBLE_BOBBLES) is None


def test_name_without_platform_is_the_fallback() -> None:
    names = ["Altered Beast", "Altered Beast (SMS)"]

    assert choose_game_name("Altered Beast", "Genesis", names) == "Altered Beast"
    assert choose_game_name("Altered Beast", "SMS", names) == "Altered Beast (SMS)"


def test_leading_article_is_ignored() -> None:
    names = ["Legend of the Mystical Ninja"]

    assert (
        choose_game_name("The Legend of the Mystical Ninja", "SNES", names) == names[0]
    )


PLATFORMS = {
    "nes": "Nintendo Entertainment System",
    "snes": "Super Nintendo",
    "pc": "PC",
}


class SearchedNames:
    """Search results are paginated, as on speedrun.com."""

    def __init__(self, *known_names: str, platforms: tuple[str, ...] = ()) -> None:
        self._known_names = known_names
        self._platforms = platforms
        self.searches: list[str] = []

    def get(self, path: str, name: str = "", offset: int = 0, **params: Any) -> dict:
        if path == "platforms":
            return {"data": [{"id": id, "name": n} for id, n in PLATFORMS.items()]}
        self.searches.append(name)
        return {
            "data": [
                {
                    "id": known_name,
                    "names": {"international": known_name},
                    "released": 1998,
                    "platforms": self._platforms,
                    "ruleset": {"default-time": "ingame"},
                    "categories": {"data": []},
                }
                for known_name in self._known_names
                if name in known_name
            ][offset : offset + 20]
        }


def test_game_is_searched_again_with_a_simpler_name() -> None:
    client = SearchedNames("Pok\u00e9mon Yellow")

    game = SpeedrunCom(client).find_game("Pok\u00e9mon: Yellow Version", "GB")

    assert game is not None and game.name == "Pok\u00e9mon Yellow"
    assert client.searches == ["Pok\u00e9mon: Yellow Version", "Pok\u00e9mon Yellow"]


def test_known_game_is_searched_once() -> None:
    client = SearchedNames("Contra: Hard Corps")

    assert SpeedrunCom(client).find_game("Contra: Hard Corps", "Genesis") is not None
    assert len(client.searches) == 1


def test_sequel_named_with_a_plus_is_another_game() -> None:
    assert choose_game_name("Golf", "NES", ["Golf+"]) is None


def test_record_is_ranked_with_the_timing_of_the_leaderboard() -> None:
    """The best runs of Furi are only timed in game."""
    runs = [
        {
            "run": {
                "times": {"realtime_t": 1983, "ingame_t": 0},
                "date": "2017-06-04",
                "weblink": "https://obsolete",
            }
        },
        {
            "run": {
                "times": {"realtime_t": 0, "ingame_t": 1621},
                "date": "2022-03-01",
                "weblink": "https://record",
            }
        },
    ]

    record = world_record_from_payload({"timing": "ingame", "runs": runs})

    assert record is not None
    assert (record.time, record.weblink) == (1621, "https://record")


def test_game_knows_how_its_leaderboards_are_timed() -> None:
    game = SpeedrunCom(SearchedNames("Furi")).find_game("Furi", "PC")

    assert game is not None and game.timing == "ingame"


def found_name(client: SearchedNames, name: str, system: str) -> str | None:
    game = SpeedrunCom(client).find_game(name, system)
    return None if game is None else game.name


def test_platform_can_be_part_of_the_name() -> None:
    names = ["Super Mario 64", "Super Mario 64 DS"]

    assert choose_game_name("Super Mario 64 DS", "DS", names) == "Super Mario 64 DS"
    assert choose_game_name("Super Mario 64", "N64", names) == "Super Mario 64"


def test_game_shared_by_several_platforms_is_chosen() -> None:
    names = ["Chamber of Secrets (PS1)", "Chamber of Secrets (GCN,Xbox)"]

    assert choose_game_name("Chamber of Secrets", "GC", names) == names[1]


def test_versions_of_a_game_share_its_leaderboards() -> None:
    names = ["Pokémon Gold/Silver", "Pokémon Gold/Silver Category Extensions"]

    assert choose_game_name("Pokémon Gold", "GBC", names) == names[0]
    assert choose_game_name("Pokémon Silver", "GBC", names) == names[0]
    assert choose_game_name("Pokémon Crystal", "GBC", names) is None


def test_every_page_of_results_is_read_until_the_game_is_found() -> None:
    batmen = [f"Batman {number}" for number in range(45)]
    client = SearchedNames(*batmen, "Batman")

    assert found_name(client, "Batman", "NES") == "Batman"
    assert len(client.searches) == 3


def test_game_is_found_without_its_subtitle() -> None:
    client = SearchedNames("Hagane: The Final Conflict", platforms=("snes",))

    assert found_name(client, "Hagane", "SNES") == "Hagane: The Final Conflict"


def test_subtitled_game_of_another_platform_is_refused() -> None:
    client = SearchedNames("Hagane: The Final Conflict", platforms=("snes",))

    assert found_name(client, "Hagane", "NES") is None


def test_being_released_on_pc_does_not_prove_that_a_subtitled_game_is_the_same() -> (
    None
):
    client = SearchedNames("Tyler: Model 005", platforms=("pc",))

    assert found_name(client, "Tyler", "PC") is None


def test_name_that_several_subtitled_games_share_is_refused() -> None:
    client = SearchedNames(
        "Batman: The Video Game", "Batman: Return of the Joker", platforms=("nes",)
    )

    assert found_name(client, "Batman", "NES") is None


def test_found_game_knows_its_platforms() -> None:
    client = SearchedNames("Contra", platforms=("nes", "unlisted"))

    game = SpeedrunCom(client).find_game("Contra", "NES")

    assert game is not None
    assert game.platforms == ("Nintendo Entertainment System",)
