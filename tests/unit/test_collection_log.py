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
