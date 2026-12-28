from collections.abc import Callable
from dataclasses import dataclass, replace

from owrestimator.collection.leaderboard_matching import (
    AmbiguousGoal,
    Leaderboard,
    UnknownGoal,
    find_leaderboard,
)
from owrestimator.collection.platforms import is_released_on
from owrestimator.collection.tas_publication import TasPublication

REAL_TIME = "realtime"


@dataclass(frozen=True)
class Game:
    id: str
    name: str
    released_year: int
    leaderboards: list[Leaderboard]
    timing: str = REAL_TIME
    platform_ids: tuple[str, ...] = ()
    platforms: tuple[str, ...] = ()


@dataclass(frozen=True)
class WorldRecord:
    time: float
    nb_of_runs: int
    run_times: list[float]
    run_dates: list[str | None]
    weblink: str


@dataclass(frozen=True)
class TrainingExample:
    publication_id: int
    game: str
    goal: str
    tas_time: float
    category: str | None = None
    subcategory: str | None = None
    released_year: int | None = None
    wr_time: float | None = None
    nb_of_runs: int | None = None
    rejection: str | None = None
    system: str | None = None
    published_on: str | None = None
    run_times: list[float] | None = None
    run_dates: list[str | None] | None = None
    game_id: str | None = None
    category_id: str | None = None
    variables: dict[str, str] | None = None
    collected_on: str | None = None


FindGame = Callable[[str, str], Game | None]
GetWorldRecord = Callable[[str, str, dict[str, str], str], WorldRecord | None]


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
    if is_released_on(publication.system, game.platforms) is False:
        return replace(example, rejection="other_platform")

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

    # TASes are timed in real time, which the best runs of other leaderboards miss.
    if game.timing != REAL_TIME:
        return replace(example, rejection="other_timing")

    world_record = get_world_record(
        game.id, leaderboard.category_id, leaderboard.variables, REAL_TIME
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


def needs_refresh(example: TrainingExample, oldest_fresh_day: str) -> bool:
    """A record already faster than its TAS will never be above it again."""
    if example.rejection is not None or example.game_id is None:
        return False
    assert example.wr_time is not None
    is_old = (example.collected_on or "") <= oldest_fresh_day
    return is_old and example.tas_time < example.wr_time


def refresh_world_record(
    example: TrainingExample, today: str, get_world_record: GetWorldRecord
) -> TrainingExample:
    """Records keep falling long after a TAS has been published."""
    assert example.game_id and example.category_id and example.variables is not None
    world_record = get_world_record(
        example.game_id, example.category_id, example.variables, REAL_TIME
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
