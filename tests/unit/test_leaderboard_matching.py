import pytest

from owrestimator.collection.leaderboard_matching import (
    AmbiguousGoal,
    Leaderboard,
    UnknownGoal,
    find_leaderboard,
)

WARPLESS = Leaderboard("any", "Any%", "Warpless", {"warps": "no"})
WITH_WARPS = Leaderboard("any", "Any%", "Warps", {"warps": "yes"})
HUNDRED_PERCENT = Leaderboard("hundred", "100%", "", {})


@pytest.mark.parametrize("goal", ["", "baseline", "Any%"])
def test_goal_without_restriction_targets_any_percent(goal: str) -> None:
    any_percent = Leaderboard("any", "Any%", "", {})

    assert find_leaderboard(goal, [any_percent, HUNDRED_PERCENT]) == any_percent


def test_goal_can_target_a_subcategory() -> None:
    assert find_leaderboard("warpless", [WARPLESS, WITH_WARPS]) == WARPLESS


def test_goal_can_target_a_category_holding_the_restriction() -> None:
    any_percent = Leaderboard("any", "Any%", "", {})
    warpless = Leaderboard("warpless", "Any% Warpless", "", {})

    assert find_leaderboard("warpless", [any_percent, warpless]) == warpless


def test_exact_match_wins_over_a_more_restricted_leaderboard() -> None:
    warpless_glitchless = Leaderboard("any", "Any%", "Warpless Glitchless", {"w": "g"})

    assert find_leaderboard("warpless", [warpless_glitchless, WARPLESS]) == WARPLESS


def test_goal_that_does_not_choose_between_subcategories_is_ambiguous() -> None:
    with pytest.raises(AmbiguousGoal):
        find_leaderboard("Any%", [WARPLESS, WITH_WARPS])


def test_goal_absent_from_leaderboards_is_unknown() -> None:
    with pytest.raises(UnknownGoal):
        find_leaderboard("pacifist", [WARPLESS, WITH_WARPS, HUNDRED_PERCENT])
