import re
from dataclasses import dataclass

from owrestimator.collection.platforms import named_platforms, without_platforms

UNRESTRICTED_WORDS = frozenset({"any", "baseline", "warps"})
BEAT_THE_GAME = re.compile(r"\bbeat the game\b")
SOLO = re.compile(r"\b(1|one|single)[ -]?players?\b|\b1p\b|\bsolo\b")
COOP = re.compile(r"\b(2|two)[ -]?players?\b|\b2p\b|\bco-?op\b")
# No rule names these glitches, so the leaderboard they are played on is Any%,
# even though its runners may ban them.
GAME_BREAKING_GLITCH = re.compile(r"(?<!no )\b(game end|warp|save) glitch\b")
REGION = re.compile(r"\b(ntsc|pal)\b", re.IGNORECASE)


class UnknownGoal(Exception):
    """No leaderboard follows the rules of the TAS."""


class AmbiguousGoal(Exception):
    """Several leaderboards could follow the rules of the TAS."""


@dataclass(frozen=True)
class Leaderboard:
    category_id: str
    category: str
    subcategory: str
    variables: dict[str, str]

    @property
    def name(self) -> str:
        return " - ".join(filter(None, [self.category, self.subcategory]))


def find_leaderboard(
    goal: str, system: str, leaderboards: list[Leaderboard], is_pal: bool = False
) -> Leaderboard:
    """Find the only leaderboard whose rules are those of the TAS.

    An ambiguous goal is refused: comparing a TAS with runs of another
    subcategory would corrupt the label the model learns.
    """
    goal_rules = _rules(GAME_BREAKING_GLITCH.sub("", goal.lower()))
    candidates = [
        leaderboard
        for leaderboard in leaderboards
        if _accepts(leaderboard, system)
        and _is_from_region(leaderboard, is_pal)
        and _rules(leaderboard.category) <= goal_rules <= _all_rules(leaderboard)
    ]
    exact_candidates = [
        leaderboard
        for leaderboard in candidates
        if _all_rules(leaderboard) == goal_rules
    ]
    return _only_one(exact_candidates or candidates, goal)


def uses_game_breaking_glitch(goal: str) -> bool:
    return GAME_BREAKING_GLITCH.search(goal.lower()) is not None


def _only_one(candidates: list[Leaderboard], goal: str) -> Leaderboard:
    if not candidates:
        raise UnknownGoal(goal)
    if len(candidates) > 1:
        raise AmbiguousGoal(goal)
    return candidates[0]


def _accepts(leaderboard: Leaderboard, system: str) -> bool:
    platforms = named_platforms(f"{leaderboard.category} {leaderboard.subcategory}")
    return not platforms or not platforms.isdisjoint(named_platforms(system))


def _is_from_region(leaderboard: Leaderboard, is_pal: bool) -> bool:
    regions = {region.lower() for region in REGION.findall(leaderboard.name)}
    return not regions or ("pal" if is_pal else "ntsc") in regions


def _all_rules(leaderboard: Leaderboard) -> frozenset[str]:
    return _rules(f"{leaderboard.category} {leaderboard.subcategory}")


def _rules(text: str) -> frozenset[str]:
    """Playing alone and beating the game any way are implied, thus not rules."""
    rules = REGION.sub("", without_platforms(text.lower()))
    rules = BEAT_THE_GAME.sub("", SOLO.sub("", rules))
    rules = COOP.sub("coop", rules)
    return frozenset(re.findall(r"[a-z0-9]+", rules)) - UNRESTRICTED_WORDS
