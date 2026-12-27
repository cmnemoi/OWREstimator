import argparse
import logging
from collections import Counter
from pathlib import Path

from owrestimator.collection.collect import collect_training_example
from owrestimator.collection.collection_log import CollectionLog
from owrestimator.collection.speedrun_com import find_game, get_world_record
from owrestimator.collection.tasvideos import get_current_publications

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect TAS and world record times.")
    parser.add_argument("--output", type=Path, default=Path("data/collected_tas.jsonl"))
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    log = CollectionLog(arguments.output)
    collected_ids = log.collected_ids()
    for publication in get_current_publications():
        if publication.id in collected_ids:
            continue
        example = collect_training_example(publication, find_game, get_world_record)
        log.append(example)
        logger.info("%s: %s", example.game, example.rejection or "accepted")

    outcomes = Counter(example.rejection or "accepted" for example in log.examples())
    logger.info("Outcomes: %s", dict(outcomes))


if __name__ == "__main__":
    main()
