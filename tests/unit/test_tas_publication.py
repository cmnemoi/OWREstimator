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
