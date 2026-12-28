import pytest

from owrestimator.collection.platforms import (
    is_released_on,
    named_platforms,
    platform_of,
    without_platforms,
)


@pytest.mark.parametrize(
    "text, system",
    [
        ("Bubble Bobble (NES)", "NES"),
        ("Nintendo Entertainment System", "NES"),
        ("Super Nintendo Entertainment System", "SNES"),
        ("Sega Mega Drive", "Genesis"),
        ("Beavis And Butt-Head (Gen)", "Genesis"),
        ("Game Boy Advance", "GBA"),
        ("Metal Gear MSX", "MSX"),
        ("Famicom Disk System", "FDS"),
        ("PC", "DOS"),
        ("SFC", "SNES"),
        ("Commodore 64", "C64"),
        ("Bubble Bobble (GB)", "SGB"),
    ],
)
def test_platform_is_recognized_whatever_its_name(text: str, system: str) -> None:
    assert named_platforms(text) == named_platforms(system) != frozenset()


def test_text_without_platform() -> None:
    assert named_platforms("Easy No%") == frozenset()


def test_platforms_can_be_removed_from_a_text() -> None:
    assert without_platforms("Easy No% Genesis").strip() == "Easy No%"


def test_later_consoles_are_not_the_first_one() -> None:
    assert platform_of("PlayStation") == "psx"
    assert platform_of("PlayStation 3") is None


@pytest.mark.parametrize(
    "system, platforms",
    [
        ("DS", ["Nintendo DS", "Wii U Virtual Console"]),
        ("FDS", ["Nintendo Entertainment System"]),
        ("GBC", ["Game Boy"]),
        ("SGB", ["Game Boy"]),
        ("PCE", ["TurboGrafx-16/PC Engine"]),
        ("Flash", ["Web"]),
        ("PICO8", ["PICO-8"]),
    ],
)
def test_game_is_released_on_the_platform_of_the_tas(
    system: str, platforms: list[str]
) -> None:
    assert is_released_on(system, platforms) is True


@pytest.mark.parametrize(
    "system, platforms",
    [
        ("DS", ["GameCube", "PlayStation 2", "Xbox"]),
        ("Flash", ["PlayStation 3"]),
        ("Flash", ["PC"]),
        ("PSX", ["PlayStation 3"]),
    ],
)
def test_game_of_other_platforms_is_another_game(
    system: str, platforms: list[str]
) -> None:
    assert is_released_on(system, platforms) is False


@pytest.mark.parametrize("system, platforms", [("DS", []), ("O2", ["Web"])])
def test_release_on_an_unknown_platform_cannot_be_checked(
    system: str, platforms: list[str]
) -> None:
    assert is_released_on(system, platforms) is None
