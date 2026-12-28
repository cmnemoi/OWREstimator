import re
from collections.abc import Collection

ALIASES = {
    "nes": ["nes", "famicom", "nintendo entertainment system"],
    "snes": [
        "snes",
        "sfc",
        "super nes",
        "super nintendo",
        "super famicom",
        "super nintendo entertainment system",
    ],
    "n64": ["n64", "nintendo 64"],
    "gc": ["gc", "gcn", "gamecube", "nintendo gamecube"],
    "wii": ["wii"],
    "gb": ["gb", "game boy", "sgb", "super game boy"],
    "gbc": ["gbc", "game boy color"],
    "gba": ["gba", "game boy advance"],
    "ds": ["ds", "nds", "nintendo ds"],
    "genesis": [
        "gen",
        "genesis",
        "sega genesis",
        "mega drive",
        "sega mega drive",
        "megadrive",
    ],
    "sms": ["sms", "master system", "sega master system"],
    "gg": ["gg", "game gear", "sega game gear"],
    "segacd": ["segacd", "sega cd", "mega cd", "mega-cd"],
    "saturn": ["saturn", "sega saturn"],
    "psx": ["psx", "ps1", "playstation"],
    "ps2": ["ps2", "playstation 2"],
    "xbox": ["xbox"],
    "pce": ["pce", "pc engine", "turbografx-16", "tg16", "turbografx-16/pc engine"],
    "arcade": ["arcade"],
    "dos": ["dos", "ms-dos", "pc"],
    "fds": ["fds", "famicom disk system"],
    "msx": ["msx"],
    "c64": ["c64", "commodore 64"],
    "a2600": ["a2600", "atari 2600"],
}
# These names are common words, which must stay in the names of games.
OTHER_PLATFORMS = {
    "flash": ["flash", "web", "pc"],
    "3ds": ["nintendo 3ds", "new nintendo 3ds"],
    "pico8": ["pico-8"],
    "zxs": ["zx spectrum"],
}
# Both run the same cartridge or the same game.
COMPATIBLE = {"fds": "nes", "gbc": "gb", "gb": "gbc"}
PLATFORM_BY_ALIAS = {
    alias: platform for platform, aliases in ALIASES.items() for alias in aliases
}
# Longest first, so that "game boy" does not hide "game boy advance".
ANY_ALIAS = re.compile(
    r"\b("
    + "|".join(re.escape(a) for a in sorted(PLATFORM_BY_ALIAS, key=len, reverse=True))
    + r")\b",
    re.IGNORECASE,
)


def named_platforms(text: str) -> frozenset[str]:
    return frozenset(
        PLATFORM_BY_ALIAS[alias.lower()] for alias in ANY_ALIAS.findall(text)
    )


def platform_of(name: str) -> str | None:
    """The platform with exactly this name: `PlayStation 3` is not a `PlayStation`."""
    return PLATFORM_BY_ALIAS.get(name.lower())


def is_released_on(system: str, platforms: Collection[str]) -> bool | None:
    """`None` when it cannot be checked."""
    expected_names = set(OTHER_PLATFORMS.get(system.lower(), []))
    platform = platform_of(system)
    if platform is not None:
        expected_names.update(ALIASES[platform])
        if platform in COMPATIBLE:
            expected_names.update(ALIASES[COMPATIBLE[platform]])
    if not expected_names or not platforms:
        return None
    return not expected_names.isdisjoint(name.lower() for name in platforms)


def without_platforms(text: str) -> str:
    return ANY_ALIAS.sub("", text)
