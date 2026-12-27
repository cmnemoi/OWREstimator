import json
from dataclasses import asdict
from pathlib import Path

from owrestimator.collection.collect import TrainingExample


class CollectionLog:
    """Append-only file, so that an interrupted collection can resume."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def append(self, example: TrainingExample) -> None:
        with self._path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(asdict(example), ensure_ascii=False) + "\n")

    def examples(self) -> list[TrainingExample]:
        if not self._path.exists():
            return []
        with self._path.open(encoding="utf-8") as file:
            return [TrainingExample(**json.loads(line)) for line in file]

    def collected_ids(self) -> set[int]:
        return {example.publication_id for example in self.examples()}
