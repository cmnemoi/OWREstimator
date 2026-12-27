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


FindGame = Callable[[str, str], Optional[Game]]
GetWorldRecord = Callable[[Game, Leaderboard], Optional[WorldRecord]]


def collect_training_example(
    publication: TasPublication,
    find_game: FindGame,
    get_world_record: GetWorldRecord,
) -> TrainingExample:
    example = TrainingExample(
        publication_id=publication.id,
        game=publication.game,
        goal=publication.goal,
        tas_time=publication.time,
        system=publication.system,
        published_on=publication.published_on,
    )

    game = find_game(publication.game, publication.system)
    if game is None:
        return replace(example, rejection="unknown_game")

    try:
        leaderboard = find_leaderboard(
            publication.goal, publication.system, game.leaderboards
        )
    except UnknownGoal:
        return replace(example, rejection="unknown_goal")
    except AmbiguousGoal:
        return replace(example, rejection="ambiguous_goal")

    world_record = get_world_record(game, leaderboard)
    if world_record is None:
        return replace(example, rejection="no_run")

    return replace(
        example,
        category=leaderboard.category,
        subcategory=leaderboard.subcategory,
        released_year=game.released_year,
        wr_time=world_record.time,
        nb_of_runs=world_record.nb_of_runs,
        run_times=world_record.run_times,
        run_dates=world_record.run_dates,
    )
