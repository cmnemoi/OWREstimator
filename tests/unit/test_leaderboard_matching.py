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

    assert find_leaderboard(goal, "NES", [any_percent, HUNDRED_PERCENT]) == any_percent


def test_goal_can_target_a_subcategory() -> None:
    assert find_leaderboard("warpless", "NES", [WARPLESS, WITH_WARPS]) == WARPLESS


def test_goal_can_target_a_category_holding_the_restriction() -> None:
    any_percent = Leaderboard("any", "Any%", "", {})
    warpless = Leaderboard("warpless", "Any% Warpless", "", {})

    assert find_leaderboard("warpless", "NES", [any_percent, warpless]) == warpless


def test_exact_match_wins_over_a_more_restricted_leaderboard() -> None:
    warpless_glitchless = Leaderboard("any", "Any%", "Warpless Glitchless", {"w": "g"})

    assert (
        find_leaderboard("warpless", "NES", [warpless_glitchless, WARPLESS]) == WARPLESS
    )


def test_goal_that_does_not_choose_between_subcategories_is_ambiguous() -> None:
    easy = Leaderboard("any", "Any%", "Easy", {"difficulty": "easy"})
    normal = Leaderboard("any", "Any%", "Normal", {"difficulty": "normal"})

    with pytest.raises(AmbiguousGoal):
        find_leaderboard("Any%", "NES", [easy, normal])


@pytest.mark.parametrize("goal", ["warps, 1 player", "Any%"])
def test_any_percent_allows_warps(goal: str) -> None:
    assert find_leaderboard(goal, "NES", [WARPLESS, WITH_WARPS]) == WITH_WARPS


@pytest.mark.parametrize("solo", ["Any%", "Beat the Game (Single Player)", "Any% Solo"])
@pytest.mark.parametrize("coop", ["Any% Co-op", "Any% (2-Player)", "Any% 2P"])
def test_number_of_players_is_solo_unless_told_otherwise(solo: str, coop: str) -> None:
    solo_board = Leaderboard("solo", solo, "", {})
    coop_board = Leaderboard("coop", coop, "", {})
    boards = [solo_board, coop_board]

    assert find_leaderboard("1 player", "NES", boards) == solo_board
    assert find_leaderboard("baseline", "NES", boards) == solo_board
    assert find_leaderboard("2 players", "NES", boards) == coop_board


def test_tas_is_compared_with_runs_on_its_own_platform() -> None:
    nes = Leaderboard("any", "Any%", "Nintendo Entertainment System", {"p": "nes"})
    genesis = Leaderboard("any", "Any%", "Sega Mega Drive", {"p": "genesis"})

    assert find_leaderboard("baseline", "NES", [nes, genesis]) == nes
    assert find_leaderboard("baseline", "Genesis", [nes, genesis]) == genesis
    with pytest.raises(UnknownGoal):
        find_leaderboard("baseline", "SMS", [nes, genesis])


def test_goal_absent_from_leaderboards_is_unknown() -> None:
    with pytest.raises(UnknownGoal):
        find_leaderboard("pacifist", "NES", [WARPLESS, WITH_WARPS, HUNDRED_PERCENT])


@pytest.mark.parametrize("goal", ["game end glitch", "warp glitch", "Save glitch"])
def test_tas_breaking_the_game_is_an_any_percent(goal: str) -> None:
    any_percent = Leaderboard("any", "Any%", "", {})

    assert find_leaderboard(goal, "NES", [any_percent, HUNDRED_PERCENT]) == any_percent


@pytest.mark.parametrize("goal", ["no warp glitch", "glitchless"])
def test_tas_refusing_a_glitch_is_not_an_any_percent(goal: str) -> None:
    with pytest.raises(UnknownGoal):
        find_leaderboard(goal, "NES", [Leaderboard("any", "Any%", "", {})])


def test_tas_is_compared_with_runs_of_its_own_region() -> None:
    ntsc = Leaderboard("any", "Any%", "NTSC", {"region": "ntsc"})
    pal = Leaderboard("any", "Any%", "PAL", {"region": "pal"})

    assert find_leaderboard("baseline", "NES", [ntsc, pal], is_pal=False) == ntsc
    assert find_leaderboard("baseline", "NES", [ntsc, pal], is_pal=True) == pal
