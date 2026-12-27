import re
from dataclasses import dataclass

UNRESTRICTED_WORDS = frozenset({"any", "baseline"})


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


def find_leaderboard(goal: str, leaderboards: list[Leaderboard]) -> Leaderboard:
    """Find the only leaderboard whose rules are those of the TAS.

    An ambiguous goal is refused: comparing a TAS with runs of another
    subcategory would corrupt the label the model learns.
    """
    goal_rules = _rules(goal)
    candidates = [
        leaderboard
        for leaderboard in leaderboards
        if _rules(leaderboard.category) <= goal_rules <= _all_rules(leaderboard)
    ]
    exact_candidates = [
        leaderboard
        for leaderboard in candidates
        if _all_rules(leaderboard) == goal_rules
    ]
    return _only_one(exact_candidates or candidates, goal)


def _only_one(candidates: list[Leaderboard], goal: str) -> Leaderboard:
    if not candidates:
        raise UnknownGoal(goal)
    if len(candidates) > 1:
        raise AmbiguousGoal(goal)
    return candidates[0]


def _all_rules(leaderboard: Leaderboard) -> frozenset[str]:
    return _rules(f"{leaderboard.category} {leaderboard.subcategory}")


def _rules(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9]+", text.lower())) - UNRESTRICTED_WORDS
