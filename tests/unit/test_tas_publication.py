import pytest

from owrestimator.collection.tas_publication import TasPublication

BUBBLE_BOBBLE = {
    "id": 64,
    "title": 'NES Bubble Bobble "warpless, 2 players" by Tarzan in 27:18.383',
    "goal": "warpless, 2 players",
    "systemCode": "NES",
    "obsoletedById": None,
    "frames": 98303,
    "systemFrameRate": 60,
    "authors": ["Tarzan"],
    "createTimestamp": "2004-04-19T21:00:00",
}


def test_publication_is_read_from_tasvideos_payload() -> None:
    assert TasPublication.from_payload(BUBBLE_BOBBLE) == TasPublication(
        id=64,
        game="Bubble Bobble",
        goal="warpless, 2 players",
        system="NES",
        time=pytest.approx(1638.383, abs=0.001),
        published_on="2004-04-19",
        is_pal=False,
    )


def test_game_name_is_read_when_the_title_has_no_goal() -> None:
    payload = BUBBLE_BOBBLE | {
        "title": "NES Stand by Me by Tarzan & Morimoto in 27:18.383",
        "goal": "baseline",
        "authors": ["Tarzan", "Morimoto"],
    }

    assert TasPublication.from_payload(payload).game == "Stand by Me"


def test_publication_credited_only_to_additional_authors_is_read() -> None:
    payload = BUBBLE_BOBBLE | {
        "authors": [],
        "additionalAuthors": "Tarzan",
        "goal": None,
        "title": "NES Bubble Bobble by Tarzan in 27:18.383",
    }

    publication = TasPublication.from_payload(payload)

    assert (publication.game, publication.goal) == ("Bubble Bobble", "")


def test_region_is_not_part_of_the_game_name() -> None:
    payload = BUBBLE_BOBBLE | {
        "title": "NES Deadly Towers (USA) by Tarzan in 27:18.383",
        "goal": "baseline",
    }

    assert TasPublication.from_payload(payload).game == "Deadly Towers"


@pytest.mark.parametrize(
    "title, goal, game",
    [
        (
            'GBA DK: King of Swing "Diddy mode" by Tarzan in 1:00',
            "Diddy Mode",
            "DK: King of Swing",
        ),
        (
            'GC Ikaruga "2 players" (50,230,200) by Tarzan in 1:00',
            "2 players",
            "Ikaruga",
        ),
        (
            "NES Cobra Command by \u00a3e N\u00e9croyeur in 10:09.33",
            "baseline",
            "Cobra Command",
        ),
        (
            "PSX Umihara Kawase Shun by Samsara in 45.35 (IGT)",
            "baseline",
            "Umihara Kawase Shun",
        ),
        (
            'PSX Metal Gear Solid "all bosses" by Tarzan in 1:02;20 (RTA)',
            "all bosses",
            "Metal Gear Solid",
        ),
        (
            'SMS Zool: Ninja of the "Nth" Dimension by Tarzan in 1:00',
            "baseline",
            'Zool: Ninja of the "Nth" Dimension',
        ),
    ],
)
def test_game_name_is_read_from_unusual_titles(
    title: str, goal: str, game: str
) -> None:
    payload = BUBBLE_BOBBLE | {
        "title": title,
        "goal": goal,
        "systemCode": title.split()[0],
    }

    assert TasPublication.from_payload(payload).game == game


def test_region_is_read_from_the_frame_rate() -> None:
    pal = BUBBLE_BOBBLE | {"systemFrameRate": 50.0069}

    assert TasPublication.from_payload(pal).is_pal
    assert not TasPublication.from_payload(BUBBLE_BOBBLE).is_pal
