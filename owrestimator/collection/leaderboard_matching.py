import re
from dataclasses import dataclass, replace

from owrestimator.collection.platforms import named_platforms, without_platforms

UNRESTRICTED_WORDS = frozenset({"any", "baseline", "warps"})
BEAT_THE_GAME = re.compile(r"\bbeat the game\b")
SOLO = re.compile(r"\b(1|one|single)[ -]?players?\b|\b1p\b|\bsolo\b")
COOP = re.compile(r"\b(2|two)[ -]?players?\b|\b2p\b|\bco-?op\b")
# No rule names these glitches, so the leaderboard they are played on is Any%,
# even though its runners may ban them.
GAME_BREAKING_GLITCH = re.compile(r"(?<!no )\b(game end|warp|save) glitch\b")
NEW_GAME_PLUS = re.compile(r"\b(new ?game|ng) ?\+")
PERCENT_PLUS = re.compile(r"% ?\+")
# A perfect run is as fast on both.
HARDWARE = re.compile(
    r"\b(console|emulator|emu|hardware|official releases|(original|flash) cartridge)\b",
    re.IGNORECASE,
)
EMULATOR = re.compile(r"\b(emulator|emu)\b", re.IGNORECASE)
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
    return _only_one(
        _merge_hardware(exact_candidates or candidates, leaderboards), goal
    )


def uses_game_breaking_glitch(goal: str) -> bool:
    return GAME_BREAKING_GLITCH.search(goal.lower()) is not None


def _merge_hardware(
    candidates: list[Leaderboard], leaderboards: list[Leaderboard]
) -> list[Leaderboard]:
    """Without the variable of the hardware, speedrun.com ranks all runs together."""
    names = {
        (board.category_id, _without_hardware(board.subcategory))
        for board in candidates
    }
    if len(candidates) < 2 or len(names) > 1:
        return candidates
    shared_variables = set.intersection(
        *(set(board.variables.items()) for board in candidates)
    )
    ranked_together = [
        board
        for board in leaderboards
        if board.category_id == candidates[0].category_id
        and shared_variables <= board.variables.items()
    ]
    if len(ranked_together) > len(candidates):
        return _prefer_original_console(candidates)
    ((_, subcategory),) = names
    return [
        replace(
            candidates[0], subcategory=subcategory, variables=dict(shared_variables)
        )
    ]


def _prefer_original_console(candidates: list[Leaderboard]) -> list[Leaderboard]:
    on_console = [board for board in candidates if not EMULATOR.search(board.name)]
    return on_console if len(on_console) == 1 else candidates


def _without_hardware(subcategory: str) -> str:
    return without_platforms(REGION.sub("", HARDWARE.sub("", subcategory))).strip()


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
    subcategory = HARDWARE.sub("", leaderboard.subcategory)
    return _rules(f"{leaderboard.category} {subcategory}")


def _rules(text: str) -> frozenset[str]:
    """Playing alone and beating the game any way are implied, thus not rules."""
    rules = REGION.sub("", without_platforms(text.lower()))
    rules = BEAT_THE_GAME.sub("", SOLO.sub("", rules))
    rules = COOP.sub("coop", rules)
    rules = PERCENT_PLUS.sub(" plus", NEW_GAME_PLUS.sub("newgameplus", rules))
    words = frozenset(re.findall(r"[a-z0-9]+", rules)) - UNRESTRICTED_WORDS
    return frozenset(_singular(word) for word in words)


def _singular(word: str) -> str:
    return word if word.endswith("ss") else word.removesuffix("s")
