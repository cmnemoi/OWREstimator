import argparse
import logging
from collections import Counter
from datetime import date, timedelta
from itertools import islice
from pathlib import Path

from owrestimator.collection import speedrun_com, tasvideos
from owrestimator.collection.collect import (
    GetWorldRecord,
    collect_training_example,
    needs_refresh,
    refresh_world_record,
)
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.collection.polite_client import PoliteClient

CACHE_DIRECTORY = Path(".cache/collection")
DAYS_BEFORE_REFRESH = 7

logger = logging.getLogger(__name__)


def main() -> None:
    arguments = _parse_arguments()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    user_agent = _user_agent(arguments.contact)
    tas_videos = tasvideos.TasVideos(
        PoliteClient(
            tasvideos.BASE_URL,
            tasvideos.SECONDS_BETWEEN_REQUESTS,
            user_agent,
            CACHE_DIRECTORY,
        )
    )
    speedruns = speedrun_com.SpeedrunCom(
        PoliteClient(
            speedrun_com.BASE_URL,
            speedrun_com.SECONDS_BETWEEN_REQUESTS,
            user_agent,
            CACHE_DIRECTORY,
        )
    )

    log = CollectionLog(arguments.output)
    today = date.today().isoformat()
    if arguments.refresh:
        _refresh_world_records(log, today, speedruns.get_world_record)
    known_ids = log.accepted_ids() if arguments.retry_rejected else log.collected_ids()
    new_publications = (
        publication
        for publication in tas_videos.current_publications()
        if publication.id not in known_ids
    )
    for publication in islice(new_publications, arguments.limit):
        example = collect_training_example(
            publication, speedruns.find_game, speedruns.get_world_record, today
        )
        log.append(example)
        logger.info(
            '%s (%s) "%s": %s',
            example.game,
            example.system,
            example.goal,
            example.rejection or "accepted",
        )

    log.compact()
    outcomes = Counter(example.rejection or "accepted" for example in log.examples())
    logger.info("Outcomes: %s", dict(outcomes))


def _refresh_world_records(
    log: CollectionLog, today: str, get_world_record: GetWorldRecord
) -> None:
    oldest_fresh_day = date.fromisoformat(today) - timedelta(days=DAYS_BEFORE_REFRESH)
    for example in log.examples():
        if not needs_refresh(example, str(oldest_fresh_day)):
            continue
        refreshed = refresh_world_record(example, today, get_world_record)
        log.append(refreshed)
        logger.info("%s: %s -> %s", example.game, example.wr_time, refreshed.wr_time)


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect TAS and world record times.")
    parser.add_argument("--output", type=Path, default=Path("data/collected_tas.jsonl"))
    parser.add_argument("--limit", type=int, help="number of new TASes to collect")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="also update the world records collected more than a week ago",
    )
    parser.add_argument(
        "--retry-rejected",
        action="store_true",
        help="try again to find the leaderboard of the rejected TASes",
    )
    parser.add_argument(
        "--contact", help="URL or email sent to the sites so that they can reach you"
    )
    return parser.parse_args()


def _user_agent(contact: str | None) -> str:
    return "OWREstimator-scraper" + (f" (+{contact})" if contact else "")


if __name__ == "__main__":
    main()
