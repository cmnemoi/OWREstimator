from owrestimator.collection.speedrun_com import find_game, get_world_record


def test_dead_cells_records_differ_between_subcategories() -> None:
    game = find_game("Dead Cells")
    assert game is not None
    seeded, unseeded = [
        leaderboard
        for leaderboard in game.leaderboards
        if leaderboard.category == "Any% Warpless"
    ]

    seeded_record = get_world_record(game, seeded)
    unseeded_record = get_world_record(game, unseeded)

    assert seeded_record is not None and unseeded_record is not None
    assert seeded_record.time != unseeded_record.time


def test_game_with_only_a_similar_name_is_unknown() -> None:
    assert find_game("Dead Cell") is None
