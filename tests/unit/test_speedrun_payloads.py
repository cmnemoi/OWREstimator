from owrestimator.collection.collect import WorldRecord
from owrestimator.collection.leaderboard_matching import Leaderboard
from owrestimator.collection.speedrun_com import (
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


def test_world_record_is_the_fastest_real_time_run() -> None:
    runs = [
        {"run": {"times": {"realtime_t": 0}}},
        {"run": {"times": {"realtime_t": 97.3}}},
        {"run": {"times": {"realtime_t": 105.6}}},
    ]

    assert world_record_from_payload({"runs": runs}) == WorldRecord(97.3, 2)


def test_leaderboard_without_real_time_has_no_world_record() -> None:
    runs = [{"run": {"times": {"realtime_t": 0}}}]

    assert world_record_from_payload({"runs": runs}) is None
