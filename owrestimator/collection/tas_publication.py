import re
from dataclasses import dataclass
from typing import Any

REGION = re.compile(r"\s*\((USA|Europe|Japan|World)[^)]*\)$")


@dataclass(frozen=True)
class TasPublication:
    id: int
    game: str
    goal: str
    system: str
    time: float
    published_on: str

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "TasPublication":
        return cls(
            id=payload["id"],
            game=_game_name(payload),
            goal=payload["goal"] or "",
            system=payload["systemCode"],
            time=payload["frames"] / payload["systemFrameRate"],
            published_on=payload["createTimestamp"][:10],
        )


def _game_name(payload: dict[str, Any]) -> str:
    """Titles read `<system> <game> "<goal>" by <authors> in <time>`."""
    title = payload["title"].removeprefix(payload["systemCode"]).strip()
    first_author = [*payload["authors"], payload.get("additionalAuthors")][0]
    title_without_authors = title.rsplit(f" by {first_author}", 1)[0]
    name = title_without_authors.removesuffix(f'"{payload["goal"]}"').strip()
    return REGION.sub("", name)
