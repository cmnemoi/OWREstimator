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


class SearchedNames:
    def __init__(self, *known_names: str) -> None:
        self._known_names = known_names
        self.searches: list[str] = []

    def get(self, path: str, name: str, embed: str) -> dict:
        self.searches.append(name)
        return {
            "data": [
                {
                    "id": known_name,
                    "names": {"international": known_name},
                    "released": 1998,
                    "ruleset": {"default-time": "ingame"},
                    "categories": {"data": []},
                }
                for known_name in self._known_names
                if name in known_name
            ]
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
