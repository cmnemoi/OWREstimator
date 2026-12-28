from pathlib import Path

from owrestimator.collection.collect import TrainingExample
from owrestimator.collection.collection_log import CollectionLog


def test_log_remembers_collected_publications_after_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "collected.jsonl"
    example = TrainingExample(64, "Bubble Bobble", "", 10.0, rejection="no_run")

    CollectionLog(path).append(example)

    assert CollectionLog(path).collected_ids() == {64}
    assert CollectionLog(path).examples() == [example]


def test_log_starts_empty(tmp_path: Path) -> None:
    assert CollectionLog(tmp_path / "collected.jsonl").examples() == []


def test_last_version_of_an_example_wins(tmp_path: Path) -> None:
    log = CollectionLog(tmp_path / "collected.jsonl")
    old = TrainingExample(64, "Bubble Bobble", "", 10.0, wr_time=20.0)
    new = TrainingExample(64, "Bubble Bobble", "", 10.0, wr_time=15.0)
    other = TrainingExample(65, "Contra", "", 10.0)

    for example in (old, other, new):
        log.append(example)

    assert log.examples() == [new, other]


def test_compaction_forgets_old_versions(tmp_path: Path) -> None:
    path = tmp_path / "collected.jsonl"
    log = CollectionLog(path)
    log.append(TrainingExample(64, "Bubble Bobble", "", 10.0, wr_time=20.0))
    log.append(TrainingExample(64, "Bubble Bobble", "", 10.0, wr_time=15.0))
    examples = log.examples()

    log.compact()

    assert log.examples() == examples
    assert len(path.read_text().splitlines()) == 1


def test_rejected_publications_can_be_collected_again(tmp_path: Path) -> None:
    log = CollectionLog(tmp_path / "collected.jsonl")
    log.append(TrainingExample(64, "Bubble Bobble", "", 10.0, wr_time=20.0))
    log.append(TrainingExample(65, "Contra", "", 10.0, rejection="unknown_game"))

    assert log.accepted_ids() == {64}
