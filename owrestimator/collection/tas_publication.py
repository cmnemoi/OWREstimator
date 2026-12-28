import re
from dataclasses import dataclass
from typing import Any

AUTHORS_AND_TIME = re.compile(r"^(.*) by .+? in [\d:;.]+( \((IGT|RTA)\))?$")
SCORE = re.compile(r"\s*\([\d,.]+\)$")
PAL_FRAME_RATE = 50
REGION = re.compile(r"\s*\((USA|Europe|Japan|World)[^)]*\)$")


@dataclass(frozen=True)
class TasPublication:
    id: int
    game: str
    goal: str
    system: str
    time: float
    published_on: str
    is_pal: bool = False

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> TasPublication:
        return cls(
            id=payload["id"],
            game=_game_name(payload),
            goal=payload["goal"] or "",
            system=payload["systemCode"],
            time=payload["frames"] / payload["systemFrameRate"],
            published_on=payload["createTimestamp"][:10],
            is_pal=round(payload["systemFrameRate"]) == PAL_FRAME_RATE,
        )


def _game_name(payload: dict[str, Any]) -> str:
    """Titles read `<system> <game> "<goal>" (<score>) by <authors> in <time>`.

    `(IGT)` or `(RTA)` follows the times that are not those of the whole movie.
    """
    title = payload["title"].removeprefix(payload["systemCode"]).strip()
    title = AUTHORS_AND_TIME.sub(r"\1", title)
    name = _without_goal(SCORE.sub("", title), payload["goal"] or "")
    return REGION.sub("", name)


def _without_goal(title: str, goal: str) -> str:
    """The title and the goal may not have the same case."""
    quoted_goal = f'"{goal}"'
    if title.lower().endswith(quoted_goal.lower()):
        return title[: -len(quoted_goal)].strip()
    return title
