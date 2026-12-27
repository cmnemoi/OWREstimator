from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TasPublication:
    id: int
    game: str
    goal: str
    time: float

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "TasPublication":
        return cls(
            id=payload["id"],
            game=_game_name(payload),
            goal=payload["goal"],
            time=payload["frames"] / payload["systemFrameRate"],
        )


def _game_name(payload: dict[str, Any]) -> str:
    """Titles read `<system> <game> "<goal>" by <authors> in <time>`."""
    title = payload["title"].removeprefix(payload["systemCode"]).strip()
    title_without_authors = title.rsplit(f" by {payload['authors'][0]}", 1)[0]
    return title_without_authors.removesuffix(f'"{payload["goal"]}"').strip()
