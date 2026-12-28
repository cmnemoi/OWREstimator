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
            file.write(_to_line(example))

    def examples(self) -> list[TrainingExample]:
        """Only the last version of each example, as refreshes append new ones."""
        if not self._path.exists():
            return []
        with self._path.open(encoding="utf-8") as file:
            versions = [TrainingExample(**json.loads(line)) for line in file]
        return list({version.publication_id: version for version in versions}.values())

    def collected_ids(self) -> set[int]:
        return {example.publication_id for example in self.examples()}

    def accepted_ids(self) -> set[int]:
        return {e.publication_id for e in self.examples() if e.rejection is None}

    def compact(self) -> None:
        """Forget old versions, without ever leaving a half-written file."""
        compacted_path = self._path.with_suffix(".tmp")
        compacted_path.write_text(
            "".join(_to_line(example) for example in self.examples()), encoding="utf-8"
        )
        compacted_path.replace(self._path)


def _to_line(example: TrainingExample) -> str:
    return json.dumps(asdict(example), ensure_ascii=False) + "\n"
