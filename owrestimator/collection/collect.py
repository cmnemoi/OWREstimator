from dataclasses import dataclass, replace
from typing import Callable, Optional

from owrestimator.collection.leaderboard_matching import (
    AmbiguousGoal,
    Leaderboard,
    UnknownGoal,
    find_leaderboard,
)
from owrestimator.collection.tas_publication import TasPublication


@dataclass(frozen=True)
class Game:
    id: str
    name: str
    released_year: int
    leaderboards: list[Leaderboard]


@dataclass(frozen=True)
class WorldRecord:
    time: float
    nb_of_runs: int
    run_times: list[float]
    run_dates: list[Optional[str]]
    weblink: str


@dataclass(frozen=True)
class TrainingExample:
    publication_id: int
    game: str
    goal: str
    tas_time: float
    category: Optional[str] = None
    subcategory: Optional[str] = None
    released_year: Optional[int] = None
    wr_time: Optional[float] = None
    nb_of_runs: Optional[int] = None
    rejection: Optional[str] = None
    system: Optional[str] = None
    published_on: Optional[str] = None
    run_times: Optional[list[float]] = None
    run_dates: Optional[list[Optional[str]]] = None
    game_id: Optional[str] = None
    category_id: Optional[str] = None
    variables: Optional[dict[str, str]] = None
    collected_on: Optional[str] = None


FindGame = Callable[[str, str], Optional[Game]]
GetWorldRecord = Callable[[str, str, dict[str, str]], Optional[WorldRecord]]


def collect_training_example(
    publication: TasPublication,
    find_game: FindGame,
    get_world_record: GetWorldRecord,
    today: str,
) -> TrainingExample:
    example = TrainingExample(
        publication_id=publication.id,
        game=publication.game,
        goal=publication.goal,
        tas_time=publication.time,
        system=publication.system,
        published_on=publication.published_on,
        collected_on=today,
    )

    game = find_game(publication.game, publication.system)
    if game is None:
        return replace(example, rejection="unknown_game")

    try:
        leaderboard = find_leaderboard(
            publication.goal,
            publication.system,
            game.leaderboards,
            is_pal=publication.is_pal,
        )
    except UnknownGoal:
        return replace(example, rejection="unknown_goal")
    except AmbiguousGoal:
        return replace(example, rejection="ambiguous_goal")

    world_record = get_world_record(
        game.id, leaderboard.category_id, leaderboard.variables
    )
    if world_record is None:
        return replace(example, rejection="no_run")

    return _with_world_record(
        replace(
            example,
            category=leaderboard.category,
            subcategory=leaderboard.subcategory,
            released_year=game.released_year,
            game_id=game.id,
            category_id=leaderboard.category_id,
            variables=leaderboard.variables,
        ),
        world_record,
    )


def refresh_world_record(
    example: TrainingExample, today: str, get_world_record: GetWorldRecord
) -> TrainingExample:
    """Records keep falling long after a TAS has been published."""
    assert example.game_id and example.category_id and example.variables is not None
    world_record = get_world_record(
        example.game_id, example.category_id, example.variables
    )
    refreshed = replace(example, collected_on=today)
    if world_record is None:
        return refreshed
    return _with_world_record(refreshed, world_record)


def _with_world_record(
    example: TrainingExample, world_record: WorldRecord
) -> TrainingExample:
    return replace(
        example,
        wr_time=world_record.time,
        nb_of_runs=world_record.nb_of_runs,
        run_times=world_record.run_times,
        run_dates=world_record.run_dates,
    )
