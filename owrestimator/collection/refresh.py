import logging
import time
from collections.abc import Callable
from datetime import date, timedelta

from owrestimator.collection.collect import (
    GetWorldRecord,
    needs_refresh,
    refresh_world_record,
)
from owrestimator.collection.collection_log import CollectionLog

DAYS_BEFORE_REFRESH = 7

logger = logging.getLogger(__name__)


def refresh_world_records(
    log: CollectionLog,
    today: str,
    get_world_record: GetWorldRecord,
    max_seconds: float = float("inf"),
    clock: Callable[[], float] = time.monotonic,
) -> None:
    """Start with the oldest, so that the next refresh takes over from this one."""
    deadline = clock() + max_seconds
    oldest_fresh_day = date.fromisoformat(today) - timedelta(days=DAYS_BEFORE_REFRESH)
    outdated = sorted(
        (e for e in log.examples() if needs_refresh(e, str(oldest_fresh_day))),
        key=lambda example: example.collected_on or "",
    )
    for nb_of_refreshed, example in enumerate(outdated):
        if clock() >= deadline:
            logger.warning(
                "Time is up: %d of %d records refreshed", nb_of_refreshed, len(outdated)
            )
            return
        refreshed = refresh_world_record(example, today, get_world_record)
        log.append(refreshed)
        logger.info("%s: %s -> %s", example.game, example.wr_time, refreshed.wr_time)
